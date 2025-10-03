"""
Main entry point for BTC/USD Trading Bot
"""
import asyncio
import argparse
import sys
import time
from datetime import datetime
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.config import Config
from src.utils.logger import get_logger
from src.data.market_data import BTCDataFetcher
from src.data.storage import DataStorage
from src.ai.perplexity_client import PerplexityClient
from src.trading.signals import BTCSignalGenerator
from src.trading.decision_engine import BTCDecisionEngine
from src.trading.risk_manager import BTCRiskManager
from src.trading.paper_trader import BTCPaperTrader
from src.monitoring.dashboard import PerformanceDashboard


class BTCTradingBot:
    """Main trading bot orchestrator"""
    
    def __init__(self, config):
        self.config = config
        self.logger = get_logger('BTCTradingBot', config.get_log_path())
        self.running = False
        self.ai_available = False  # Will be set during connection test

        # Initialize components
        self.logger.info("Initializing BTC Trading Bot...")
        
        # Data components
        self.data_fetcher = BTCDataFetcher(config)
        self.storage = DataStorage(str(config.get_db_path()))
        
        # AI component with extended timeout and retry logic
        self.ai_client = PerplexityClient(
            config.PERPLEXITY_API_KEY,
            config.PERPLEXITY_MODEL,
            timeout=30,  # 30 second timeout
            max_retries=3  # 3 retry attempts with exponential backoff
        )
        
        # Trading components
        self.risk_manager = BTCRiskManager(config)
        self.signal_generator = BTCSignalGenerator(
            self.ai_client,
            self.data_fetcher,
            config,
            self.storage,
            ai_available=False  # Will be updated after connection test
        )
        self.decision_engine = BTCDecisionEngine(
            self.signal_generator,
            self.risk_manager,
            config
        )
        
        # Paper trader
        self.paper_trader = BTCPaperTrader(
            config.INITIAL_BALANCE,
            self.storage
        )
        
        # Dashboard
        self.dashboard = PerformanceDashboard(self.paper_trader)
        
        self.logger.info("✅ Bot initialized successfully")
    
    def test_connections(self) -> bool:
        """Test all API connections"""
        self.logger.info("Testing connections...")

        # Test exchange connection (REQUIRED)
        if not self.data_fetcher.test_connection():
            self.logger.error("[FAIL] Exchange connection failed - Cannot continue")
            return False

        # Test Perplexity AI connection (OPTIONAL)
        ai_available = self.ai_client.test_connection()
        if not ai_available:
            self.logger.warning("[WARN] Perplexity AI unavailable - Bot will use technical indicators only")
            self.logger.info("[INFO] The bot can still trade using technical analysis (RSI, MACD, etc.)")
            self.logger.info("[INFO] Operating in TECHNICAL-ONLY mode")
        else:
            self.logger.info("[OK] Perplexity AI connected - AI-powered signals enabled")
            self.logger.info("[INFO] Operating in HYBRID mode (AI 40% + Technical 60%)")

        # Store AI availability status and update signal generator
        self.ai_available = ai_available
        self.signal_generator.set_ai_available(ai_available)

        self.logger.info("[OK] Essential connections successful - Bot ready to run")
        return True
    
    async def run_trading_loop(self):
        """Main trading loop"""
        self.running = True
        self.logger.info("🚀 Starting trading loop...")
        
        iteration = 0
        
        try:
            while self.running:
                iteration += 1
                self.logger.info(f"\n{'='*60}")
                self.logger.info(f"📊 Trading Iteration #{iteration}")
                self.logger.info(f"{'='*60}")
                
                try:
                    # Get current price for display
                    market_data = self.data_fetcher.get_current_price()
                    if market_data:
                        current_price = market_data['price']
                        self.logger.info(f"Current BTC Price: ${current_price:,.2f}")

                        # Display current operating mode
                        mode = self.signal_generator.get_mode()
                        mode_display = f"[{mode.upper()}]"
                        self.logger.info(f"Operating Mode: {mode_display}")

                        # Update position with current price
                        if self.paper_trader.current_position:
                            self.decision_engine.update_position_price(current_price)

                    # Make trading decision
                    decision = await self.decision_engine.make_trading_decision()
                    
                    if decision:
                        action = decision['action']
                        self.logger.info(f"Decision: {action}")
                        
                        # Execute trade
                        if action in ['OPEN_POSITION', 'CLOSE_POSITION']:
                            result = self.paper_trader.execute_trade(decision)
                            
                            if result:
                                # Update decision engine state
                                if action == 'OPEN_POSITION':
                                    self.decision_engine.set_active_position(result)
                                elif action == 'CLOSE_POSITION':
                                    # Update risk manager with P&L
                                    self.risk_manager.update_pnl(result['pnl'])
                                    self.decision_engine.clear_active_position()
                                    
                                    # Check for emergency shutdown
                                    portfolio_value = self.paper_trader.get_portfolio_value(current_price)
                                    should_shutdown, reason = self.risk_manager.emergency_shutdown_check(
                                        portfolio_value,
                                        self.config.INITIAL_BALANCE
                                    )
                                    
                                    if should_shutdown:
                                        self.logger.critical(f"🚨 {reason}")
                                        self.running = False
                                        break
                    else:
                        self.logger.info("No decision made (waiting for next interval)")
                    
                    # Display live status
                    if market_data:
                        self.dashboard.print_live_status(market_data['price'])
                    
                    # Display performance report every 10 iterations
                    if iteration % 10 == 0:
                        self.dashboard.generate_report()
                    
                except Exception as e:
                    self.logger.error(f"Error in trading loop: {e}")
                    import traceback
                    traceback.print_exc()
                
                # Wait for next iteration
                self.logger.info(f"Waiting {self.config.ANALYSIS_INTERVAL} seconds until next analysis...")
                await asyncio.sleep(self.config.ANALYSIS_INTERVAL)
                
        except KeyboardInterrupt:
            self.logger.info("\n⚠️  Keyboard interrupt received")
        finally:
            self.shutdown()
    
    def shutdown(self):
        """Shutdown bot gracefully"""
        self.logger.info("\n🛑 Shutting down bot...")
        self.running = False
        
        # Close any open positions
        if self.paper_trader.current_position:
            self.logger.warning("⚠️  Closing open position before shutdown")
            # Create a close decision
            market_data = self.data_fetcher.get_current_price()
            if market_data:
                decision = {
                    'action': 'CLOSE_POSITION',
                    'reason': 'SHUTDOWN',
                    'signal': {'entry_price': market_data['price']}
                }
                self.paper_trader.execute_trade(decision)
        
        # Generate final report
        self.logger.info("\n📊 Final Performance Report:")
        self.dashboard.generate_report()
        
        # Stop websocket if running
        self.data_fetcher.stop_websocket_stream()
        
        self.logger.info("✅ Bot shutdown complete")


