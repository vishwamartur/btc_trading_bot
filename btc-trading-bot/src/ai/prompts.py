"""
Prompt templates for Perplexity AI analysis
"""
from datetime import datetime, timedelta
from typing import Dict, Optional


class BTCPromptTemplates:
    """Prompt templates for different trading strategies"""
    
    @staticmethod
    def scalping_prompt(market_data: Dict, indicators: Dict) -> str:
        """
        5-15 minute scalping analysis
        
        Args:
            market_data: Current market data
            indicators: Technical indicators
            
        Returns:
            Prompt string for scalping analysis
        """
        return f"""
BTC/USD Scalping Analysis (5-15 min timeframe):

Current: ${market_data['price']:,.2f}
RSI: {indicators.get('rsi', 50):.1f}
MACD: {indicators.get('macd', 0):.4f}
Volume Ratio: {indicators.get('volume_ratio', 1):.2f}

Focus on:
- Immediate momentum shifts
- Support/resistance levels
- Volume confirmation
- Quick profit opportunities (0.5-2%)

Provide RAPID trading decision with 60-second execution window.

Response in JSON:
{{
    "signal": "BUY/SELL/HOLD",
    "confidence": 0.75,
    "entry_price": {market_data['price']:.2f},
    "stop_loss": {market_data['price'] * 0.995:.2f},
    "take_profit": {market_data['price'] * 1.015:.2f},
    "timeframe": "5-15 minutes",
    "key_factors": ["momentum", "volume"],
    "confidence_reasoning": "explanation"
}}
"""
    
    @staticmethod
    def swing_trading_prompt(market_data: Dict, indicators: Dict, news_sentiment: Optional[str] = None) -> str:
        """
        4-24 hour swing trading analysis
        
        Args:
            market_data: Current market data
            indicators: Technical indicators
            news_sentiment: Optional news sentiment
            
        Returns:
            Prompt string for swing trading analysis
        """
        sma_cross = 'Bullish' if indicators.get('sma_cross', 0) == 1 else 'Bearish'
        
        prompt = f"""
BTC/USD Swing Trading Analysis (4-24 hour timeframe):

Price: ${market_data['price']:,.2f}
24h Change: {market_data.get('change_24h', 0):.2f}%
RSI: {indicators.get('rsi', 50):.1f}
SMA Cross: {sma_cross}
MACD Histogram: {indicators.get('macd_histogram', 0):.4f}

Consider:
- Daily/4H chart patterns
- Macro news impact
- Institutional flows
- Weekend/weekday patterns
"""
        
        if news_sentiment:
            prompt += f"\nRecent Sentiment: {news_sentiment}\n"
        
        prompt += f"""
Target: 2-8% profit over 4-24 hours

Response in JSON:
{{
    "signal": "BUY/SELL/HOLD",
    "confidence": 0.70,
    "entry_price": {market_data['price']:.2f},
    "stop_loss": {market_data['price'] * 0.98:.2f},
    "take_profit": {market_data['price'] * 1.05:.2f},
    "timeframe": "4-24 hours",
    "risk_level": "Medium",
    "key_factors": ["trend", "sentiment"],
    "technical_summary": "analysis",
    "fundamental_summary": "analysis",
    "confidence_reasoning": "explanation"
}}
"""
        return prompt
    
    @staticmethod
    def risk_assessment_prompt(market_data: Dict, position_size: float, portfolio_value: float) -> str:
        """
        Risk-focused analysis prompt
        
        Args:
            market_data: Current market data
            position_size: Proposed position size
            portfolio_value: Total portfolio value
            
        Returns:
            Prompt string for risk assessment
        """
        position_pct = (position_size / portfolio_value) * 100
        
        return f"""
BTC/USD Risk Assessment:

Portfolio Value: ${portfolio_value:,.2f}
Proposed Position: ${position_size:,.2f} ({position_pct:.1f}% of portfolio)
Current BTC Price: ${market_data['price']:,.2f}
24h Volatility: {market_data.get('change_24h', 0):.2f}%

Evaluate:
- Position sizing appropriateness
- Current market volatility
- Potential drawdown scenarios
- Black swan event risks

Maximum acceptable loss: 2% of portfolio

Response in JSON:
{{
    "risk_level": "Low/Medium/High",
    "recommended_position_size": {position_size:.2f},
    "max_loss_scenario": "description",
    "risk_factors": ["factor1", "factor2"],
    "risk_mitigation": ["strategy1", "strategy2"],
    "approval": true/false,
    "reasoning": "explanation"
}}
"""
    
    @staticmethod
    def market_sentiment_prompt(market_data: Dict) -> str:
        """
        Market sentiment analysis prompt
        
        Args:
            market_data: Current market data
            
        Returns:
            Prompt string for sentiment analysis
        """
        return f"""
BTC/USD Market Sentiment Analysis:

Current Price: ${market_data['price']:,.2f}
24h Change: {market_data.get('change_24h', 0):.2f}%
Timestamp: {market_data['timestamp']}

Analyze:
1. Recent news and events affecting Bitcoin
2. Social media sentiment (Twitter, Reddit)
3. Institutional activity and whale movements
4. Regulatory developments
5. Macro economic factors
6. Fear & Greed Index implications

Provide comprehensive sentiment analysis.

Response in JSON:
{{
    "overall_sentiment": "Bullish/Bearish/Neutral",
    "sentiment_score": 0.65,
    "news_impact": "Positive/Negative/Neutral",
    "social_sentiment": "description",
    "institutional_activity": "description",
    "key_events": ["event1", "event2"],
    "sentiment_drivers": ["driver1", "driver2"],
    "outlook": "short-term outlook"
}}
"""
    
    @staticmethod
    def technical_deep_dive_prompt(market_data: Dict, indicators: Dict, historical_data: Optional[Dict] = None) -> str:
        """
        Deep technical analysis prompt
        
        Args:
            market_data: Current market data
            indicators: Technical indicators
            historical_data: Optional historical context
            
        Returns:
            Prompt string for deep technical analysis
        """
        return f"""
BTC/USD Deep Technical Analysis:

CURRENT STATE:
Price: ${market_data['price']:,.2f}
24h Change: {market_data.get('change_24h', 0):.2f}%

TECHNICAL INDICATORS:
- RSI: {indicators.get('rsi', 50):.2f}
- MACD: {indicators.get('macd', 0):.4f}
- MACD Signal: {indicators.get('macd_signal', 0):.4f}
- MACD Histogram: {indicators.get('macd_histogram', 0):.4f}
- SMA 20: ${indicators.get('sma_20', 0):,.2f}
- SMA 50: ${indicators.get('sma_50', 0):,.2f}
- EMA 12: ${indicators.get('ema_12', 0):,.2f}
- EMA 26: ${indicators.get('ema_26', 0):,.2f}
- BB Upper: ${indicators.get('bb_upper', 0):,.2f}
- BB Lower: ${indicators.get('bb_lower', 0):,.2f}
- ATR: {indicators.get('atr', 0):.2f}
- Stochastic %K: {indicators.get('stoch_k', 50):.2f}
- Stochastic %D: {indicators.get('stoch_d', 50):.2f}

Analyze:
1. Trend direction and strength
2. Support and resistance levels
3. Chart patterns (triangles, flags, head & shoulders, etc.)
4. Momentum indicators alignment
5. Volume analysis
6. Divergences (RSI, MACD)
7. Fibonacci retracement levels
8. Key price levels to watch

Response in JSON:
{{
    "trend": "Uptrend/Downtrend/Sideways",
    "trend_strength": "Strong/Moderate/Weak",
    "support_levels": [45000, 44500, 44000],
    "resistance_levels": [46000, 46500, 47000],
    "chart_patterns": ["pattern1", "pattern2"],
    "momentum": "Bullish/Bearish/Neutral",
    "volume_analysis": "description",
    "divergences": ["divergence1"],
    "key_levels": [45000, 46000],
    "technical_outlook": "outlook description",
    "confidence": 0.75
}}
"""
    
    @staticmethod
    def multi_timeframe_prompt(market_data: Dict, timeframe: str) -> str:
        """
        Multi-timeframe analysis prompt
        
        Args:
            market_data: Current market data
            timeframe: Specific timeframe to analyze
            
        Returns:
            Prompt string for timeframe-specific analysis
        """
        return f"""
BTC/USD {timeframe} Timeframe Analysis:

Current Price: ${market_data['price']:,.2f}
Timeframe: {timeframe}

Analyze this specific timeframe:
1. Trend direction on {timeframe} chart
2. Key levels on {timeframe}
3. Momentum on {timeframe}
4. Volume patterns on {timeframe}

Provide timeframe-specific trading signal.

Response in JSON:
{{
    "timeframe": "{timeframe}",
    "signal": "BUY/SELL/HOLD",
    "confidence": 0.70,
    "trend": "Uptrend/Downtrend/Sideways",
    "key_levels": [45000, 46000],
    "momentum": "Bullish/Bearish/Neutral",
    "reasoning": "explanation"
}}
"""
    
    @staticmethod
    def emergency_analysis_prompt(market_data: Dict, current_position: Dict) -> str:
        """
        Emergency situation analysis
        
        Args:
            market_data: Current market data
            current_position: Current open position
            
        Returns:
            Prompt string for emergency analysis
        """
        return f"""
EMERGENCY BTC/USD Analysis:

Current Price: ${market_data['price']:,.2f}
Position: {current_position.get('side', 'NONE')}
Entry Price: ${current_position.get('entry_price', 0):,.2f}
Current P&L: ${current_position.get('unrealized_pnl', 0):+,.2f}

URGENT: Rapid market movement detected.

Evaluate:
1. Should position be closed immediately?
2. Is this a flash crash or sustained move?
3. Risk of further adverse movement
4. Recommended immediate action

Response in JSON:
{{
    "action": "CLOSE_NOW/HOLD/ADJUST_STOP",
    "urgency": "Critical/High/Medium",
    "reasoning": "explanation",
    "risk_assessment": "assessment",
    "recommended_action": "specific action"
}}
"""

