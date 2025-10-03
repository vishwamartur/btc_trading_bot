"""
Signal generation engine for BTC/USD trading
"""
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import numpy as np
from ..data.indicators import TechnicalIndicators


class BTCSignalGenerator:
    """Generate trading signals combining AI and technical analysis"""

    def __init__(self, perplexity_client, data_fetcher, config, storage=None, ai_available=True):
        self.ai_client = perplexity_client
        self.data_fetcher = data_fetcher
        self.config = config
        self.storage = storage
        self.signal_history = []
        self.ai_available = ai_available  # Track if AI is available
        self.ai_failure_count = 0  # Track consecutive AI failures
        self.ai_success_count = 0  # Track consecutive AI successes
        self.mode = 'hybrid' if ai_available else 'technical-only'  # Current operating mode
        
    async def generate_signal(self) -> Dict:
        """
        Generate comprehensive BTC trading signal

        Returns:
            Dictionary with signal information
        """
        # Get current market data
        market_data = self.data_fetcher.get_current_price()
        if not market_data:
            print("[ERROR] Cannot generate signal: Market data unavailable")
            return self._no_signal_response("Market data unavailable")

        # Get historical data for indicators
        print(f"[INFO] Requesting historical data for technical analysis...")
        historical_data = self.data_fetcher.get_historical_data(timeframe='1h', limit=100)

        if historical_data is None:
            print("[ERROR] Cannot generate signal: Failed to fetch historical data")
            return self._no_signal_response("Failed to fetch historical data")

        candles_received = len(historical_data)
        min_required = 50

        if candles_received < min_required:
            print(f"[ERROR] Insufficient historical data: Need {min_required} candles, got {candles_received}")
            print(f"[INFO] Bot will retry on next iteration ({self.config.ANALYSIS_INTERVAL}s)")
            print(f"[INFO] If this persists, the bot will accumulate data over time")
            return self._no_signal_response(
                f"Insufficient historical data: {candles_received}/{min_required} candles"
            )

        print(f"[OK] Sufficient historical data: {candles_received} candles")

        # Calculate technical indicators
        print(f"[INFO] Calculating technical indicators...")
        indicators = TechnicalIndicators.calculate_all_indicators(historical_data, self.config)
        print(f"[OK] Technical indicators calculated")

        # Get AI analysis
        ai_analysis = await self._get_ai_analysis(market_data, indicators)

        # Combine technical and AI signals
        combined_signal = self._combine_signals(indicators, ai_analysis, market_data)

        # Store signal if storage is available
        if self.storage:
            signal_id = self.storage.store_signal(combined_signal)
            combined_signal['signal_id'] = signal_id

        # Add to history
        self.signal_history.append(combined_signal)

        return combined_signal
    
    async def _get_ai_analysis(self, market_data: Dict, indicators: Dict) -> Dict:
        """
        Get Perplexity AI analysis with graceful fallback

        Returns AI analysis if available, otherwise returns neutral fallback
        """
        # If AI is disabled or has failed too many times, skip it
        if not self.ai_available or self.ai_failure_count >= 5:
            if self.mode != 'technical-only':
                print(f"[INFO] Switching to technical-only mode (AI failures: {self.ai_failure_count})")
                self.mode = 'technical-only'
            return self._fallback_ai_analysis()

        try:
            # Run AI analysis in executor to avoid blocking
            loop = asyncio.get_event_loop()
            analysis = await loop.run_in_executor(
                None,
                self.ai_client.analyze_btc_market,
                market_data,
                indicators
            )

            # Check if analysis is valid
            if analysis and not analysis.get('error', False):
                self.ai_success_count += 1
                self.ai_failure_count = max(0, self.ai_failure_count - 1)  # Reduce failure count on success

                if self.mode == 'technical-only' and self.ai_success_count >= 3:
                    print("[INFO] AI recovered - Switching back to hybrid mode")
                    self.mode = 'hybrid'
                    self.ai_available = True

                return analysis
            else:
                raise Exception("AI returned error response")

        except Exception as e:
            self.ai_failure_count += 1
            self.ai_success_count = 0

            # Log the error but don't crash
            if self.ai_failure_count <= 3:
                print(f"[WARN] AI analysis error (attempt {self.ai_failure_count}/5): {e}")

            # After 5 failures, disable AI temporarily
            if self.ai_failure_count >= 5:
                print(f"[WARN] AI unavailable after {self.ai_failure_count} failures - Operating in technical-only mode")
                self.mode = 'technical-only'

            return self._fallback_ai_analysis()
    
    def _combine_signals(self, indicators: Dict, ai_analysis: Dict, market_data: Dict) -> Dict:
        """
        Combine technical and AI signals with dynamic weighting

        Args:
            indicators: Technical indicators
            ai_analysis: AI analysis results
            market_data: Current market data

        Returns:
            Combined signal dictionary
        """
        # Technical signal scoring (always calculated)
        tech_score = self._calculate_technical_score(indicators, market_data)

        # Check if AI is available and valid
        ai_available = not ai_analysis.get('error', False)

        # Dynamic weight adjustment based on AI availability
        if ai_available and self.mode == 'hybrid':
            # Hybrid mode: AI (40%) + Technical (60%)
            ai_weight = 0.4
            tech_weight = 0.6
            mode_label = "HYBRID"
        else:
            # Technical-only mode: Technical (100%)
            ai_weight = 0.0
            tech_weight = 1.0
            mode_label = "TECHNICAL-ONLY"

        # AI signal processing
        ai_signal = ai_analysis.get('signal', 'HOLD')
        ai_confidence = ai_analysis.get('confidence', 0.0)

        # Convert signals to numeric scores
        signal_map = {'BUY': 1, 'HOLD': 0, 'SELL': -1}
        ai_score = signal_map.get(ai_signal, 0)

        # Combined score with dynamic weighting
        if ai_available and self.mode == 'hybrid':
            combined_score = (ai_score * ai_confidence * ai_weight) + (tech_score * tech_weight)
            reasoning = f"[{mode_label}] Combined: {combined_score:.3f}, AI: {ai_signal}({ai_confidence:.2f}), Tech: {tech_score:.2f}"
        else:
            # Technical-only mode: use tech_score directly
            combined_score = tech_score
            reasoning = f"[{mode_label}] Tech score: {tech_score:.2f} (AI unavailable)"

        # Determine final signal based on combined score
        # More aggressive thresholds in technical-only mode for clearer signals
        if self.mode == 'technical-only':
            buy_threshold = 0.4  # Higher threshold for technical-only
            sell_threshold = -0.4
        else:
            buy_threshold = 0.3  # Standard threshold for hybrid
            sell_threshold = -0.3

        if combined_score > buy_threshold:
            final_signal = 'BUY'
            confidence = min(abs(combined_score), 1.0)
        elif combined_score < sell_threshold:
            final_signal = 'SELL'
            confidence = min(abs(combined_score), 1.0)
        else:
            final_signal = 'HOLD'
            confidence = 0.5

        # Risk adjustments (always applied)
        final_signal, confidence = self._apply_risk_filters(
            final_signal, confidence, indicators, market_data
        )

        return {
            'timestamp': datetime.now().isoformat(),
            'signal': final_signal,
            'confidence': confidence,
            'entry_price': market_data['price'],
            'stop_loss': self._calculate_stop_loss(market_data['price'], final_signal),
            'take_profit': self._calculate_take_profit(market_data['price'], final_signal),
            'position_size': self._calculate_position_size(confidence),
            'technical_score': tech_score,
            'ai_analysis': ai_analysis,
            'indicators': indicators,
            'market_data': market_data,
            'combined_score': combined_score,
            'mode': mode_label,
            'ai_available': ai_available,
            'reasoning': reasoning
        }
    
    def _calculate_technical_score(self, indicators: Dict, market_data: Dict) -> float:
        """
        Calculate technical analysis score (-1 to 1)
        
        Args:
            indicators: Technical indicators
            market_data: Current market data
            
        Returns:
            Technical score between -1 and 1
        """
        score = 0
        
        # RSI scoring
        rsi = indicators.get('rsi', 50)
        if rsi < 30:  # Oversold
            score += 0.3
        elif rsi > 70:  # Overbought
            score -= 0.3
        elif 40 <= rsi <= 60:  # Neutral
            score += 0.0
        
        # MACD scoring
        macd_histogram = indicators.get('macd_histogram', 0)
        if macd_histogram > 0:
            score += 0.2
        else:
            score -= 0.2
        
        # SMA cross scoring
        if indicators.get('sma_cross', 0) == 1:  # Bullish cross
            score += 0.2
        else:
            score -= 0.2
        
        # Volume confirmation
        volume_ratio = indicators.get('volume_ratio', 1)
        if volume_ratio > 1.2:  # High volume
            score *= 1.1  # Amplify signal
        elif volume_ratio < 0.8:  # Low volume
            score *= 0.8  # Dampen signal
        
        # Bollinger Bands
        current_price = market_data['price']
        bb_lower = indicators.get('bb_lower', current_price)
        bb_upper = indicators.get('bb_upper', current_price)
        
        if current_price <= bb_lower:  # Near lower band
            score += 0.1
        elif current_price >= bb_upper:  # Near upper band
            score -= 0.1
        
        # Stochastic
        stoch_k = indicators.get('stoch_k', 50)
        if stoch_k < 20:  # Oversold
            score += 0.1
        elif stoch_k > 80:  # Overbought
            score -= 0.1
        
        return max(-1, min(1, score))  # Clamp to [-1, 1]
    
    def _apply_risk_filters(self, signal: str, confidence: float, 
                           indicators: Dict, market_data: Dict) -> tuple:
        """
        Apply risk-based filters to signals
        
        Returns:
            Tuple of (signal, confidence)
        """
        # High volatility filter
        change_24h = abs(market_data.get('change_24h', 0))
        if change_24h > 15:  # Very high volatility
            confidence *= 0.7  # Reduce confidence
        
        # Extreme RSI filter
        rsi = indicators.get('rsi', 50)
        if rsi > 85 or rsi < 15:
            if signal == 'BUY' and rsi > 85:
                signal = 'HOLD'  # Don't buy in extreme overbought
            elif signal == 'SELL' and rsi < 15:
                signal = 'HOLD'  # Don't sell in extreme oversold
        
        # Weekend filter (crypto trades 24/7 but can have lower liquidity)
        if datetime.now().weekday() >= 5:  # Weekend
            confidence *= 0.95  # Slightly reduce weekend confidence
        
        # Low volume filter
        volume_ratio = indicators.get('volume_ratio', 1)
        if volume_ratio < 0.5:  # Very low volume
            confidence *= 0.8
        
        return signal, confidence
    
    def _calculate_stop_loss(self, entry_price: float, signal: str) -> Optional[float]:
        """Calculate stop loss price"""
        if signal == 'BUY':
            return entry_price * (1 - self.config.STOP_LOSS_PCT)
        elif signal == 'SELL':
            return entry_price * (1 + self.config.STOP_LOSS_PCT)
        return None
    
    def _calculate_take_profit(self, entry_price: float, signal: str) -> Optional[float]:
        """Calculate take profit price"""
        if signal == 'BUY':
            return entry_price * (1 + self.config.TAKE_PROFIT_PCT)
        elif signal == 'SELL':
            return entry_price * (1 - self.config.TAKE_PROFIT_PCT)
        return None
    
    def _calculate_position_size(self, confidence: float) -> float:
        """Calculate position size based on confidence"""
        base_size = self.config.MAX_POSITION_SIZE
        return base_size * confidence
    
    def _no_signal_response(self, reason: str) -> Dict:
        """Return no signal response"""
        return {
            'timestamp': datetime.now(),
            'signal': 'HOLD',
            'confidence': 0.0,
            'entry_price': None,
            'stop_loss': None,
            'take_profit': None,
            'position_size': 0,
            'technical_score': 0,
            'reasoning': reason,
            'error': True
        }
    
    def _fallback_ai_analysis(self) -> Dict:
        """
        Fallback AI analysis when API fails

        Returns neutral analysis that won't affect technical signals
        """
        return {
            'signal': 'HOLD',
            'confidence': 0.0,
            'entry_price': None,
            'analysis_text': 'AI unavailable - using technical analysis only',
            'sentiment': 'neutral',
            'error': True
        }

    def get_mode(self) -> str:
        """Get current operating mode"""
        return self.mode

    def set_ai_available(self, available: bool):
        """
        Manually set AI availability status

        Args:
            available: Whether AI is available
        """
        self.ai_available = available
        if available:
            self.mode = 'hybrid'
            self.ai_failure_count = 0
            print("[INFO] AI enabled - Operating in hybrid mode")
        else:
            self.mode = 'technical-only'
            print("[INFO] AI disabled - Operating in technical-only mode")

    def get_statistics(self) -> Dict:
        """Get signal generator statistics"""
        return {
            'mode': self.mode,
            'ai_available': self.ai_available,
            'ai_failure_count': self.ai_failure_count,
            'ai_success_count': self.ai_success_count,
            'total_signals': len(self.signal_history),
            'recent_signals': self.signal_history[-10:] if self.signal_history else []
        }

