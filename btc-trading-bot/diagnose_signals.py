"""
Diagnostic script to check why the scalping bot isn't executing trades
"""
import sys
import asyncio
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / 'src'))

from src.scalping_config import ScalpingConfig
from src.data.market_data import BTCDataFetcher
from src.trading.scalping_signals import ScalpingSignalGenerator
from src.ai.perplexity_client import PerplexityClient

print("="*70)
print("🔍 SCALPING BOT SIGNAL DIAGNOSTIC")
print("="*70)

# Initialize components
config = ScalpingConfig
data_fetcher = BTCDataFetcher(config)
ai_client = PerplexityClient(config)
signal_generator = ScalpingSignalGenerator(ai_client, data_fetcher, config, storage=None, ai_available=False)

print("\n1️⃣ CONFIGURATION CHECK:")
print(f"  Confidence Threshold: {config.CONFIDENCE_THRESHOLD:.1%}")
print(f"  Min Momentum Score: {config.MIN_MOMENTUM_SCORE}")
print(f"  Min Volume Ratio: {config.MIN_VOLUME_RATIO}x")
print(f"  Require Volume Confirmation: {config.REQUIRE_VOLUME_CONFIRMATION}")
print(f"  Take Profit: {config.TAKE_PROFIT_PCT:.2%}")
print(f"  Stop Loss: {config.STOP_LOSS_PCT:.2%}")

print("\n2️⃣ MARKET DATA CHECK:")
market_data = data_fetcher.get_current_price()
if market_data:
    print(f"  ✅ Current Price: ${market_data['price']:,.2f}")
    print(f"  ✅ Market data available")
else:
    print(f"  ❌ Failed to fetch market data")
    sys.exit(1)

print("\n3️⃣ HISTORICAL DATA CHECK:")
historical_data = data_fetcher.get_historical_data(
    timeframe=config.CANDLE_TIMEFRAME,
    limit=config.CANDLES_REQUIRED
)
if historical_data is not None and len(historical_data) > 0:
    print(f"  ✅ Historical data: {len(historical_data)} candles")
    print(f"  ✅ Timeframe: {config.CANDLE_TIMEFRAME}")
else:
    print(f"  ❌ Failed to fetch historical data")
    sys.exit(1)

print("\n4️⃣ TECHNICAL INDICATORS CHECK:")
# Calculate indicators manually to see values
import pandas as pd
import numpy as np

df = historical_data.copy()

# RSI
delta = df['close'].diff()
gain = (delta.where(delta > 0, 0)).rolling(window=config.RSI_PERIOD).mean()
loss = (-delta.where(delta < 0, 0)).rolling(window=config.RSI_PERIOD).mean()
rs = gain / loss
rsi = 100 - (100 / (1 + rs))
current_rsi = rsi.iloc[-1]

# MACD
ema_fast = df['close'].ewm(span=config.MACD_FAST, adjust=False).mean()
ema_slow = df['close'].ewm(span=config.MACD_SLOW, adjust=False).mean()
macd = ema_fast - ema_slow
macd_signal = macd.ewm(span=config.MACD_SIGNAL, adjust=False).mean()
macd_histogram = macd - macd_signal
current_macd = macd.iloc[-1]
current_macd_signal = macd_signal.iloc[-1]
current_macd_hist = macd_histogram.iloc[-1]

# Volume
avg_volume = df['volume'].rolling(window=20).mean()
current_volume = df['volume'].iloc[-1]
volume_ratio = current_volume / avg_volume.iloc[-1] if avg_volume.iloc[-1] > 0 else 0

# EMAs
ema_fast_val = df['close'].ewm(span=config.EMA_FAST, adjust=False).mean().iloc[-1]
ema_slow_val = df['close'].ewm(span=config.EMA_SLOW, adjust=False).mean().iloc[-1]

print(f"  RSI ({config.RSI_PERIOD}): {current_rsi:.2f}")
print(f"    - Overbought: >{config.RSI_OVERBOUGHT}")
print(f"    - Oversold: <{config.RSI_OVERSOLD}")
print(f"  MACD ({config.MACD_FAST}/{config.MACD_SLOW}/{config.MACD_SIGNAL}):")
print(f"    - MACD: {current_macd:.2f}")
print(f"    - Signal: {current_macd_signal:.2f}")
print(f"    - Histogram: {current_macd_hist:.2f}")
print(f"  Volume:")
print(f"    - Current: {current_volume:,.0f}")
print(f"    - Average: {avg_volume.iloc[-1]:,.0f}")
print(f"    - Ratio: {volume_ratio:.2f}x")
print(f"    - Required: {config.MIN_VOLUME_RATIO}x")
if volume_ratio >= config.MIN_VOLUME_RATIO:
    print(f"    ✅ Volume confirmation MET")
else:
    print(f"    ❌ Volume confirmation NOT MET (need {config.MIN_VOLUME_RATIO}x, have {volume_ratio:.2f}x)")
print(f"  EMAs:")
print(f"    - Fast EMA ({config.EMA_FAST}): {ema_fast_val:.2f}")
print(f"    - Slow EMA ({config.EMA_SLOW}): {ema_slow_val:.2f}")

print("\n5️⃣ SIGNAL GENERATION TEST:")

