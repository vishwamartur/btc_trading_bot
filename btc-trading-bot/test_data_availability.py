"""
Test script to diagnose historical data availability
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.config import Config
from src.data.market_data import BTCDataFetcher


def test_data_availability():
    """Test and display data availability information"""
    print("\n" + "="*70)
    print("HISTORICAL DATA AVAILABILITY TEST")
    print("="*70)
    
    # Initialize
    config = Config()
    data_fetcher = BTCDataFetcher(config)
    
    print("\n" + "-"*70)
    print("CONFIGURATION:")
    print("-"*70)
    print(f"Trading Mode:     {config.TRADING_MODE}")
    print(f"Using Sandbox:    {config.USE_SANDBOX}")
    print(f"Symbol:           {config.SYMBOL}")
    print(f"Exchange:         Binance")
    
    # Get availability info
    print("\n" + "-"*70)
    print("DATA SOURCE INFORMATION:")
    print("-"*70)
    
    info = data_fetcher.get_data_availability_info()
    
    print(f"Exchange Connected:     {info['exchange_connected']}")
    print(f"Mainnet Available:      {info['mainnet_available']}")
    print(f"Using Sandbox:          {info['using_sandbox']}")
    print(f"Data Source:            {info['data_source'].upper()}")
    print(f"Cached Candles:         {info['cached_candles']}")
    print(f"Available Candles:      {info.get('available_candles', 'N/A')}")
    print(f"Sufficient Data:        {info.get('sufficient_data', False)}")
    
    if 'error' in info:
        print(f"Error:                  {info['error']}")
    
    # Test different timeframes
    print("\n" + "-"*70)
    print("TESTING DIFFERENT TIMEFRAMES:")
    print("-"*70)
    
    timeframes = ['1h', '4h', '1d']
    for tf in timeframes:
        print(f"\nTimeframe: {tf}")
        data = data_fetcher.get_historical_data(timeframe=tf, limit=100)
        if data is not None:
            print(f"  ✓ Received {len(data)} candles")
            print(f"  ✓ Date range: {data.index[0]} to {data.index[-1]}")
            if len(data) >= 50:
                print(f"  ✓ Sufficient for technical analysis")
            else:
                print(f"  ✗ Insufficient (need 50+, got {len(data)})")
        else:
            print(f"  ✗ Failed to fetch data")
    
    # Summary
    print("\n" + "="*70)
    print("SUMMARY:")
    print("="*70)
    
    if info.get('sufficient_data', False):
        print("✅ PASSED: Sufficient historical data available")
        print("✅ Bot can generate trading signals")
        print("\nThe bot is ready to run:")
        print("  python main.py --mode paper")
    else:
        print("❌ FAILED: Insufficient historical data")
        print("\nPossible solutions:")
        print("1. Wait a few minutes and try again (data may accumulate)")
        print("2. Check your internet connection")
        print("3. Verify Binance API is accessible")
        
        if not info['mainnet_available']:
            print("4. Mainnet connection failed - check firewall/proxy settings")
    
    print("="*70 + "\n")


if __name__ == "__main__":
    test_data_availability()

