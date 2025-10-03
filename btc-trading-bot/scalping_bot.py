"""
BTC Scalping Bot - High-Frequency Trading
Optimized for rapid trades with short holding periods (seconds to minutes)
"""
import asyncio
import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.scalping_config import ScalpingConfig
from src.utils.logger import get_logger
from src.data.market_data import BTCDataFetcher
from src.data.storage import DataStorage
from src.ai.perplexity_client import PerplexityClient
from src.trading.scalping_signals import ScalpingSignalGenerator
from src.trading.scalping_trader import ScalpingPaperTrader
from src.trading.decision_engine import BTCDecisionEngine
from src.trading.risk_manager import BTCRiskManager


class BTCScalpingBot:
    """High-frequency scalping bot"""
    
    def __init__(self, config):
        self.config = config
        self.logger = get_logger('BTCScalpingBot', config.get_log_path())
        self.running = False
        self.ai_available = False
        
        # Initialize components
        self.logger.info("⚡ Initializing BTC Scalping Bot...")
        
        # Data components
        self.data_fetcher = BTCDataFetcher(config)
        self.storage = DataStorage(str(config.get_db_path()))
        
        # AI component (used for context only)
        self.ai_client = PerplexityClient(
            config.PERPLEXITY_API_KEY,
            config.PERPLEXITY_MODEL,
            timeout=30,
            max_retries=3
        )
        
        # Trading components
        self.risk_manager = BTCRiskManager(config)

        # Test AI connection
        ai_available = False
        if config.USE_AI_FOR_SCALPING:
            print("[INFO] Testing AI connection for market analysis...")
            ai_available = self.ai_client.test_connection()
            if ai_available:
                print("[OK] ✅ AI-powered market analysis ENABLED")
            else:
                print("[WARN] ⚠️  AI unavailable - using technical-only mode")
        else:
            print("[INFO] AI market analysis disabled in config")

        self.signal_generator = ScalpingSignalGenerator(
            self.ai_client,
            self.data_fetcher,
            config,
            self.storage,
            ai_available=ai_available
        )
        
        # Scalping trader
        self.scalping_trader = ScalpingPaperTrader(
            config.INITIAL_BALANCE,
            config,
            self.storage
        )
        
        self.logger.info("✅ Scalping bot initialized")
    
    def test_connections(self) -> bool:
        """Test API connections"""
        self.logger.info("Testing connections...")
        
        # Test exchange (REQUIRED)
        if not self.data_fetcher.test_connection():
            self.logger.error("[FAIL] Exchange connection failed")
            return False
        
        # Test AI (OPTIONAL for scalping)
        ai_available = self.ai_client.test_connection()
        if ai_available:
            self.logger.info("[OK] AI available for market context")
        else:
            self.logger.warning("[WARN] AI unavailable - Using technical only")
        
        self.ai_available = ai_available
        self.signal_generator.set_ai_available(ai_available)
        
        self.logger.info("[OK] Scalping bot ready")
        return True
    
    async def run_scalping_loop(self):
        """Main scalping loop - runs every 1-2 seconds"""
        self.running = True
        self.logger.info("⚡ Starting scalping loop...")
        
        iteration = 0
        last_signal_time = time.time()
        
        try:
            while self.running:
                iteration += 1
                current_time = time.time()
                
                # Get current price
                market_data = self.data_fetcher.get_current_price()
                if not market_data:
                    await asyncio.sleep(1)
                    continue
                
                current_price = market_data['price']
                
                # Check if we have an open position
                if self.scalping_trader.current_position:
                    # Get adaptive parameters from signal generator
                    adaptive_params = self.signal_generator.get_adaptive_parameters()

                    # Monitor position continuously (every 1 second) with adaptive duration
                    exit_decision = self.scalping_trader.check_position_exit(
                        current_price,
                        max_duration=adaptive_params.get('max_position_duration')
                    )

                    if exit_decision:
                        # Close position immediately
                        result = self.scalping_trader.close_position(exit_decision)
                        
                        if result:
                            # Update risk manager
                            self.risk_manager.update_pnl(result['pnl'])
                            
                            # Check for emergency shutdown
                            portfolio_value = self.scalping_trader.get_portfolio_value(current_price)
                            should_shutdown, reason = self.risk_manager.emergency_shutdown_check(
                                portfolio_value,
                                self.config.INITIAL_BALANCE
                            )
                            
                            if should_shutdown:
                                self.logger.critical(f"🚨 {reason}")
                                self.running = False
                                break
                    
                    # Wait before next check
                    await asyncio.sleep(self.config.POSITION_CHECK_INTERVAL)
                    continue
                
                # No open position - check if we should generate new signal
                time_since_last_signal = current_time - last_signal_time
                
                if time_since_last_signal >= self.config.ANALYSIS_INTERVAL:
                    # Generate new signal
                    if iteration % 10 == 1:  # Print status every 10 iterations
                        print(f"\n{'='*60}")
                        print(f"⚡ Scalping Iteration #{iteration}")
                        print(f"  Price: ${current_price:,.2f}")
                        print(f"  Balance: ${self.scalping_trader.balance:,.2f}")
                        print(f"  Daily Trades: {self.scalping_trader.daily_trades}/{self.config.MAX_DAILY_TRADES}")
                        print(f"  Daily P&L: ${self.scalping_trader.daily_pnl:+,.2f}")
                        print(f"{'='*60}")
                    
                    # Generate signal
                    signal = await self.signal_generator.generate_signal()
                    last_signal_time = current_time
                    
                    if signal and signal['signal'] != 'HOLD':
                        # Check if signal meets confidence threshold
                        if signal['confidence'] >= self.config.CONFIDENCE_THRESHOLD:
                            # Create decision to open position
                            decision = {
                                'action': 'OPEN_POSITION',
                                'signal': signal
                            }
                            
                            # Execute trade
                            result = self.scalping_trader.execute_trade(decision)
                            
                            if result:
                                self.logger.info(f"✅ Opened {signal['signal']} position")
                        else:
                            print(f"[INFO] Signal {signal['signal']} rejected: Confidence {signal['confidence']:.2%} < {self.config.CONFIDENCE_THRESHOLD:.2%}")
                
                # Display statistics every 50 iterations
                if iteration % 50 == 0:
                    self._print_statistics()
                
                # Short sleep to prevent CPU overload
                await asyncio.sleep(0.5)
                
        except KeyboardInterrupt:
            self.logger.info("\n⚠️  Keyboard interrupt received")
        finally:
            self.shutdown()
    
    def _print_statistics(self):
        """Print trading statistics with profitability metrics"""
        stats = self.scalping_trader.get_statistics()

        print(f"\n{'='*60}")
        print(f"📊 SCALPING STATISTICS")
        print(f"{'='*60}")
        print(f"  Total Trades: {stats.get('total_trades', 0)}")

        if stats.get('total_trades', 0) > 0:
            print(f"  Win Rate: {stats.get('win_rate', 0):.1%}")
            print(f"  Avg P&L: ${stats.get('avg_pnl', 0):+,.2f}")
            print(f"  Total P&L (Net): ${stats.get('total_pnl', 0):+,.2f}")

            # Profitability metrics (NEW)
            print(f"\n💰 PROFITABILITY ANALYSIS:")
            print(f"  Gross Profit: ${stats.get('gross_profit', 0):,.2f}")
            print(f"  Gross Loss: ${stats.get('gross_loss', 0):,.2f}")
            print(f"  Total Fees Paid: ${stats.get('total_fees', 0):,.2f}")
            print(f"  Net Profit: ${stats.get('net_profit', 0):+,.2f}")
            print(f"  Profit Factor: {stats.get('profit_factor', 0):.2f}")

            # Fee ratio warning
            fee_ratio = stats.get('fee_ratio', 0)
            if fee_ratio > self.config.WARN_HIGH_FEE_RATIO:
                print(f"  ⚠️  Fee Ratio: {fee_ratio:.1%} (HIGH - fees eating profits!)")
            else:
                print(f"  Fee Ratio: {fee_ratio:.1%}")

            # Break-even analysis
            breakeven_rate = stats.get('breakeven_rate', 0)
            win_rate = stats.get('win_rate', 0)
            margin = win_rate - breakeven_rate
            print(f"  Break-even Rate: {breakeven_rate:.1%}")
            if margin > 0.10:
                print(f"  ✅ Win Rate Margin: +{margin:.1%} (GOOD)")
            elif margin > 0:
                print(f"  ⚠️  Win Rate Margin: +{margin:.1%} (LOW)")
            else:
                print(f"  ❌ Win Rate Margin: {margin:.1%} (UNPROFITABLE)")

        print(f"\n📈 DAILY PERFORMANCE:")
        print(f"  Daily Trades: {stats.get('daily_trades', 0)}/{self.config.MAX_DAILY_TRADES}")
        print(f"  Daily P&L: ${stats.get('daily_pnl', 0):+,.2f}")
        print(f"  Daily Fees: ${stats.get('daily_fees', 0):,.2f}")
        print(f"  Consecutive Losses: {stats.get('consecutive_losses', 0)}")

        # Safely get current price
        market_data = self.data_fetcher.get_current_price()
        if market_data:
            portfolio_value = self.scalping_trader.get_portfolio_value(market_data['price'])
            total_return = ((portfolio_value - self.config.INITIAL_BALANCE) / self.config.INITIAL_BALANCE)
            print(f"\n💼 PORTFOLIO:")
            print(f"  Portfolio Value: ${portfolio_value:,.2f}")
            print(f"  Total Return: {total_return:.2%}")
        else:
            print(f"\n💼 PORTFOLIO:")
            print(f"  Portfolio Value: ${self.scalping_trader.balance:,.2f} (price unavailable)")

        print(f"{'='*60}\n")
    
    def shutdown(self):
        """Shutdown bot gracefully"""
        self.logger.info("\n🛑 Shutting down scalping bot...")
        self.running = False
        
        # Close any open positions
        if self.scalping_trader.current_position:
            self.logger.warning("⚠️  Closing open position before shutdown")
            market_data = self.data_fetcher.get_current_price()
            if market_data:
                decision = {
                    'action': 'CLOSE_POSITION',
                    'exit_price': market_data['price'],
                    'reason': 'SHUTDOWN',
                    'signal': {'entry_price': market_data['price']}
                }
                self.scalping_trader.close_position(decision)
        
        # Print final statistics
        self._print_statistics()
        
        self.logger.info("✅ Scalping bot shutdown complete")


async def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='BTC Scalping Bot')
    parser.add_argument('--test', action='store_true', help='Run connection tests only')
    parser.add_argument('--iterations', type=int, default=None, help='Number of iterations to run (for testing)')
    args = parser.parse_args()
    
    # Print configuration
    ScalpingConfig.print_config()
    
    # Initialize bot
    bot = BTCScalpingBot(ScalpingConfig)
    
    # Test connections
    if not bot.test_connections():
        print("❌ Connection tests failed")
        return
    
    print("✅ Connection tests passed!\n")
    
    if args.test:
        print("Test mode - exiting")
        return
    
    # Run scalping loop
    if args.iterations:
        print(f"Running {args.iterations} iterations...")
        # TODO: Implement iteration limit
    
    await bot.run_scalping_loop()


if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⚠️  Interrupted by user")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

