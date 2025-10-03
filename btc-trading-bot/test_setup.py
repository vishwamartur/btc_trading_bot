"""
Setup verification script for BTC Trading Bot
Run this to verify your installation and configuration
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

def test_imports():
    """Test if all required packages are installed"""
    print("\n" + "="*60)
    print("📦 Testing Package Imports")
    print("="*60)
    
    packages = [
        ('ccxt', 'CCXT (Exchange Library)'),
        ('pandas', 'Pandas (Data Analysis)'),
        ('numpy', 'NumPy (Numerical Computing)'),
        ('requests', 'Requests (HTTP Library)'),
        ('websocket', 'WebSocket Client'),
        ('matplotlib', 'Matplotlib (Plotting)'),
        ('sklearn', 'Scikit-learn (ML)'),
        ('dotenv', 'Python-dotenv (Environment)'),
    ]
    
    all_passed = True
    for package, name in packages:
        try:
            __import__(package)
            print(f"✅ {name}")
        except ImportError:
            print(f"❌ {name} - NOT INSTALLED")
            all_passed = False
    
    return all_passed


def test_configuration():
    """Test configuration"""
    print("\n" + "="*60)
    print("⚙️  Testing Configuration")
    print("="*60)
    
    try:
        from src.config import Config
        
        # Check API keys
        if Config.PERPLEXITY_API_KEY:
            print(f"✅ Perplexity API Key: Set ({len(Config.PERPLEXITY_API_KEY)} chars)")
        else:
            print("❌ Perplexity API Key: NOT SET")
            print("   → Add PERPLEXITY_API_KEY to .env file")
        
        # Check trading mode
        print(f"✅ Trading Mode: {Config.TRADING_MODE}")
        
        # Check initial balance
        print(f"✅ Initial Balance: ${Config.INITIAL_BALANCE:,.2f}")
        
        # Check risk parameters
        print(f"✅ Max Position Size: {Config.MAX_POSITION_SIZE*100}%")
        print(f"✅ Stop Loss: {Config.STOP_LOSS_PCT*100}%")
        print(f"✅ Take Profit: {Config.TAKE_PROFIT_PCT*100}%")
        
        return True
        
    except Exception as e:
        print(f"❌ Configuration Error: {e}")
        return False


def test_data_fetcher():
    """Test market data fetcher"""
    print("\n" + "="*60)
    print("📊 Testing Market Data Fetcher")
    print("="*60)
    
    try:
        from src.config import Config
        from src.data.market_data import BTCDataFetcher
        
        fetcher = BTCDataFetcher(Config)
        
        # Test connection
        if fetcher.test_connection():
            print("✅ Exchange connection successful")
            
            # Test current price
            price_data = fetcher.get_current_price()
            if price_data:
                print(f"✅ Current BTC Price: ${price_data['price']:,.2f}")
                print(f"   24h Change: {price_data['change_24h']:+.2f}%")
            
            # Test historical data
            historical = fetcher.get_historical_data(timeframe='1h', limit=10)
            if historical is not None:
                print(f"✅ Historical data: {len(historical)} candles fetched")
            
            return True
        else:
            print("❌ Exchange connection failed")
            return False
            
    except Exception as e:
        print(f"❌ Data Fetcher Error: {e}")
        return False


def test_technical_indicators():
    """Test technical indicators"""
    print("\n" + "="*60)
    print("📈 Testing Technical Indicators")
    print("="*60)
    
    try:
        from src.config import Config
        from src.data.market_data import BTCDataFetcher
        from src.data.indicators import TechnicalIndicators
        
        fetcher = BTCDataFetcher(Config)
        data = fetcher.get_historical_data(timeframe='1h', limit=100)
        
        if data is not None:
            indicators = TechnicalIndicators.calculate_all_indicators(data, Config)
            
            print(f"✅ RSI: {indicators['rsi']:.2f}")
            print(f"✅ MACD: {indicators['macd']:.4f}")
            print(f"✅ SMA 20: ${indicators['sma_20']:,.2f}")
            print(f"✅ SMA 50: ${indicators['sma_50']:,.2f}")
            print(f"✅ Bollinger Bands: ${indicators['bb_lower']:,.2f} - ${indicators['bb_upper']:,.2f}")
            
            return True
        else:
            print("❌ Could not fetch data for indicators")
            return False
            
    except Exception as e:
        print(f"❌ Technical Indicators Error: {e}")
        return False


def test_ai_client():
    """Test Perplexity AI client"""
    print("\n" + "="*60)
    print("🤖 Testing Perplexity AI Client")
    print("="*60)
    
    try:
        from src.config import Config
        from src.ai.perplexity_client import PerplexityClient
        
        if not Config.PERPLEXITY_API_KEY:
            print("❌ Perplexity API Key not set")
            print("   → Add PERPLEXITY_API_KEY to .env file")
            return False
        
        # Initialize with longer timeout (30 seconds) and retry logic
        client = PerplexityClient(
            Config.PERPLEXITY_API_KEY,
            Config.PERPLEXITY_MODEL,
            timeout=30,
            max_retries=3
        )

        print("[INFO] Testing connection with 30-second timeout and 3 retry attempts...")
        if client.test_connection():
            print("✅ Perplexity AI connection successful")
            print(f"✅ Model: {Config.PERPLEXITY_MODEL}")
            return True
        else:
            print("❌ Perplexity AI connection failed")
            return False
            
    except Exception as e:
        print(f"❌ AI Client Error: {e}")
        return False


def test_database():
    """Test database"""
    print("\n" + "="*60)
    print("💾 Testing Database")
    print("="*60)
    
    try:
        from src.config import Config
        from src.data.storage import DataStorage
        
        storage = DataStorage(str(Config.get_db_path()))
        print("✅ Database initialized successfully")
        print(f"✅ Database path: {Config.get_db_path()}")
        
        return True
        
    except Exception as e:
        print(f"❌ Database Error: {e}")
        return False


def main():
    """Run all tests"""
    print("\n" + "="*70)
    print("🔍 BTC TRADING BOT - SETUP VERIFICATION")
    print("="*70)
    
    results = {
        'Imports': test_imports(),
        'Configuration': test_configuration(),
        'Database': test_database(),
        'Market Data': test_data_fetcher(),
        'Technical Indicators': test_technical_indicators(),
        'AI Client': test_ai_client(),
    }
    
    # Summary
    print("\n" + "="*70)
    print("📋 VERIFICATION SUMMARY")
    print("="*70)
    
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    all_passed = all(results.values())
    
    print("="*70)
    
    if all_passed:
        print("\n🎉 ALL TESTS PASSED!")
        print("\nYou're ready to start trading!")
        print("\nNext steps:")
        print("  1. python main.py --test     # Test connections")
        print("  2. python main.py --mode paper  # Start paper trading")
    else:
        print("\n⚠️  SOME TESTS FAILED")
        print("\nPlease fix the issues above before running the bot.")
        print("\nCommon fixes:")
        print("  1. Install missing packages: pip install -r requirements.txt")
        print("  2. Create .env file: cp .env.example .env")
        print("  3. Add your Perplexity API key to .env")
    
    print()
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())

