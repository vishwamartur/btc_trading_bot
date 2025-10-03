"""
Scalping Configuration for High-Frequency BTC Trading Bot
Optimized for rapid trades with short holding periods (seconds to minutes)
"""
import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
load_dotenv()

class ScalpingConfig:
    """Scalping-optimized configuration for high-frequency trading"""
    
    # API Keys (same as regular config)
    PERPLEXITY_API_KEY = os.getenv('PERPLEXITY_API_KEY', '')
    BINANCE_API_KEY = os.getenv('BINANCE_API_KEY', '')
    BINANCE_SECRET_KEY = os.getenv('BINANCE_SECRET_KEY', '')
    
    # Trading Parameters
    SYMBOL = 'BTCUSDT'
    BASE_CURRENCY = 'BTC'
    QUOTE_CURRENCY = 'USDT'
    TRADING_PAIR = 'BTC/USDT'
    
    # ============================================================
    # SCALPING-SPECIFIC PARAMETERS
    # ============================================================
    
    # Execution Speed (FAST)
    ANALYSIS_INTERVAL = 2  # 2 seconds between analyses (was 300s)
    POSITION_CHECK_INTERVAL = 1  # Check positions every 1 second
    ORDER_EXECUTION_TYPE = 'market'  # Use market orders for speed (was 'limit')
    
    # Timeframe (SHORT)
    CANDLE_TIMEFRAME = '1m'  # 1-minute candles (was '1h')
    CANDLES_REQUIRED = 50  # Still need 50 candles for indicators
    
    # Risk Management (OPTIMIZED FOR HIGH WIN RATE & FEE EFFICIENCY)
    MAX_POSITION_SIZE = 0.05  # 5% of portfolio per trade
    STOP_LOSS_PCT = 0.004  # 0.4% stop loss (was 0.3%) - better R:R with wider targets
    TAKE_PROFIT_PCT = 0.012  # 1.2% take profit (was 0.8%) - 3x risk, 4.8x fees

    # Partial Profit Taking (NEW - Lock in profits early)
    ENABLE_PARTIAL_PROFIT = True
    PARTIAL_PROFIT_PCT = 0.006  # Take 50% profit at 0.6% (2.4x fees)
    PARTIAL_PROFIT_SIZE = 0.5  # Exit 50% of position

    # Trailing Stop Loss (TIGHTER - Lock in profits)
    ENABLE_TRAILING_STOP = True
    TRAILING_STOP_ACTIVATION = 0.005  # Activate after 0.5% profit (was 0.4%)
    TRAILING_STOP_DISTANCE = 0.002  # Trail by 0.2% (was 0.15%) - tighter

    # Time-Based Exit
    ENABLE_TIME_EXIT = True
    MAX_POSITION_DURATION = 120  # Close position after 120 seconds (was 90s) - more time for 1.2% target
    MIN_POSITION_DURATION = 10  # Hold for at least 10 seconds (was 5s) - avoid noise

    # Scalping Thresholds (HIGHER FOR QUALITY - Improved Win Rate)
    CONFIDENCE_THRESHOLD = 0.65  # Higher threshold (was 0.55) - more selective
    MIN_PRICE_MOVEMENT = 0.001  # Minimum 0.1% price movement (was 0.05%) - avoid noise
    REQUIRE_MULTI_INDICATOR_CONFIRMATION = True  # NEW - Require RSI + MACD + Volume alignment

    # Daily Limits (FEWER BUT BETTER TRADES)
    MAX_DAILY_TRADES = 25  # Maximum 25 trades per day (was 40) - quality over quantity
    MAX_DAILY_LOSS = 0.03  # 3% maximum daily loss
    MAX_CONSECUTIVE_LOSSES = 4  # Stop after 4 consecutive losses (was 5) - more conservative
    EMERGENCY_STOP_LOSS = 0.05  # 5% total portfolio loss triggers emergency stop
    
    # Transaction Fees (CRITICAL FOR SCALPING)
    MAKER_FEE = 0.001  # 0.1% maker fee (Binance)
    TAKER_FEE = 0.001  # 0.1% taker fee (Binance)
    ESTIMATED_SLIPPAGE = 0.0005  # 0.05% estimated slippage

    # Fee Optimization (ENHANCED - Ensure Profitability)
    TOTAL_FEE_PER_TRADE = MAKER_FEE + TAKER_FEE + ESTIMATED_SLIPPAGE  # 0.25% total
    MIN_PROFIT_AFTER_FEES = TOTAL_FEE_PER_TRADE * 3  # 0.75% minimum (3x fees) - was 2x
    TARGET_FEE_RATIO = 0.20  # Target: fees < 20% of gross profit (was 30%)
    MAX_FEE_RATIO_WARNING = 0.25  # Warn if fees > 25% of gross profit
    PAUSE_TRADING_FEE_RATIO = 0.35  # Pause if fees > 35% of gross profit

    # Break-Even Analysis (NEW)
    CALCULATE_EXPECTED_VALUE = True  # Calculate EV before each trade
    MIN_EXPECTED_VALUE = 0.003  # Minimum 0.3% expected value per trade
    TARGET_WIN_RATE = 0.70  # Target 70% win rate
    MIN_WIN_RATE_MARGIN = 0.20  # Win rate must be 20% above break-even

    # Cooldown Periods (EXTENDED - Reduce overtrading)
    COOLDOWN_AFTER_LOSS = 30  # 30 seconds after loss (was 10s)
    COOLDOWN_AFTER_WIN = 5  # 5 seconds after win (was 2s)
    COOLDOWN_AFTER_CONSECUTIVE_LOSSES = 120  # 2 minutes after 3 losses (was 60s)

    USE_LIMIT_ORDERS = False  # Use limit orders when possible (maker fee only)
    LIMIT_ORDER_TIMEOUT = 5  # Cancel limit order after 5 seconds if not filled
    
    # ============================================================
    # TECHNICAL INDICATORS (FAST SETTINGS)
    # ============================================================
    
    # RSI (Faster)
    RSI_PERIOD = 7  # Shorter period for faster signals (was 14)
    RSI_OVERBOUGHT = 75  # More extreme levels for scalping (was 70)
    RSI_OVERSOLD = 25  # More extreme levels for scalping (was 30)
    
    # MACD (Faster)
    MACD_FAST = 5  # Faster response (was 12)
    MACD_SLOW = 13  # Faster response (was 26)
    MACD_SIGNAL = 5  # Faster signal (was 9)
    
    # Moving Averages (Shorter)
    SMA_SHORT = 5  # Very short-term (was 20)
    SMA_LONG = 15  # Short-term (was 50)
    EMA_FAST = 3  # Ultra-fast EMA
    EMA_SLOW = 8  # Fast EMA
    
    # Bollinger Bands (Tighter)
    BB_PERIOD = 10  # Shorter period (was 20)
    BB_STD = 1.5  # Tighter bands (was 2)
    
    # Stochastic (Faster)
    STOCH_K = 5  # Faster (was 14)
    STOCH_D = 3  # Faster (was 3)
    STOCH_SMOOTH = 3  # Faster (was 3)
    
    # ATR (Volatility)
    ATR_PERIOD = 7  # Shorter period (was 14)
    
    # Volume
    VOLUME_MA_PERIOD = 10  # Shorter period (was 20)
    
    # ============================================================
    # SIGNAL WEIGHTS (MOMENTUM-FOCUSED)
    # ============================================================
    
    # AI vs Technical (INCREASED AI WEIGHT - Better Filtering)
    AI_SIGNAL_WEIGHT = 0.45  # 45% weight to AI (was 30%) - better market filtering
    TECHNICAL_SIGNAL_WEIGHT = 0.55  # 55% weight to technical (was 70%)
    
    # Technical Indicator Weights (Momentum-focused)
    WEIGHT_RSI = 0.20  # RSI momentum
    WEIGHT_MACD = 0.25  # MACD momentum (highest)
    WEIGHT_STOCHASTIC = 0.20  # Stochastic momentum
    WEIGHT_BOLLINGER = 0.15  # Bollinger bands
    WEIGHT_MOVING_AVG = 0.10  # Moving averages (less important)
    WEIGHT_VOLUME = 0.10  # Volume confirmation
    
    # ============================================================
    # AI PARAMETERS (REDUCED USAGE)
    # ============================================================
    
    # AI-Powered Market Analysis (ENHANCED - Better Filtering)
    # AI analyzes market conditions to adjust trading behavior
    USE_AI_FOR_SCALPING = True  # Enable AI for market condition analysis
    AI_CONTEXT_INTERVAL = 300  # Get AI market context every 5 minutes (not per trade)
    AI_MARKET_CONDITION_WEIGHT = 0.45  # 45% weight to AI market assessment (was 30%)
    AI_MIN_SCALPING_SUITABILITY = 0.60  # Minimum 60% scalping suitability (was 30%)
    AI_REJECT_LOW_SUITABILITY = True  # Reject trades when suitability < threshold
    PERPLEXITY_MODEL = os.getenv('PERPLEXITY_MODEL', 'sonar')
    PERPLEXITY_RATE_LIMIT = 1

    # Adaptive Trading Parameters (AI-Driven - WIDER RANGES)
    ENABLE_ADAPTIVE_PARAMETERS = True  # Adjust thresholds based on market conditions
    ADAPTIVE_MOMENTUM_RANGE = (0.5, 0.75)  # Min/max momentum threshold (was 0.4-0.7) - more selective
    ADAPTIVE_PROFIT_RANGE = (0.008, 0.015)  # Min/max take profit (0.8% - 1.5%) - wider targets
    ADAPTIVE_STOP_RANGE = (0.003, 0.006)  # Min/max stop loss (0.3% - 0.6%)
    ADAPTIVE_DURATION_RANGE = (90, 150)  # Min/max position duration (90s - 150s) - more time
    
    # ============================================================
    # DATABASE & LOGGING
    # ============================================================
    
    DB_PATH = 'data/btc_scalping.db'  # Separate database for scalping
    LOG_LEVEL = 'INFO'
    LOG_FILE = 'logs/scalping_bot.log'
    
    # ============================================================
    # TRADING MODE
    # ============================================================
    
    TRADING_MODE = os.getenv('TRADING_MODE', 'paper')
    INITIAL_BALANCE = float(os.getenv('INITIAL_BALANCE', '10000'))
    
    # Exchange Settings
    USE_SANDBOX = True
    ENABLE_RATE_LIMIT = True
    
    # ============================================================
    # PERFORMANCE TARGETS (SCALPING)
    # ============================================================
    
    TARGET_WIN_RATE = 0.65  # 65% win rate (higher for small profits)
    TARGET_PROFIT_FACTOR = 1.8  # Higher profit factor needed
    TARGET_MAX_DRAWDOWN = 0.10  # 10% max drawdown
    TARGET_DAILY_RETURN = 0.02  # 2% daily return target (realistic for scalping)
    TARGET_AVG_TRADE_DURATION = 45  # 45 seconds average trade duration

    # Profitability Metrics (NEW)
    TRACK_NET_PROFIT = True  # Track profit after fees
    WARN_HIGH_FEE_RATIO = 0.5  # Warn if fees > 50% of gross profit
    MIN_PROFIT_FACTOR = 1.5  # Minimum acceptable profit factor
    CALCULATE_BREAKEVEN_RATE = True  # Calculate break-even win rate

    # ============================================================
    # SCALPING STRATEGY PARAMETERS
    # ============================================================
    
    # Entry Conditions (STRICTER - Improved Win Rate)
    MIN_MOMENTUM_SCORE = 0.6  # Minimum momentum score (was 0.5) - more selective
    REQUIRE_VOLUME_CONFIRMATION = True  # ENABLED - require volume spike (was False)
    MIN_VOLUME_RATIO = 1.5  # Volume must be 1.5x average (was 1.0x) - strong volume

    # Multi-Indicator Confirmation (NEW - Higher Quality Signals)
    REQUIRE_RSI_CONFIRMATION = True  # RSI must confirm direction
    REQUIRE_MACD_CONFIRMATION = True  # MACD must confirm direction
    REQUIRE_PRICE_ACTION_CONFIRMATION = True  # Price must be moving in signal direction
    MIN_INDICATORS_ALIGNED = 3  # At least 3 indicators must agree (RSI, MACD, Volume)

    # Entry Timing (NEW - Better Entries)
    WAIT_FOR_PULLBACK = False  # Wait for pullback in trending market
    AVOID_HIGH_SPREAD = True  # Avoid entering during high spread
    MAX_SPREAD_PCT = 0.0005  # Maximum 0.05% spread

    # Exit Conditions (ENHANCED - Lock in Profits)
    QUICK_EXIT_ON_REVERSAL = True  # Exit immediately on reversal signal
    EXIT_ON_MOMENTUM_REVERSAL = True  # Exit when momentum reverses
    LOCK_PROFIT_THRESHOLD = 0.005  # Lock in profit at 0.5% (was 0.3%)
    BREAKEVEN_STOP_ACTIVATION = 0.003  # Move stop to breakeven at 0.3% profit (was 0.2%)
    
    # Order Book Analysis (if available)
    USE_ORDER_BOOK = False  # Requires real-time order book data
    BID_ASK_SPREAD_THRESHOLD = 0.001  # Max 0.1% spread
    
    # ============================================================
    # RISK CONTROLS
    # ============================================================
    
    # Cooldown Periods (MOVED TO FEE OPTIMIZATION SECTION ABOVE - Lines 88-91)
    
    # Circuit Breakers
    ENABLE_CIRCUIT_BREAKER = True
    CIRCUIT_BREAKER_LOSS_PCT = 0.02  # Stop trading if down 2% in 1 hour
    CIRCUIT_BREAKER_DURATION = 300  # Resume after 5 minutes
    
    # Position Limits
    MAX_CONCURRENT_POSITIONS = 1  # Only 1 position at a time for now
    MIN_BALANCE_REQUIRED = 100  # Minimum $100 balance to trade
    
    @classmethod
    def validate(cls):
        """Validate scalping configuration"""
        errors = []
        warnings = []
        
        # Critical validations
        if cls.STOP_LOSS_PCT >= cls.TAKE_PROFIT_PCT:
            errors.append("STOP_LOSS_PCT must be less than TAKE_PROFIT_PCT")
        
        if cls.MAX_POSITION_SIZE <= 0 or cls.MAX_POSITION_SIZE > 0.2:
            warnings.append("MAX_POSITION_SIZE > 20% is very risky for scalping")
        
        if cls.ANALYSIS_INTERVAL < 1:
            warnings.append("ANALYSIS_INTERVAL < 1 second may cause rate limiting")
        
        # Fee warnings
        total_fees = cls.MAKER_FEE + cls.TAKER_FEE + cls.ESTIMATED_SLIPPAGE
        min_profit_needed = total_fees * 2  # Need 2x fees to be profitable
        
        if cls.TAKE_PROFIT_PCT < min_profit_needed:
            warnings.append(
                f"TAKE_PROFIT_PCT ({cls.TAKE_PROFIT_PCT:.2%}) may not cover fees "
                f"(need at least {min_profit_needed:.2%})"
            )
        
        # Realistic expectations
        if cls.TARGET_DAILY_RETURN > 0.05:
            warnings.append("TARGET_DAILY_RETURN > 5% is very aggressive for scalping")
        
        return errors, warnings
    
    @classmethod
    def get_db_path(cls):
        """Get absolute path to database"""
        base_path = Path(__file__).parent.parent
        return base_path / cls.DB_PATH
    
    @classmethod
    def get_log_path(cls):
        """Get absolute path to log file"""
        base_path = Path(__file__).parent.parent
        log_path = base_path / cls.LOG_FILE
        log_path.parent.mkdir(parents=True, exist_ok=True)
        return log_path
    
    @classmethod
    def print_config(cls):
        """Print scalping configuration"""
        print("\n" + "="*60)
        print("⚡ BTC SCALPING BOT CONFIGURATION ⚡")
        print("="*60)
        print(f"Trading Mode: {cls.TRADING_MODE}")
        print(f"Trading Pair: {cls.TRADING_PAIR}")
        print(f"Candle Timeframe: {cls.CANDLE_TIMEFRAME}")
        print(f"\n📊 EXECUTION SPEED:")
        print(f"  Analysis Interval: {cls.ANALYSIS_INTERVAL}s")
        print(f"  Position Check: {cls.POSITION_CHECK_INTERVAL}s")
        print(f"  Order Type: {cls.ORDER_EXECUTION_TYPE}")
        print(f"\n💰 RISK MANAGEMENT:")
        print(f"  Position Size: {cls.MAX_POSITION_SIZE*100}%")
        print(f"  Stop Loss: {cls.STOP_LOSS_PCT*100}%")
        print(f"  Take Profit: {cls.TAKE_PROFIT_PCT*100}%")
        print(f"  Trailing Stop: {'Enabled' if cls.ENABLE_TRAILING_STOP else 'Disabled'}")
        print(f"\n⏱️  TIME LIMITS:")
        print(f"  Max Position Duration: {cls.MAX_POSITION_DURATION}s")
        print(f"  Min Position Duration: {cls.MIN_POSITION_DURATION}s")
        print(f"\n🎯 DAILY LIMITS:")
        print(f"  Max Daily Trades: {cls.MAX_DAILY_TRADES}")
        print(f"  Max Daily Loss: {cls.MAX_DAILY_LOSS*100}%")
        print(f"  Max Consecutive Losses: {cls.MAX_CONSECUTIVE_LOSSES}")
        print(f"\n💵 FEES & COSTS:")
        print(f"  Maker Fee: {cls.MAKER_FEE*100}%")
        print(f"  Taker Fee: {cls.TAKER_FEE*100}%")
        print(f"  Estimated Slippage: {cls.ESTIMATED_SLIPPAGE*100}%")
        total_cost = (cls.MAKER_FEE + cls.TAKER_FEE + cls.ESTIMATED_SLIPPAGE) * 100
        print(f"  Total Cost per Trade: ~{total_cost:.3f}%")
        print(f"\n🎲 STRATEGY:")
        print(f"  Confidence Threshold: {cls.CONFIDENCE_THRESHOLD*100}%")
        print(f"  AI Weight: {cls.AI_SIGNAL_WEIGHT*100}%")
        print(f"  Technical Weight: {cls.TECHNICAL_SIGNAL_WEIGHT*100}%")
        print(f"  Use AI for Scalping: {'Yes' if cls.USE_AI_FOR_SCALPING else 'No (Context Only)'}")
        
        if cls.TRADING_MODE == 'paper':
            print(f"\n💼 PAPER TRADING:")
            print(f"  Initial Balance: ${cls.INITIAL_BALANCE:,.2f}")
        
        print("="*60 + "\n")


# Validate configuration on import
config_errors, config_warnings = ScalpingConfig.validate()

if config_errors:
    print("❌ Configuration Errors:")
    for error in config_errors:
        print(f"  - {error}")
    print()

if config_warnings:
    print("⚠️  Configuration Warnings:")
    for warning in config_warnings:
        print(f"  - {warning}")
    print()

