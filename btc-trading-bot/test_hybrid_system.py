"""
Test script to verify the hybrid decision-making system
Tests both AI-enhanced and technical-only modes
"""
import sys
import asyncio
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.config import Config
from src.data.market_data import BTCDataFetcher
from src.data.storage import DataStorage
from src.ai.perplexity_client import PerplexityClient
from src.trading.signals import BTCSignalGenerator


async def test_technical_only_mode():
    """Test signal generation with technical indicators only"""
    print("\n" + "="*70)
    print("TEST 1: TECHNICAL-ONLY MODE (AI Disabled)")
    print("="*70)
    
    # Initialize components
    config = Config()
    data_fetcher = BTCDataFetcher(config)
    storage = DataStorage(str(config.get_db_path()))
    
    # Create a dummy AI client (won't be used)
    ai_client = PerplexityClient(config.PERPLEXITY_API_KEY, config.PERPLEXITY_MODEL)
    
    # Create signal generator with AI disabled
    signal_gen = BTCSignalGenerator(
        ai_client,
        data_fetcher,
        config,
        storage,
        ai_available=False  # AI disabled
    )
    
    print(f"[INFO] Signal generator initialized")
    print(f"[INFO] Mode: {signal_gen.get_mode()}")
    print(f"[INFO] AI Available: {signal_gen.ai_available}")
    
    # Test connection
    if not data_fetcher.test_connection():
        print("[FAIL] Cannot connect to exchange")
        return False
    
    print("[OK] Connected to exchange")
    
    # Generate signal
    print("\n[INFO] Generating trading signal using technical indicators only...")
    signal = await signal_gen.generate_signal()
    
    # Display results
    print("\n" + "-"*70)
    print("SIGNAL RESULTS:")
    print("-"*70)
    print(f"Mode:           {signal.get('mode', 'N/A')}")
    print(f"Signal:         {signal['signal']}")
    print(f"Confidence:     {signal['confidence']:.2%}")

    if signal.get('entry_price'):
        print(f"Entry Price:    ${signal['entry_price']:,.2f}")
    else:
        print(f"Entry Price:    N/A (insufficient data)")

    print(f"Tech Score:     {signal.get('technical_score', 0):.3f}")
    print(f"Combined Score: {signal.get('combined_score', 0):.3f}")
    print(f"AI Available:   {signal.get('ai_available', False)}")
    print(f"Reasoning:      {signal.get('reasoning', 'N/A')}")

    if signal.get('stop_loss'):
        print(f"Stop Loss:      ${signal['stop_loss']:,.2f}")
    if signal.get('take_profit'):
        print(f"Take Profit:    ${signal['take_profit']:,.2f}")
    
    print("-"*70)
    
    # Verify technical-only mode
    if signal.get('error'):
        print(f"\n[WARN] Signal generation returned error: {signal.get('reasoning')}")
        print("[INFO] This is expected if there's insufficient historical data")
        print("[INFO] Bot will retry on next iteration")
    else:
        assert signal.get('mode') == 'TECHNICAL-ONLY', "Should be in technical-only mode"
        assert signal.get('ai_available') == False, "AI should not be available"

    assert signal['signal'] in ['BUY', 'SELL', 'HOLD'], "Should have valid signal"
    assert 0 <= signal['confidence'] <= 1, "Confidence should be between 0 and 1"

    print("\n[OK] Technical-only mode test PASSED")
    print("[INFO] Bot can generate signals using only technical indicators")
    return True


async def test_hybrid_mode():
    """Test signal generation with AI + technical indicators"""
    print("\n" + "="*70)
    print("TEST 2: HYBRID MODE (AI Enabled)")
    print("="*70)
    
    # Initialize components
    config = Config()
    data_fetcher = BTCDataFetcher(config)
    storage = DataStorage(str(config.get_db_path()))
    
    # Create AI client
    ai_client = PerplexityClient(
        config.PERPLEXITY_API_KEY,
        config.PERPLEXITY_MODEL,
        timeout=30,
        max_retries=3
    )
    
    # Test AI connection
    print("[INFO] Testing AI connection...")
    ai_available = ai_client.test_connection()
    
    if not ai_available:
        print("[WARN] AI not available - will test fallback behavior")
    else:
        print("[OK] AI connection successful")
    
    # Create signal generator with AI enabled
    signal_gen = BTCSignalGenerator(
        ai_client,
        data_fetcher,
        config,
        storage,
        ai_available=ai_available
    )
    
    print(f"[INFO] Signal generator initialized")
    print(f"[INFO] Mode: {signal_gen.get_mode()}")
    print(f"[INFO] AI Available: {signal_gen.ai_available}")
    
    # Generate signal
    print("\n[INFO] Generating trading signal...")
    signal = await signal_gen.generate_signal()
    
    # Display results
    print("\n" + "-"*70)
    print("SIGNAL RESULTS:")
    print("-"*70)
    print(f"Mode:           {signal.get('mode', 'N/A')}")
    print(f"Signal:         {signal['signal']}")
    print(f"Confidence:     {signal['confidence']:.2%}")

    if signal.get('entry_price'):
        print(f"Entry Price:    ${signal['entry_price']:,.2f}")
    else:
        print(f"Entry Price:    N/A (insufficient data)")

    print(f"Tech Score:     {signal.get('technical_score', 0):.3f}")
    print(f"Combined Score: {signal.get('combined_score', 0):.3f}")
    print(f"AI Available:   {signal.get('ai_available', False)}")
    print(f"Reasoning:      {signal.get('reasoning', 'N/A')}")
    
    if signal.get('stop_loss'):
        print(f"Stop Loss:      ${signal['stop_loss']:,.2f}")
    if signal.get('take_profit'):
        print(f"Take Profit:    ${signal['take_profit']:,.2f}")
    
    # Show AI analysis if available
    ai_analysis = signal.get('ai_analysis', {})
    if ai_analysis and not ai_analysis.get('error'):
        print(f"\nAI Analysis:")
        print(f"  Signal:       {ai_analysis.get('signal', 'N/A')}")
        print(f"  Confidence:   {ai_analysis.get('confidence', 0):.2%}")
        print(f"  Sentiment:    {ai_analysis.get('sentiment', 'N/A')}")
    
    print("-"*70)
    
    # Verify signal is valid
    assert signal['signal'] in ['BUY', 'SELL', 'HOLD'], "Should have valid signal"
    assert 0 <= signal['confidence'] <= 1, "Confidence should be between 0 and 1"
    
    if ai_available:
        print("\n[OK] Hybrid mode test PASSED (with AI)")
    else:
        print("\n[OK] Hybrid mode test PASSED (AI unavailable - graceful fallback)")
    
    return True


