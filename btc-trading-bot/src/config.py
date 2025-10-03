"""
Configuration module for BTC/USD Trading Bot
"""
import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
load_dotenv()

class Config:
    """Main configuration class for the trading bot"""
    
    # API Keys
    PERPLEXITY_API_KEY = os.getenv('PERPLEXITY_API_KEY', '')
    BINANCE_API_KEY = os.getenv('BINANCE_API_KEY', '')
    BINANCE_SECRET_KEY = os.getenv('BINANCE_SECRET_KEY', '')
    COINBASE_API_KEY = os.getenv('COINBASE_API_KEY', '')
    COINBASE_SECRET = os.getenv('COINBASE_SECRET', '')
    
    # Trading Parameters
    SYMBOL = 'BTCUSDT'  # Binance symbol format
    BASE_CURRENCY = 'BTC'
    QUOTE_CURRENCY = 'USDT'
    TRADING_PAIR = 'BTC/USDT'  # CCXT format
    
    # Risk Management
    MAX_POSITION_SIZE = 0.02  # 2% of portfolio per trade
    STOP_LOSS_PCT = 0.02      # 2% stop loss
    TAKE_PROFIT_PCT = 0.04    # 4% take profit
    MAX_DAILY_LOSS = 0.05     # 5% maximum daily loss
    EMERGENCY_STOP_LOSS = 0.10  # 10% total portfolio loss triggers emergency stop
    
    # AI Parameters
    ANALYSIS_INTERVAL = 300   # 5 minutes between analyses
    CONFIDENCE_THRESHOLD = 0.7  # Minimum confidence to execute trade
    # Valid Perplexity models (2025): sonar, sonar-pro, sonar-reasoning, sonar-reasoning-pro
    # Old models (llama-3.1-sonar-*) deprecated after April 2025
    # Check https://docs.perplexity.ai/changelog/changelog for updates
    PERPLEXITY_MODEL = os.getenv('PERPLEXITY_MODEL', 'sonar')
    PERPLEXITY_RATE_LIMIT = 1  # Seconds between API calls
    
    # Database
    DB_PATH = 'data/btc_trading.db'
    
    # Trading Mode
    TRADING_MODE = os.getenv('TRADING_MODE', 'paper')  # 'paper' or 'live'
    INITIAL_BALANCE = float(os.getenv('INITIAL_BALANCE', '10000'))
    
    # Exchange Settings
    USE_SANDBOX = True  # Use testnet for initial testing
    ENABLE_RATE_LIMIT = True
    
    # Logging
    LOG_LEVEL = 'INFO'
    LOG_FILE = 'logs/trading_bot.log'
    
    # Performance Targets
    TARGET_WIN_RATE = 0.60  # 60% win rate target
    TARGET_PROFIT_FACTOR = 1.5
    TARGET_MAX_DRAWDOWN = 0.15  # 15% max drawdown
    TARGET_MONTHLY_RETURN = 0.10  # 10% monthly return target
    
    # Technical Indicators Settings
    RSI_PERIOD = 14
    RSI_OVERBOUGHT = 70
    RSI_OVERSOLD = 30
    MACD_FAST = 12
    MACD_SLOW = 26
    MACD_SIGNAL = 9
    SMA_SHORT = 20
    SMA_LONG = 50
    BB_PERIOD = 20
    BB_STD = 2
    
    # Signal Weights
    AI_SIGNAL_WEIGHT = 0.6  # 60% weight to AI signals
    TECHNICAL_SIGNAL_WEIGHT = 0.4  # 40% weight to technical signals
    
    @classmethod
    def validate(cls):
        """Validate configuration"""
        errors = []
        
        if not cls.PERPLEXITY_API_KEY:
            errors.append("PERPLEXITY_API_KEY is not set")
        
        if cls.TRADING_MODE == 'live':
            if not cls.BINANCE_API_KEY or not cls.BINANCE_SECRET_KEY:
                errors.append("Binance API keys are required for live trading")
        
        if cls.MAX_POSITION_SIZE <= 0 or cls.MAX_POSITION_SIZE > 1:
            errors.append("MAX_POSITION_SIZE must be between 0 and 1")
        
        if cls.CONFIDENCE_THRESHOLD <= 0 or cls.CONFIDENCE_THRESHOLD > 1:
            errors.append("CONFIDENCE_THRESHOLD must be between 0 and 1")
        
        return errors
    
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
        """Print current configuration (excluding sensitive data)"""
        print("\n" + "="*50)
        print("BTC/USD Trading Bot Configuration")
        print("="*50)
        print(f"Trading Mode: {cls.TRADING_MODE}")
        print(f"Trading Pair: {cls.TRADING_PAIR}")
        print(f"Max Position Size: {cls.MAX_POSITION_SIZE*100}%")
        print(f"Stop Loss: {cls.STOP_LOSS_PCT*100}%")
        print(f"Take Profit: {cls.TAKE_PROFIT_PCT*100}%")
        print(f"Confidence Threshold: {cls.CONFIDENCE_THRESHOLD*100}%")
        print(f"Analysis Interval: {cls.ANALYSIS_INTERVAL}s")
        print(f"Perplexity API Key: {'✓ Set' if cls.PERPLEXITY_API_KEY else '✗ Not Set'}")
        
        if cls.TRADING_MODE == 'live':
            print(f"Binance API Key: {'✓ Set' if cls.BINANCE_API_KEY else '✗ Not Set'}")
        else:
            print(f"Initial Paper Balance: ${cls.INITIAL_BALANCE:,.2f}")
        
        print("="*50 + "\n")


# Validate configuration on import
config_errors = Config.validate()
if config_errors:
    print("⚠️  Configuration Warnings:")
    for error in config_errors:
        print(f"  - {error}")
    print()

