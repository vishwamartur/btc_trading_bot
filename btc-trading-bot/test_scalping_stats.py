"""
Test script to verify statistics display works with 0 trades
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.scalping_config import ScalpingConfig
from src.trading.scalping_trader import ScalpingPaperTrader
from src.data.storage import DataStorage

print("="*60)
print("Testing Scalping Statistics Display")
print("="*60)

# Initialize trader with 0 trades
config = ScalpingConfig
storage = DataStorage(str(config.get_db_path()))
trader = ScalpingPaperTrader(config.INITIAL_BALANCE, config, storage)

print("\n1. Testing get_statistics() with 0 trades...")
stats = trader.get_statistics()

print("\nReturned statistics:")
for key, value in stats.items():
    print(f"  {key}: {value}")

print("\n2. Testing all required keys are present...")
required_keys = [
    'total_trades',
    'winning_trades',
    'losing_trades',
    'win_rate',
    'avg_pnl',
    'total_pnl',
    'daily_trades',
    'daily_pnl',
    'consecutive_losses'
]

missing_keys = []
for key in required_keys:
    if key not in stats:
        missing_keys.append(key)
        print(f"  ❌ Missing key: {key}")
    else:
        print(f"  ✅ Found key: {key} = {stats[key]}")

if missing_keys:
    print(f"\n❌ TEST FAILED: Missing keys: {missing_keys}")
    sys.exit(1)
else:
    print("\n✅ TEST PASSED: All required keys present")

print("\n3. Testing statistics display formatting...")
try:
    print(f"\n{'='*60}")
    print(f"📊 SCALPING STATISTICS")
    print(f"{'='*60}")
    print(f"  Total Trades: {stats.get('total_trades', 0)}")
    
    if stats.get('total_trades', 0) > 0:
        print(f"  Win Rate: {stats.get('win_rate', 0):.1%}")
        print(f"  Avg P&L: ${stats.get('avg_pnl', 0):+,.2f}")
        print(f"  Total P&L: ${stats.get('total_pnl', 0):+,.2f}")
    
    print(f"  Daily Trades: {stats.get('daily_trades', 0)}")
    print(f"  Daily P&L: ${stats.get('daily_pnl', 0):+,.2f}")
    print(f"  Consecutive Losses: {stats.get('consecutive_losses', 0)}")
    
    portfolio_value = trader.get_portfolio_value(100000)  # Mock price
    print(f"  Portfolio Value: ${portfolio_value:,.2f}")
    print(f"  Total Return: {((portfolio_value - config.INITIAL_BALANCE) / config.INITIAL_BALANCE):.2%}")
    print(f"{'='*60}\n")
    
    print("✅ TEST PASSED: Statistics display works correctly")
    
except Exception as e:
    print(f"\n❌ TEST FAILED: Error displaying statistics: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n" + "="*60)
print("✅ ALL TESTS PASSED")
print("="*60)