async def test_signal():
    signal = await signal_generator.generate_signal()
    
    if signal:
        print(f"  Signal: {signal['signal']}")
        print(f"  Confidence: {signal['confidence']:.2%}")
        print(f"  Reasoning: {signal.get('reasoning', 'N/A')}")
        
        if signal['signal'] == 'HOLD':
            print(f"\n  ⚠️  HOLD signal generated - no trade opportunity")
        else:
            print(f"\n  Entry Price: ${signal['entry_price']:,.2f}")
            print(f"  Stop Loss: ${signal['stop_loss']:,.2f}")
            print(f"  Take Profit: ${signal['take_profit']:,.2f}")
            
            if signal['confidence'] < config.CONFIDENCE_THRESHOLD:
                print(f"\n  ❌ Signal REJECTED: Confidence {signal['confidence']:.2%} < {config.CONFIDENCE_THRESHOLD:.2%}")
            else:
                print(f"\n  ✅ Signal ACCEPTED: Confidence {signal['confidence']:.2%} >= {config.CONFIDENCE_THRESHOLD:.2%}")
    else:
        print(f"  ❌ No signal generated")
    
    return signal

signal = asyncio.run(test_signal())

print("\n6️⃣ MOMENTUM SCORE ANALYSIS:")
# Calculate momentum score manually
indicators = signal_generator._calculate_scalping_indicators(historical_data)
momentum_score = signal_generator._calculate_momentum_score(indicators)

print(f"  Momentum Score: {momentum_score:.3f}")
print(f"  Required: ±{config.MIN_MOMENTUM_SCORE}")

if momentum_score > config.MIN_MOMENTUM_SCORE:
    print(f"  ✅ BUY signal (momentum > {config.MIN_MOMENTUM_SCORE})")
elif momentum_score < -config.MIN_MOMENTUM_SCORE:
    print(f"  ✅ SELL signal (momentum < -{config.MIN_MOMENTUM_SCORE})")
else:
    print(f"  ⚠️  HOLD signal (momentum between ±{config.MIN_MOMENTUM_SCORE})")
    print(f"     Momentum is too weak for entry")

# Show individual indicator contributions
print(f"\n  Indicator Contributions:")
print(f"    RSI: {indicators.get('rsi_signal', 0):.3f} (weight: {config.WEIGHT_RSI})")
print(f"    MACD: {indicators.get('macd_signal', 0):.3f} (weight: {config.WEIGHT_MACD})")
print(f"    Stochastic: {indicators.get('stoch_signal', 0):.3f} (weight: {config.WEIGHT_STOCHASTIC})")
print(f"    Bollinger: {indicators.get('bb_signal', 0):.3f} (weight: {config.WEIGHT_BOLLINGER})")
print(f"    EMA: {indicators.get('ema_signal', 0):.3f} (weight: {config.WEIGHT_MOVING_AVG})")
print(f"    Volume: {indicators.get('volume_signal', 0):.3f} (weight: {config.WEIGHT_VOLUME})")

print("\n7️⃣ DIAGNOSIS:")

issues = []
recommendations = []

# Check momentum
if abs(momentum_score) < config.MIN_MOMENTUM_SCORE:
    issues.append(f"Momentum score ({momentum_score:.3f}) below threshold (±{config.MIN_MOMENTUM_SCORE})")
    recommendations.append(f"Lower MIN_MOMENTUM_SCORE from {config.MIN_MOMENTUM_SCORE} to 0.5 or 0.6")

# Check volume
if volume_ratio < config.MIN_VOLUME_RATIO:
    issues.append(f"Volume ratio ({volume_ratio:.2f}x) below threshold ({config.MIN_VOLUME_RATIO}x)")
    recommendations.append(f"Lower MIN_VOLUME_RATIO from {config.MIN_VOLUME_RATIO} to 1.0 or 1.1")

# Check confidence
if signal and signal['signal'] != 'HOLD' and signal['confidence'] < config.CONFIDENCE_THRESHOLD:
    issues.append(f"Confidence ({signal['confidence']:.2%}) below threshold ({config.CONFIDENCE_THRESHOLD:.2%})")
    recommendations.append(f"Lower CONFIDENCE_THRESHOLD from {config.CONFIDENCE_THRESHOLD:.2%} to 55% or 58%")

# Check market conditions
if abs(current_rsi - 50) < 10:
    issues.append(f"RSI near neutral ({current_rsi:.1f}) - market not trending")
    recommendations.append("Wait for stronger market trend or lower thresholds")

if abs(current_macd_hist) < 10:
    issues.append(f"MACD histogram weak ({current_macd_hist:.2f}) - low momentum")
    recommendations.append("Wait for stronger momentum or adjust MACD periods")

if issues:
    print(f"  ❌ ISSUES FOUND:")
    for i, issue in enumerate(issues, 1):
        print(f"     {i}. {issue}")
    
    print(f"\n  💡 RECOMMENDATIONS:")
    for i, rec in enumerate(recommendations, 1):
        print(f"     {i}. {rec}")
else:
    print(f"  ✅ No issues found - bot should be executing trades")

print("\n8️⃣ SUGGESTED CONFIGURATION ADJUSTMENTS:")
print(f"\n  For more trades (less restrictive):")
print(f"    MIN_MOMENTUM_SCORE = 0.5  # Currently: {config.MIN_MOMENTUM_SCORE}")
print(f"    MIN_VOLUME_RATIO = 1.0    # Currently: {config.MIN_VOLUME_RATIO}")
print(f"    CONFIDENCE_THRESHOLD = 0.55  # Currently: {config.CONFIDENCE_THRESHOLD}")
print(f"    REQUIRE_VOLUME_CONFIRMATION = False  # Currently: {config.REQUIRE_VOLUME_CONFIRMATION}")

print(f"\n  For balanced approach:")
print(f"    MIN_MOMENTUM_SCORE = 0.6  # Currently: {config.MIN_MOMENTUM_SCORE}")
print(f"    MIN_VOLUME_RATIO = 1.1    # Currently: {config.MIN_VOLUME_RATIO}")
print(f"    CONFIDENCE_THRESHOLD = 0.58  # Currently: {config.CONFIDENCE_THRESHOLD}")

print("\n" + "="*70)
print("✅ DIAGNOSTIC COMPLETE")
print("="*70)