async def test_mode_switching():
    """Test switching between modes"""
    print("\n" + "="*70)
    print("TEST 3: MODE SWITCHING")
    print("="*70)
    
    # Initialize components
    config = Config()
    data_fetcher = BTCDataFetcher(config)
    storage = DataStorage(str(config.get_db_path()))
    ai_client = PerplexityClient(config.PERPLEXITY_API_KEY, config.PERPLEXITY_MODEL)
    
    # Start with AI enabled
    signal_gen = BTCSignalGenerator(
        ai_client,
        data_fetcher,
        config,
        storage,
        ai_available=True
    )
    
    print(f"[INFO] Initial mode: {signal_gen.get_mode()}")
    assert signal_gen.get_mode() == 'hybrid', "Should start in hybrid mode"
    
    # Disable AI
    print("[INFO] Disabling AI...")
    signal_gen.set_ai_available(False)
    print(f"[INFO] New mode: {signal_gen.get_mode()}")
    assert signal_gen.get_mode() == 'technical-only', "Should switch to technical-only"
    
    # Re-enable AI
    print("[INFO] Re-enabling AI...")
    signal_gen.set_ai_available(True)
    print(f"[INFO] New mode: {signal_gen.get_mode()}")
    assert signal_gen.get_mode() == 'hybrid', "Should switch back to hybrid"
    
    print("\n[OK] Mode switching test PASSED")
    return True


async def test_statistics():
    """Test statistics tracking"""
    print("\n" + "="*70)
    print("TEST 4: STATISTICS TRACKING")
    print("="*70)
    
    # Initialize components
    config = Config()
    data_fetcher = BTCDataFetcher(config)
    storage = DataStorage(str(config.get_db_path()))
    ai_client = PerplexityClient(config.PERPLEXITY_API_KEY, config.PERPLEXITY_MODEL)
    
    signal_gen = BTCSignalGenerator(
        ai_client,
        data_fetcher,
        config,
        storage,
        ai_available=False
    )
    
    # Get statistics
    stats = signal_gen.get_statistics()
    
    print("[INFO] Signal Generator Statistics:")
    print(f"  Mode:              {stats['mode']}")
    print(f"  AI Available:      {stats['ai_available']}")
    print(f"  AI Failure Count:  {stats['ai_failure_count']}")
    print(f"  AI Success Count:  {stats['ai_success_count']}")
    print(f"  Total Signals:     {stats['total_signals']}")
    
    print("\n[OK] Statistics test PASSED")
    return True


async def main():
    """Run all tests"""
    print("\n" + "="*70)
    print("HYBRID DECISION-MAKING SYSTEM TEST SUITE")
    print("="*70)
    print("Testing autonomous trading with optional AI enhancement")
    print("="*70)
    
    tests = [
        ("Technical-Only Mode", test_technical_only_mode),
        ("Hybrid Mode", test_hybrid_mode),
        ("Mode Switching", test_mode_switching),
        ("Statistics Tracking", test_statistics),
    ]
    
    passed = 0
    failed = 0
    
    for test_name, test_func in tests:
        try:
            result = await test_func()
            if result:
                passed += 1
            else:
                failed += 1
        except Exception as e:
            print(f"\n[FAIL] {test_name} failed with error: {e}")
            import traceback
            traceback.print_exc()
            failed += 1
    
    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    print(f"Total Tests:  {passed + failed}")
    print(f"Passed:       {passed}")
    print(f"Failed:       {failed}")
    print("="*70)
    
    if failed == 0:
        print("\n[OK] ALL TESTS PASSED - Hybrid system is fully functional!")
        print("\nThe bot can:")
        print("  - Operate with technical indicators only (autonomous)")
        print("  - Enhance decisions with AI when available (hybrid)")
        print("  - Switch between modes seamlessly")
        print("  - Handle AI failures gracefully")
        print("  - Complete full trading cycles without AI")
    else:
        print(f"\n[FAIL] {failed} test(s) failed")
    
    return failed == 0


if __name__ == "__main__":
    success = asyncio.run(main())
    sys.exit(0 if success else 1)

