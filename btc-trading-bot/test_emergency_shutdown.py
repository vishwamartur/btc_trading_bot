"""
Test script to verify emergency shutdown fix
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.scalping_config import ScalpingConfig
from src.trading.risk_manager import BTCRiskManager

print("="*70)
print("🧪 EMERGENCY SHUTDOWN FIX TEST")
print("="*70)

# Initialize risk manager
config = ScalpingConfig
risk_manager = BTCRiskManager(config)

print("\n1️⃣ CONFIGURATION CHECK:")
print(f"  Initial Balance: ${config.INITIAL_BALANCE:,.2f}")
print(f"  Max Daily Loss: {config.MAX_DAILY_LOSS:.1%} (${config.INITIAL_BALANCE * config.MAX_DAILY_LOSS:,.2f})")
print(f"  Emergency Stop Loss: {config.EMERGENCY_STOP_LOSS:.1%} (${config.INITIAL_BALANCE * config.EMERGENCY_STOP_LOSS:,.2f})")
print(f"  Max Position Duration: {config.MAX_POSITION_DURATION}s")

print("\n2️⃣ TESTING EMERGENCY SHUTDOWN LOGIC:")

# Test 1: Small loss ($1.18) - should NOT trigger
print("\n  Test 1: Small loss ($1.18)")
risk_manager.daily_pnl = -1.18
portfolio_value = config.INITIAL_BALANCE - 1.18
should_shutdown, reason = risk_manager.emergency_shutdown_check(portfolio_value, config.INITIAL_BALANCE)
if should_shutdown:
    print(f"    ❌ FAILED: Emergency shutdown triggered!")
    print(f"       Reason: {reason}")
else:
    print(f"    ✅ PASSED: No emergency shutdown (correct)")

# Test 2: Moderate loss ($50) - should NOT trigger
print("\n  Test 2: Moderate loss ($50)")
risk_manager.daily_pnl = -50.0
portfolio_value = config.INITIAL_BALANCE - 50.0
should_shutdown, reason = risk_manager.emergency_shutdown_check(portfolio_value, config.INITIAL_BALANCE)
if should_shutdown:
    print(f"    ❌ FAILED: Emergency shutdown triggered!")
    print(f"       Reason: {reason}")
else:
    print(f"    ✅ PASSED: No emergency shutdown (correct)")

# Test 3: 3% daily loss ($300) - should NOT trigger (at limit)
print("\n  Test 3: 3% daily loss ($300)")
risk_manager.daily_pnl = -300.0
portfolio_value = config.INITIAL_BALANCE - 300.0
should_shutdown, reason = risk_manager.emergency_shutdown_check(portfolio_value, config.INITIAL_BALANCE)
if should_shutdown:
    print(f"    ❌ FAILED: Emergency shutdown triggered at daily limit!")
    print(f"       Reason: {reason}")
else:
    print(f"    ✅ PASSED: No emergency shutdown (correct - at limit but not over)")

# Test 4: 5% daily loss ($500) - should NOT trigger (below 6% emergency threshold)
print("\n  Test 4: 5% daily loss ($500)")
risk_manager.daily_pnl = -500.0
portfolio_value = config.INITIAL_BALANCE - 500.0
should_shutdown, reason = risk_manager.emergency_shutdown_check(portfolio_value, config.INITIAL_BALANCE)
if should_shutdown:
    print(f"    ❌ FAILED: Emergency shutdown triggered!")
    print(f"       Reason: {reason}")
else:
    print(f"    ✅ PASSED: No emergency shutdown (correct - below 6% threshold)")

# Test 5: 6% daily loss ($600) - SHOULD trigger (2x daily loss limit)
print("\n  Test 5: 6% daily loss ($600) - SHOULD trigger")
risk_manager.daily_pnl = -600.0
portfolio_value = config.INITIAL_BALANCE - 600.0
should_shutdown, reason = risk_manager.emergency_shutdown_check(portfolio_value, config.INITIAL_BALANCE)
if should_shutdown:
    print(f"    ✅ PASSED: Emergency shutdown triggered (correct)")
    print(f"       Reason: {reason}")
else:
    print(f"    ❌ FAILED: Emergency shutdown should have triggered!")

# Test 6: 5% portfolio loss ($500) - SHOULD trigger (emergency stop loss)
print("\n  Test 6: 5% portfolio loss ($500) - SHOULD trigger")
risk_manager.daily_pnl = -500.0
portfolio_value = config.INITIAL_BALANCE * 0.95  # 5% loss
should_shutdown, reason = risk_manager.emergency_shutdown_check(portfolio_value, config.INITIAL_BALANCE)
if should_shutdown:
    print(f"    ✅ PASSED: Emergency shutdown triggered (correct)")
    print(f"       Reason: {reason}")
else:
    print(f"    ❌ FAILED: Emergency shutdown should have triggered!")

# Test 7: 5 consecutive losses - SHOULD trigger
print("\n  Test 7: 5 consecutive losses - SHOULD trigger")
risk_manager.daily_pnl = -50.0
risk_manager.consecutive_losses = 5
portfolio_value = config.INITIAL_BALANCE - 50.0
should_shutdown, reason = risk_manager.emergency_shutdown_check(portfolio_value, config.INITIAL_BALANCE)
if should_shutdown:
    print(f"    ✅ PASSED: Emergency shutdown triggered (correct)")
    print(f"       Reason: {reason}")
else:
    print(f"    ❌ FAILED: Emergency shutdown should have triggered!")

print("\n3️⃣ TESTING DAILY LOSS LIMIT CHECK:")

# Reset for signal evaluation tests
risk_manager.daily_pnl = 0
risk_manager.consecutive_losses = 0

# Test signal evaluation with small loss
print("\n  Test 8: Signal evaluation with $1.18 loss")
risk_manager.daily_pnl = -1.18
test_signal = {
    'signal': 'BUY',
    'confidence': 0.60,
    'position_size': 0.05,
    'entry_price': 100000
}
result = risk_manager.evaluate_signal(test_signal)
if result:
    print(f"    ✅ PASSED: Signal accepted (correct)")
else:
    print(f"    ❌ FAILED: Signal rejected (should be accepted)")

# Test signal evaluation at daily loss limit
print("\n  Test 9: Signal evaluation at $300 loss (3% limit)")
risk_manager.daily_pnl = -300.0
result = risk_manager.evaluate_signal(test_signal)
if result:
    print(f"    ❌ FAILED: Signal accepted (should be rejected at limit)")
else:
    print(f"    ✅ PASSED: Signal rejected (correct - at daily limit)")

# Test signal evaluation over daily loss limit
print("\n  Test 10: Signal evaluation at $350 loss (over 3% limit)")
risk_manager.daily_pnl = -350.0
result = risk_manager.evaluate_signal(test_signal)
if result:
    print(f"    ❌ FAILED: Signal accepted (should be rejected)")
else:
    print(f"    ✅ PASSED: Signal rejected (correct - over daily limit)")

print("\n4️⃣ SUMMARY:")
print(f"\n  Emergency Shutdown Thresholds:")
print(f"    Daily Loss Limit: ${config.INITIAL_BALANCE * config.MAX_DAILY_LOSS:,.2f} (3%)")
print(f"    Emergency Shutdown: ${config.INITIAL_BALANCE * config.MAX_DAILY_LOSS * 2:,.2f} (6%)")
print(f"    Portfolio Stop Loss: ${config.INITIAL_BALANCE * config.EMERGENCY_STOP_LOSS:,.2f} (5%)")
print(f"    Max Consecutive Losses: 5")

print(f"\n  Expected Behavior:")
print(f"    ✅ $1 loss: Continue trading")
print(f"    ✅ $50 loss: Continue trading")
print(f"    ✅ $300 loss: Stop new trades (daily limit)")
print(f"    ✅ $600 loss: Emergency shutdown (2x daily limit)")
print(f"    ✅ 5% portfolio loss: Emergency shutdown")
print(f"    ✅ 5 consecutive losses: Emergency shutdown")

print(f"\n  Time-Based Exit:")
print(f"    Max Position Duration: {config.MAX_POSITION_DURATION}s (was 60s)")
print(f"    Gives trades more time to reach 0.8% profit target")

print("\n" + "="*70)
print("✅ TEST COMPLETE")
print("="*70)