def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description='BTC/USD Trading Bot')
    parser.add_argument('--mode', choices=['paper', 'live'], default='paper',
                       help='Trading mode (default: paper)')
    parser.add_argument('--test', action='store_true',
                       help='Test connections only')
    parser.add_argument('--report', action='store_true',
                       help='Generate performance report and exit')
    
    args = parser.parse_args()
    
    # Print configuration
    Config.print_config()
    
    # Validate configuration
    errors = Config.validate()
    if errors:
        print("❌ Configuration errors:")
        for error in errors:
            print(f"  - {error}")
        return
    
    # Create bot instance
    bot = BTCTradingBot(Config)
    
    # Test connections
    if not bot.test_connections():
        print("❌ Connection tests failed. Please check your API keys and network connection.")
        return
    
    if args.test:
        print("✅ Connection tests passed!")
        return
    
    if args.report:
        bot.dashboard.generate_report()
        return
    
    # Run trading bot
    print(f"\n🚀 Starting BTC Trading Bot in {args.mode.upper()} mode")
    print("Press Ctrl+C to stop\n")
    
    try:
        asyncio.run(bot.run_trading_loop())
    except KeyboardInterrupt:
        print("\n⚠️  Interrupted by user")
    except Exception as e:
        print(f"\n❌ Fatal error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()

