"""
Scalping Signal Generator - Optimized for high-frequency trading
Focuses on momentum indicators and quick signals
"""
import asyncio
from datetime import datetime, timedelta
from typing import Dict, Optional
import pandas as pd
import numpy as np


class ScalpingSignalGenerator:
    """Generate scalping signals optimized for rapid trades"""
    
    def __init__(self, ai_client, data_fetcher, config, storage=None, ai_available=True):
        self.ai_client = ai_client
        self.data_fetcher = data_fetcher
        self.config = config
        self.storage = storage
        self.ai_available = ai_available and config.USE_AI_FOR_SCALPING
        self.mode = 'technical-only'  # Scalping primarily uses technical
        
        # AI context (updated less frequently)
        self.ai_context = None
        self.ai_market_condition = None
        self.last_ai_context_update = None

        # Adaptive parameters (adjusted by AI)
        self.current_momentum_threshold = config.MIN_MOMENTUM_SCORE
        self.current_take_profit = config.TAKE_PROFIT_PCT
        self.current_stop_loss = config.STOP_LOSS_PCT
        self.current_max_duration = config.MAX_POSITION_DURATION

        # Signal history
        self.signal_history = []

        # Statistics
        self.ai_failure_count = 0
        self.ai_success_count = 0
        self.total_signals = 0
        self.market_condition_updates = 0
        
    async def generate_signal(self) -> Optional[Dict]:
        """
        Generate scalping signal with fast technical analysis
        
        Returns:
            Signal dictionary with entry/exit parameters
        """
        self.total_signals += 1
        
        # Get current market data
        market_data = self.data_fetcher.get_current_price()
        if not market_data:
            print("[FAIL] Could not fetch current price")
            return None
        
        # Get historical data (1-minute candles for scalping)
        print(f"[INFO] Fetching {self.config.CANDLE_TIMEFRAME} candles for scalping...")
        historical_data = self.data_fetcher.get_historical_data(
            timeframe=self.config.CANDLE_TIMEFRAME,
            limit=self.config.CANDLES_REQUIRED
        )
        
        if historical_data is None or len(historical_data) < self.config.CANDLES_REQUIRED:
            candles_received = len(historical_data) if historical_data is not None else 0
            print(f"[FAIL] Insufficient data: {candles_received}/{self.config.CANDLES_REQUIRED} candles")
            return None
        
        print(f"[OK] Received {len(historical_data)} candles")
        
        # Calculate fast technical indicators
        indicators = self._calculate_scalping_indicators(historical_data)
        
        # Update AI context if needed (less frequent)
        if self.ai_available:
            await self._update_ai_context_if_needed(market_data, indicators)
        
        # Generate scalping signal (primarily technical)
        signal = self._generate_scalping_signal(indicators, market_data)
        
        # Store signal if storage available
        if self.storage:
            signal_id = self.storage.store_signal(signal)
            signal['signal_id'] = signal_id
        
        # Add to history
        self.signal_history.append(signal)
        
        return signal
    
    def _calculate_scalping_indicators(self, df: pd.DataFrame) -> Dict:
        """Calculate fast technical indicators optimized for scalping"""
        indicators = {}
        
        # Price data
        close = df['close']
        high = df['high']
        low = df['low']
        volume = df['volume']
        
        # Fast RSI (7-period)
        delta = close.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=self.config.RSI_PERIOD).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=self.config.RSI_PERIOD).mean()
        rs = gain / loss
        indicators['rsi'] = float(100 - (100 / (1 + rs.iloc[-1])))
        
        # Fast MACD (5, 13, 5)
        ema_fast = close.ewm(span=self.config.MACD_FAST, adjust=False).mean()
        ema_slow = close.ewm(span=self.config.MACD_SLOW, adjust=False).mean()
        macd_line = ema_fast - ema_slow
        signal_line = macd_line.ewm(span=self.config.MACD_SIGNAL, adjust=False).mean()
        macd_histogram = macd_line - signal_line
        
        indicators['macd'] = float(macd_line.iloc[-1])
        indicators['macd_signal'] = float(signal_line.iloc[-1])
        indicators['macd_histogram'] = float(macd_histogram.iloc[-1])
        indicators['macd_crossover'] = float(macd_histogram.iloc[-1]) > 0
        
        # Ultra-fast EMAs (3, 8)
        ema_3 = close.ewm(span=self.config.EMA_FAST, adjust=False).mean()
        ema_8 = close.ewm(span=self.config.EMA_SLOW, adjust=False).mean()
        indicators['ema_fast'] = float(ema_3.iloc[-1])
        indicators['ema_slow'] = float(ema_8.iloc[-1])
        indicators['ema_crossover'] = indicators['ema_fast'] > indicators['ema_slow']
        
        # Short SMAs (5, 15)
        sma_short = close.rolling(window=self.config.SMA_SHORT).mean()
        sma_long = close.rolling(window=self.config.SMA_LONG).mean()
        indicators['sma_short'] = float(sma_short.iloc[-1])
        indicators['sma_long'] = float(sma_long.iloc[-1])
        indicators['sma_crossover'] = indicators['sma_short'] > indicators['sma_long']
        
        # Tight Bollinger Bands (10, 1.5)
        bb_sma = close.rolling(window=self.config.BB_PERIOD).mean()
        bb_std = close.rolling(window=self.config.BB_PERIOD).std()
        bb_upper = bb_sma + (bb_std * self.config.BB_STD)
        bb_lower = bb_sma - (bb_std * self.config.BB_STD)
        
        current_price = float(close.iloc[-1])
        indicators['bb_upper'] = float(bb_upper.iloc[-1])
        indicators['bb_middle'] = float(bb_sma.iloc[-1])
        indicators['bb_lower'] = float(bb_lower.iloc[-1])
        indicators['bb_position'] = (current_price - indicators['bb_lower']) / (indicators['bb_upper'] - indicators['bb_lower'])
        
        # Fast Stochastic (5, 3, 3)
        low_min = low.rolling(window=self.config.STOCH_K).min()
        high_max = high.rolling(window=self.config.STOCH_K).max()
        stoch_k = 100 * (close - low_min) / (high_max - low_min)
        stoch_d = stoch_k.rolling(window=self.config.STOCH_D).mean()
        
        indicators['stoch_k'] = float(stoch_k.iloc[-1])
        indicators['stoch_d'] = float(stoch_d.iloc[-1])
        indicators['stoch_oversold'] = indicators['stoch_k'] < 20
        indicators['stoch_overbought'] = indicators['stoch_k'] > 80
        
        # Volume analysis
        volume_ma = volume.rolling(window=self.config.VOLUME_MA_PERIOD).mean()
        indicators['volume'] = float(volume.iloc[-1])
        indicators['volume_ma'] = float(volume_ma.iloc[-1])
        indicators['volume_ratio'] = indicators['volume'] / indicators['volume_ma'] if indicators['volume_ma'] > 0 else 1.0
        indicators['volume_spike'] = indicators['volume_ratio'] > self.config.MIN_VOLUME_RATIO
        
        # ATR for volatility
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        atr = tr.rolling(window=self.config.ATR_PERIOD).mean()
        indicators['atr'] = float(atr.iloc[-1])
        indicators['atr_pct'] = (indicators['atr'] / current_price) * 100
        
        # Price momentum
        price_change_1 = (close.iloc[-1] - close.iloc[-2]) / close.iloc[-2]
        price_change_3 = (close.iloc[-1] - close.iloc[-4]) / close.iloc[-4]
        indicators['momentum_1'] = float(price_change_1)
        indicators['momentum_3'] = float(price_change_3)
        
        return indicators
    
    async def _update_ai_context_if_needed(self, market_data: Dict, indicators: Dict):
        """Update AI market context and conditions (less frequently than signals)"""
        now = datetime.now()

        # Check if we need to update AI context
        if (self.last_ai_context_update is None or
            (now - self.last_ai_context_update).total_seconds() > self.config.AI_CONTEXT_INTERVAL):

            try:
                print("[INFO] 🤖 Updating AI market analysis...")

                # Get market condition analysis (fast, focused on scalping)
                self.ai_market_condition = self.ai_client.analyze_market_conditions(market_data, indicators)

                # Update adaptive parameters based on AI analysis
                if self.config.ENABLE_ADAPTIVE_PARAMETERS and not self.ai_market_condition.get('error'):
                    self._update_adaptive_parameters(self.ai_market_condition)

                self.last_ai_context_update = now
                self.ai_success_count += 1
                self.market_condition_updates += 1

                # Display market condition
                self._display_market_condition(self.ai_market_condition)

            except Exception as e:
                print(f"[WARN] AI context update failed: {e}")
                self.ai_failure_count += 1
                # Keep using previous parameters if AI fails
    
    def _generate_scalping_signal(self, indicators: Dict, market_data: Dict) -> Dict:
        """
        Generate scalping signal with AI-enhanced market understanding

        Combines technical momentum with AI market condition analysis
        """
        # Calculate momentum score (primary for scalping)
        momentum_score = self._calculate_momentum_score(indicators)

        # Use adaptive momentum threshold (adjusted by AI)
        momentum_threshold = self.current_momentum_threshold

        # Determine base signal from technical analysis
        if momentum_score > momentum_threshold:
            signal = 'BUY'
            confidence = min(momentum_score, 1.0)
        elif momentum_score < -momentum_threshold:
            signal = 'SELL'
            confidence = min(abs(momentum_score), 1.0)
        else:
            signal = 'HOLD'
            confidence = 0.5

        # Multi-Indicator Confirmation (NEW - Higher Quality)
        if self.config.REQUIRE_MULTI_INDICATOR_CONFIRMATION and signal != 'HOLD':
            if not self._check_multi_indicator_confirmation(signal, indicators):
                print(f"[FILTER] Signal {signal} rejected: Multi-indicator confirmation failed")
                signal = 'HOLD'
                confidence = 0.5

        # AI-Enhanced Signal Filtering (INCREASED WEIGHT)
        if self.ai_available and self.ai_market_condition and not self.ai_market_condition.get('error'):
            signal, confidence = self._apply_ai_filter(signal, confidence, momentum_score, indicators)

        # Volume confirmation (STRICTER - required for scalping)
        if self.config.REQUIRE_VOLUME_CONFIRMATION and not indicators['volume_spike']:
            if signal != 'HOLD':
                print(f"[FILTER] Signal {signal} rejected: No volume confirmation (ratio: {indicators['volume_ratio']:.2f}x)")
                signal = 'HOLD'
                confidence = 0.5

        # Confidence threshold check (HIGHER - more selective)
        if signal != 'HOLD' and confidence < self.config.CONFIDENCE_THRESHOLD:
            print(f"[FILTER] Signal {signal} rejected: Confidence {confidence:.1%} < threshold {self.config.CONFIDENCE_THRESHOLD:.1%}")
            signal = 'HOLD'
            confidence = 0.5

        # Expected value check (NEW - ensure profitability)
        if signal != 'HOLD' and self.config.CALCULATE_EXPECTED_VALUE:
            expected_value = self._calculate_expected_value(confidence, indicators)
            if expected_value < self.config.MIN_EXPECTED_VALUE:
                print(f"[FILTER] Signal {signal} rejected: Expected value {expected_value:.3%} < minimum {self.config.MIN_EXPECTED_VALUE:.3%}")
                signal = 'HOLD'
                confidence = 0.5

        # Calculate entry/exit levels (using adaptive parameters)
        current_price = market_data['price']
        stop_loss = self._calculate_scalping_stop_loss(current_price, signal, indicators)
        take_profit = self._calculate_scalping_take_profit(current_price, signal, indicators)

        # Build reasoning
        reasoning = self._build_scalping_reasoning(signal, momentum_score, indicators)

        return {
            'timestamp': datetime.now().isoformat(),
            'signal': signal,
            'confidence': confidence,
            'entry_price': current_price,
            'stop_loss': stop_loss,
            'take_profit': take_profit,
            'position_size': self.config.MAX_POSITION_SIZE,
            'momentum_score': momentum_score,
            'momentum_threshold': momentum_threshold,
            'indicators': indicators,
            'market_data': market_data,
            'mode': 'SCALPING_AI_ENHANCED' if self.ai_available else 'SCALPING',
            'ai_available': self.ai_available,
            'market_condition': self.ai_market_condition.get('market_state') if self.ai_market_condition else 'UNKNOWN',
            'reasoning': reasoning,
            'timeframe': self.config.CANDLE_TIMEFRAME,
            'adaptive_params': {
                'momentum_threshold': self.current_momentum_threshold,
                'take_profit': self.current_take_profit,
                'stop_loss': self.current_stop_loss,
                'max_duration': self.current_max_duration
            }
        }
    
    def _calculate_momentum_score(self, indicators: Dict) -> float:
        """
        Calculate momentum score for scalping (-1 to 1)
        
        Heavily weighted towards momentum indicators
        """
        score = 0.0
        
        # RSI momentum (20% weight)
        rsi = indicators['rsi']
        if rsi < self.config.RSI_OVERSOLD:
            score += self.config.WEIGHT_RSI
        elif rsi > self.config.RSI_OVERBOUGHT:
            score -= self.config.WEIGHT_RSI
        
        # MACD momentum (25% weight - highest)
        if indicators['macd_crossover']:
            score += self.config.WEIGHT_MACD
        else:
            score -= self.config.WEIGHT_MACD
        
        # Stochastic momentum (20% weight)
        if indicators['stoch_oversold']:
            score += self.config.WEIGHT_STOCHASTIC
        elif indicators['stoch_overbought']:
            score -= self.config.WEIGHT_STOCHASTIC
        
        # Bollinger Bands (15% weight)
        bb_pos = indicators['bb_position']
        if bb_pos < 0.2:  # Near lower band
            score += self.config.WEIGHT_BOLLINGER
        elif bb_pos > 0.8:  # Near upper band
            score -= self.config.WEIGHT_BOLLINGER
        
        # EMA crossover (10% weight)
        if indicators['ema_crossover']:
            score += self.config.WEIGHT_MOVING_AVG
        else:
            score -= self.config.WEIGHT_MOVING_AVG
        
        # Volume confirmation (10% weight)
        if indicators['volume_spike']:
            score += self.config.WEIGHT_VOLUME if score > 0 else -self.config.WEIGHT_VOLUME
        
        return score
    
    def _check_multi_indicator_confirmation(self, signal: str, indicators: Dict) -> bool:
        """
        Check if multiple indicators confirm the signal direction

        Returns: True if enough indicators align, False otherwise
        """
        confirmations = 0
        required = self.config.MIN_INDICATORS_ALIGNED

        # RSI confirmation
        if self.config.REQUIRE_RSI_CONFIRMATION:
            rsi = indicators['rsi']
            if signal == 'BUY' and rsi < 40:  # Oversold, good for buy
                confirmations += 1
            elif signal == 'SELL' and rsi > 60:  # Overbought, good for sell
                confirmations += 1

        # MACD confirmation
        if self.config.REQUIRE_MACD_CONFIRMATION:
            if signal == 'BUY' and indicators['macd_crossover']:
                confirmations += 1
            elif signal == 'SELL' and not indicators['macd_crossover']:
                confirmations += 1

        # Volume confirmation
        if indicators['volume_spike']:
            confirmations += 1

        # EMA confirmation
        if signal == 'BUY' and indicators['ema_crossover']:
            confirmations += 1
        elif signal == 'SELL' and not indicators['ema_crossover']:
            confirmations += 1

        # Stochastic confirmation
        if signal == 'BUY' and indicators['stoch_oversold']:
            confirmations += 1
        elif signal == 'SELL' and indicators['stoch_overbought']:
            confirmations += 1

        # Check if we have enough confirmations
        if confirmations >= required:
            print(f"[CONFIRM] {confirmations} indicators confirm {signal} signal (required: {required})")
            return True
        else:
            print(f"[REJECT] Only {confirmations} indicators confirm {signal} signal (required: {required})")
            return False

    def _calculate_expected_value(self, confidence: float, indicators: Dict) -> float:
        """
        Calculate expected value of the trade

        EV = (Win Rate × Avg Win) - (Loss Rate × Avg Loss) - Fees
        """
        # Use confidence as proxy for win rate
        win_rate = confidence
        loss_rate = 1 - win_rate

        # Average win/loss based on take profit and stop loss
        avg_win = self.current_take_profit - self.config.TOTAL_FEE_PER_TRADE
        avg_loss = self.current_stop_loss + self.config.TOTAL_FEE_PER_TRADE

        # Calculate expected value
        expected_value = (win_rate * avg_win) - (loss_rate * avg_loss)

        return expected_value

    def _apply_ai_filter(self, signal: str, confidence: float, momentum_score: float, indicators: Dict) -> tuple:
        """
        Apply AI market condition filter to enhance signal quality

        Returns: (filtered_signal, adjusted_confidence)
        """
        market_state = self.ai_market_condition.get('market_state', 'UNKNOWN')
        scalping_suitability = self.ai_market_condition.get('scalping_suitability', 0.5)
        recommended_action = self.ai_market_condition.get('recommended_action', 'NORMAL')

        # STRICTER: Reject if market unsuitable for scalping (INCREASED THRESHOLD)
        min_suitability = self.config.AI_MIN_SCALPING_SUITABILITY
        if self.config.AI_REJECT_LOW_SUITABILITY and scalping_suitability < min_suitability:
            if signal != 'HOLD':
                print(f"[AI REJECT] Market unsuitable for scalping (suitability: {scalping_suitability:.1%} < {min_suitability:.1%})")
                return 'HOLD', 0.5

        # If AI recommends PAUSE, only take very strong signals
        if recommended_action == 'PAUSE':
            if abs(momentum_score) < 0.75:  # Increased from 0.7
                print(f"[AI REJECT] Market condition: PAUSE - rejecting signal (momentum: {momentum_score:.2f})")
                return 'HOLD', 0.5
            else:
                print(f"[AI ACCEPT] Market condition: PAUSE - but momentum very strong ({momentum_score:.2f})")

        # If AI recommends CONSERVATIVE, reduce confidence significantly
        if recommended_action == 'CONSERVATIVE' and signal != 'HOLD':
            confidence *= 0.75
            print(f"[AI] Conservative market - reducing confidence to {confidence:.2f}")

        # Adjust confidence based on market condition alignment
        if market_state == 'TRENDING_BULLISH' and signal == 'BUY':
            confidence = min(confidence * 1.2, 1.0)  # Boost confidence
            print(f"[AI] Bullish trend confirmed - boosting BUY confidence to {confidence:.2f}")
        elif market_state == 'TRENDING_BEARISH' and signal == 'SELL':
            confidence = min(confidence * 1.2, 1.0)  # Boost confidence
            print(f"[AI] Bearish trend confirmed - boosting SELL confidence to {confidence:.2f}")
        elif market_state == 'RANGING' and signal != 'HOLD':
            confidence *= 0.8  # Reduce confidence in ranging market
            print(f"[AI] Ranging market - reducing confidence to {confidence:.2f}")
        elif market_state == 'QUIET' and signal != 'HOLD':
            confidence *= 0.7  # Significantly reduce confidence in quiet market
            print(f"[AI] Quiet market - reducing confidence to {confidence:.2f}")

        # Combine AI scalping suitability with technical confidence
        ai_weight = self.config.AI_MARKET_CONDITION_WEIGHT
        combined_confidence = (confidence * (1 - ai_weight)) + (scalping_suitability * ai_weight)

        return signal, combined_confidence

    def _update_adaptive_parameters(self, market_condition: Dict):
        """Update trading parameters based on AI market condition analysis"""

        market_state = market_condition.get('market_state', 'UNKNOWN')
        volatility = market_condition.get('volatility', 'MEDIUM')
        recommended_action = market_condition.get('recommended_action', 'NORMAL')

        # Get AI-suggested parameters
        ai_momentum_threshold = market_condition.get('momentum_threshold', self.config.MIN_MOMENTUM_SCORE)
        ai_tp_multiplier = market_condition.get('take_profit_multiplier', 1.0)
        ai_sl_multiplier = market_condition.get('stop_loss_multiplier', 1.0)
        ai_duration = market_condition.get('max_position_duration', self.config.MAX_POSITION_DURATION)

        # Apply adaptive ranges
        min_momentum, max_momentum = self.config.ADAPTIVE_MOMENTUM_RANGE
        min_tp, max_tp = self.config.ADAPTIVE_PROFIT_RANGE
        min_sl, max_sl = self.config.ADAPTIVE_STOP_RANGE
        min_dur, max_dur = self.config.ADAPTIVE_DURATION_RANGE

        # Update momentum threshold
        self.current_momentum_threshold = max(min_momentum, min(max_momentum, ai_momentum_threshold))

        # Update take profit (adjust by multiplier)
        base_tp = self.config.TAKE_PROFIT_PCT
        self.current_take_profit = max(min_tp, min(max_tp, base_tp * ai_tp_multiplier))

        # Update stop loss (adjust by multiplier)
        base_sl = self.config.STOP_LOSS_PCT
        self.current_stop_loss = max(min_sl, min(max_sl, base_sl * ai_sl_multiplier))

        # Update max duration
        self.current_max_duration = max(min_dur, min(max_dur, ai_duration))

        print(f"[AI] 📊 Adaptive parameters updated:")
        print(f"     Momentum threshold: {self.current_momentum_threshold:.2f} (was {self.config.MIN_MOMENTUM_SCORE:.2f})")
        print(f"     Take profit: {self.current_take_profit:.3%} (was {self.config.TAKE_PROFIT_PCT:.3%})")
        print(f"     Stop loss: {self.current_stop_loss:.3%} (was {self.config.STOP_LOSS_PCT:.3%})")
        print(f"     Max duration: {self.current_max_duration}s (was {self.config.MAX_POSITION_DURATION}s)")

    def _display_market_condition(self, market_condition: Dict):
        """Display AI market condition analysis"""
        if market_condition.get('error'):
            print(f"[AI] ⚠️  Market analysis unavailable - using defaults")
            return

        market_state = market_condition.get('market_state', 'UNKNOWN')
        trend_strength = market_condition.get('trend_strength', 0.5)
        volatility = market_condition.get('volatility', 'MEDIUM')
        scalping_suitability = market_condition.get('scalping_suitability', 0.5)
        recommended_action = market_condition.get('recommended_action', 'NORMAL')
        reasoning = market_condition.get('reasoning', 'No reasoning provided')

        # Market state emoji
        state_emoji = {
            'TRENDING_BULLISH': '📈',
            'TRENDING_BEARISH': '📉',
            'RANGING': '↔️',
            'VOLATILE': '⚡',
            'QUIET': '😴'
        }.get(market_state, '❓')

        # Action emoji
        action_emoji = {
            'AGGRESSIVE': '🚀',
            'NORMAL': '✅',
            'CONSERVATIVE': '⚠️',
            'PAUSE': '⏸️'
        }.get(recommended_action, '❓')

        print(f"\n{'='*70}")
        print(f"🤖 AI MARKET ANALYSIS")
        print(f"{'='*70}")
        print(f"{state_emoji} Market State: {market_state}")
        print(f"📊 Trend Strength: {trend_strength:.1%}")
        print(f"💨 Volatility: {volatility}")
        print(f"🎯 Scalping Suitability: {scalping_suitability:.1%}")
        print(f"{action_emoji} Recommended Action: {recommended_action}")
        print(f"💡 Reasoning: {reasoning}")
        print(f"{'='*70}\n")

    def _calculate_scalping_stop_loss(self, price: float, signal: str, indicators: Dict) -> float:
        """Calculate adaptive stop loss for scalping"""
        # Use adaptive stop loss parameter
        stop_loss_pct = self.current_stop_loss

        if signal == 'BUY':
            return price * (1 - stop_loss_pct)
        elif signal == 'SELL':
            return price * (1 + stop_loss_pct)
        return price

    def _calculate_scalping_take_profit(self, price: float, signal: str, indicators: Dict) -> float:
        """Calculate adaptive take profit for scalping"""
        # Use adaptive take profit parameter
        take_profit_pct = self.current_take_profit

        if signal == 'BUY':
            return price * (1 + take_profit_pct)
        elif signal == 'SELL':
            return price * (1 - take_profit_pct)
        return price
    
    def _build_scalping_reasoning(self, signal: str, momentum_score: float, indicators: Dict) -> str:
        """Build reasoning string for scalping signal"""
        reasons = []
        reasons.append(f"[SCALPING] Momentum: {momentum_score:.3f}")
        reasons.append(f"RSI: {indicators['rsi']:.1f}")
        reasons.append(f"MACD: {'↑' if indicators['macd_crossover'] else '↓'}")
        reasons.append(f"Vol: {indicators['volume_ratio']:.2f}x")
        
        return " | ".join(reasons)
    
    def set_ai_available(self, available: bool):
        """Update AI availability status"""
        self.ai_available = available and self.config.USE_AI_FOR_SCALPING
        self.mode = 'technical-only'  # Scalping always uses technical
    
    def get_mode(self) -> str:
        """Get current operating mode"""
        return self.mode
    
    def get_statistics(self) -> Dict:
        """Get signal generator statistics"""
        return {
            'mode': self.mode,
            'ai_available': self.ai_available,
            'ai_failure_count': self.ai_failure_count,
            'ai_success_count': self.ai_success_count,
            'total_signals': self.total_signals,
            'market_condition_updates': self.market_condition_updates,
            'current_market_state': self.ai_market_condition.get('market_state') if self.ai_market_condition else 'UNKNOWN',
            'adaptive_params': {
                'momentum_threshold': self.current_momentum_threshold,
                'take_profit': self.current_take_profit,
                'stop_loss': self.current_stop_loss,
                'max_duration': self.current_max_duration
            }
        }

    def get_adaptive_parameters(self) -> Dict:
        """Get current adaptive parameters for use by trader"""
        return {
            'momentum_threshold': self.current_momentum_threshold,
            'take_profit_pct': self.current_take_profit,
            'stop_loss_pct': self.current_stop_loss,
            'max_position_duration': self.current_max_duration,
            'market_state': self.ai_market_condition.get('market_state') if self.ai_market_condition else 'UNKNOWN',
            'scalping_suitability': self.ai_market_condition.get('scalping_suitability') if self.ai_market_condition else 0.5
        }

