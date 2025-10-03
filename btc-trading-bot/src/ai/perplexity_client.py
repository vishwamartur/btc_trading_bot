"""
Perplexity AI client for market analysis
"""
import requests
import json
import time
import re
from typing import Dict, Optional
from datetime import datetime


class PerplexityClient:
    """Client for Perplexity AI API"""

    def __init__(self, api_key: str, model: str = "llama-3.1-sonar-large-128k-online",
                 timeout: int = 30, max_retries: int = 3):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.perplexity.ai/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        self.rate_limit_delay = 1  # 1 second between requests
        self.last_request_time = 0
        self.timeout = timeout  # Timeout in seconds (default: 30)
        self.max_retries = max_retries  # Maximum retry attempts (default: 3)
    
    def _rate_limit(self):
        """Enforce rate limiting"""
        elapsed = time.time() - self.last_request_time
        if elapsed < self.rate_limit_delay:
            time.sleep(self.rate_limit_delay - elapsed)
        self.last_request_time = time.time()
    
    def analyze_btc_market(self, market_data: Dict, indicators: Dict) -> Dict:
        """
        Analyze BTC market using Perplexity AI
        
        Args:
            market_data: Current market data
            indicators: Technical indicators
            
        Returns:
            Dictionary with analysis results
        """
        self._rate_limit()
        
        prompt = self._create_btc_analysis_prompt(market_data, indicators)
        
        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a professional cryptocurrency analyst specializing in BTC/USD trading. Provide detailed technical and fundamental analysis with specific trading recommendations. Always respond in valid JSON format."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 1000,
            "temperature": 0.2,
            "top_p": 0.9
        }

        # Add optional parameters only for models that support them
        # sonar-pro and sonar-reasoning-pro support search_domain_filter and return_citations
        if 'pro' in self.model.lower() or 'reasoning' in self.model.lower():
            payload["search_domain_filter"] = ["finance", "crypto"]
            payload["return_citations"] = True
        
        # Retry logic with exponential backoff
        for attempt in range(self.max_retries):
            try:
                response = requests.post(
                    self.base_url,
                    headers=self.headers,
                    json=payload,
                    timeout=self.timeout
                )
                response.raise_for_status()

                result = response.json()

                # Extract and parse AI analysis
                content = result['choices'][0]['message']['content']
                analysis = self._parse_ai_response(content)

                # Add citations if available
                if 'citations' in result:
                    analysis['sources'] = result['citations']

                # Add metadata
                analysis['model'] = self.model
                analysis['timestamp'] = datetime.now().isoformat()

                return analysis

            except requests.exceptions.Timeout as e:
                wait_time = 2 ** attempt  # Exponential backoff: 1s, 2s, 4s
                print(f"[WARN] Perplexity API timeout (attempt {attempt + 1}/{self.max_retries}). Retrying in {wait_time}s...")
                if attempt < self.max_retries - 1:
                    time.sleep(wait_time)
                else:
                    print(f"[FAIL] Perplexity API timeout after {self.max_retries} attempts: {e}")
                    return self._fallback_analysis()

            except requests.exceptions.RequestException as e:
                print(f"[FAIL] Perplexity API error: {e}")
                return self._fallback_analysis()

            except Exception as e:
                print(f"[FAIL] Unexpected error in AI analysis: {e}")
                return self._fallback_analysis()

        # If all retries failed
        return self._fallback_analysis()
    
    def _create_btc_analysis_prompt(self, market_data: Dict, indicators: Dict) -> str:
        """Create comprehensive BTC analysis prompt"""
        
        current_price = market_data['price']
        volume_24h = market_data.get('volume', 0)
        change_24h = market_data.get('change_24h', 0)
        
        rsi = indicators.get('rsi', 50)
        macd = indicators.get('macd', 0)
        macd_signal = indicators.get('macd_signal', 0)
        sma_20 = indicators.get('sma_20', current_price)
        sma_50 = indicators.get('sma_50', current_price)
        bb_upper = indicators.get('bb_upper', current_price)
        bb_lower = indicators.get('bb_lower', current_price)
        
        prompt = f"""
Analyze Bitcoin (BTC/USD) for trading decision:

CURRENT MARKET DATA:
- Price: ${current_price:,.2f}
- 24h Change: {change_24h:.2f}%
- 24h Volume: {volume_24h:,.2f} BTC
- Timestamp: {market_data['timestamp']}

TECHNICAL INDICATORS:
- RSI (14): {rsi:.2f}
- MACD: {macd:.4f}
- MACD Signal: {macd_signal:.4f}
- SMA 20: ${sma_20:,.2f}
- SMA 50: ${sma_50:,.2f}
- Bollinger Upper: ${bb_upper:,.2f}
- Bollinger Lower: ${bb_lower:,.2f}

ANALYSIS REQUIREMENTS:
1. Technical Analysis: Chart patterns, support/resistance, momentum
2. Market Sentiment: Recent news, institutional activity, market sentiment
3. Risk Assessment: Volatility, liquidity, external factors
4. Trading Recommendation: BUY/SELL/HOLD with confidence level
5. Entry/Exit Strategy: Specific price levels and timeframes

Provide response in JSON format:
{{
    "signal": "BUY/SELL/HOLD",
    "confidence": 0.85,
    "entry_price": {current_price:.2f},
    "stop_loss": {current_price * 0.98:.2f},
    "take_profit": {current_price * 1.04:.2f},
    "timeframe": "4-8 hours",
    "risk_level": "Medium",
    "key_factors": ["factor1", "factor2"],
    "technical_summary": "brief technical analysis",
    "fundamental_summary": "brief fundamental analysis",
    "risk_factors": ["risk1", "risk2"],
    "confidence_reasoning": "why this confidence level"
}}
"""
        
        return prompt
    
    def _parse_ai_response(self, response_text: str) -> Dict:
        """Parse AI response and extract trading signal"""
        try:
            # Try to extract JSON from response
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            
            if start_idx != -1 and end_idx > start_idx:
                json_str = response_text[start_idx:end_idx]
                analysis = json.loads(json_str)
                
                # Validate required fields
                required_fields = ['signal', 'confidence']
                if all(field in analysis for field in required_fields):
                    # Normalize signal
                    analysis['signal'] = analysis['signal'].upper()
                    
                    # Ensure confidence is between 0 and 1
                    if analysis['confidence'] > 1:
                        analysis['confidence'] = analysis['confidence'] / 100
                    
                    return analysis
            
            # Fallback parsing if JSON extraction fails
            return self._extract_signal_from_text(response_text)
            
        except json.JSONDecodeError:
            return self._extract_signal_from_text(response_text)
    
    def _extract_signal_from_text(self, text: str) -> Dict:
        """Extract trading signal from plain text response"""
        text_upper = text.upper()
        
        # Determine signal
        buy_count = text_upper.count('BUY')
        sell_count = text_upper.count('SELL')
        hold_count = text_upper.count('HOLD')
        
        if buy_count > sell_count and buy_count > hold_count:
            signal = 'BUY'
        elif sell_count > buy_count and sell_count > hold_count:
            signal = 'SELL'
        else:
            signal = 'HOLD'
        
        # Extract confidence (look for percentage or decimal)
        confidence_match = re.search(r'confidence[:\s]*(\d+(?:\.\d+)?)', text.lower())
        confidence = float(confidence_match.group(1)) if confidence_match else 0.5
        
        if confidence > 1:  # Convert percentage to decimal
            confidence = confidence / 100
        
        return {
            'signal': signal,
            'confidence': confidence,
            'entry_price': None,
            'stop_loss': None,
            'take_profit': None,
            'analysis_text': text,
            'parsing_method': 'text_extraction',
            'technical_summary': 'Unable to parse structured response',
            'fundamental_summary': 'Unable to parse structured response',
            'key_factors': [],
            'risk_factors': []
        }
    
    def _fallback_analysis(self) -> Dict:
        """Fallback analysis when API fails"""
        return {
            'signal': 'HOLD',
            'confidence': 0.0,
            'entry_price': None,
            'stop_loss': None,
            'take_profit': None,
            'analysis_text': 'API unavailable - using fallback',
            'error': True,
            'technical_summary': 'API Error',
            'fundamental_summary': 'API Error',
            'key_factors': ['API unavailable'],
            'risk_factors': ['Cannot perform analysis']
        }
    
    def analyze_market_conditions(self, market_data: Dict, indicators: Dict) -> Dict:
        """
        Analyze market conditions for scalping (trending, ranging, volatile, quiet)

        Args:
            market_data: Current market data
            indicators: Technical indicators

        Returns:
            Dictionary with market condition analysis
        """
        self._rate_limit()

        prompt = self._create_market_condition_prompt(market_data, indicators)

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": "You are a professional cryptocurrency market analyst specializing in identifying market conditions for scalping strategies. Provide concise, actionable analysis in JSON format."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 500,
            "temperature": 0.1,
            "top_p": 0.9
        }

        # Add optional parameters for pro models
        if 'pro' in self.model.lower() or 'reasoning' in self.model.lower():
            payload["search_domain_filter"] = ["finance", "crypto"]

        # Retry logic
        for attempt in range(self.max_retries):
            try:
                response = requests.post(
                    self.base_url,
                    headers=self.headers,
                    json=payload,
                    timeout=self.timeout
                )
                response.raise_for_status()

                result = response.json()
                content = result['choices'][0]['message']['content']
                analysis = self._parse_market_condition_response(content)

                # Add metadata
                analysis['model'] = self.model
                analysis['timestamp'] = datetime.now().isoformat()

                return analysis

            except requests.exceptions.Timeout as e:
                wait_time = 2 ** attempt
                print(f"[WARN] Market condition API timeout (attempt {attempt + 1}/{self.max_retries})")
                if attempt < self.max_retries - 1:
                    time.sleep(wait_time)
                else:
                    return self._fallback_market_condition()

            except Exception as e:
                print(f"[WARN] Market condition analysis error: {e}")
                return self._fallback_market_condition()

        return self._fallback_market_condition()

    def _create_market_condition_prompt(self, market_data: Dict, indicators: Dict) -> str:
        """Create prompt for market condition analysis"""

        current_price = market_data['price']
        rsi = indicators.get('rsi', 50)
        macd_histogram = indicators.get('macd_histogram', 0)
        atr_pct = indicators.get('atr_pct', 0)
        volume_ratio = indicators.get('volume_ratio', 1.0)

        prompt = f"""
Analyze current Bitcoin (BTC/USD) market conditions for scalping strategy:

CURRENT DATA:
- Price: ${current_price:,.2f}
- RSI (7): {rsi:.2f}
- MACD Histogram: {macd_histogram:.4f}
- ATR %: {atr_pct:.3f}%
- Volume Ratio: {volume_ratio:.2f}x

REQUIRED ANALYSIS:
1. Market State: TRENDING_BULLISH, TRENDING_BEARISH, RANGING, VOLATILE, or QUIET
2. Trend Strength: 0.0 to 1.0 (0 = no trend, 1 = very strong)
3. Volatility Level: LOW, MEDIUM, HIGH
4. Scalping Suitability: 0.0 to 1.0 (0 = avoid, 1 = excellent)
5. Recommended Action: AGGRESSIVE, NORMAL, CONSERVATIVE, or PAUSE
6. Suggested Momentum Threshold: 0.3 to 0.8
7. Risk Level: LOW, MEDIUM, HIGH

Provide response in JSON format:
{{
    "market_state": "TRENDING_BULLISH",
    "trend_strength": 0.75,
    "volatility": "MEDIUM",
    "scalping_suitability": 0.80,
    "recommended_action": "NORMAL",
    "momentum_threshold": 0.5,
    "risk_level": "MEDIUM",
    "take_profit_multiplier": 1.0,
    "stop_loss_multiplier": 1.0,
    "max_position_duration": 90,
    "key_insights": ["insight1", "insight2"],
    "reasoning": "brief explanation"
}}
"""
        return prompt

    def _parse_market_condition_response(self, response_text: str) -> Dict:
        """Parse market condition response"""
        try:
            # Extract JSON
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1

            if start_idx != -1 and end_idx > start_idx:
                json_str = response_text[start_idx:end_idx]
                analysis = json.loads(json_str)

                # Validate and normalize
                if 'market_state' in analysis:
                    analysis['market_state'] = analysis['market_state'].upper()

                    # Ensure numeric fields are in valid ranges
                    analysis['trend_strength'] = max(0.0, min(1.0, analysis.get('trend_strength', 0.5)))
                    analysis['scalping_suitability'] = max(0.0, min(1.0, analysis.get('scalping_suitability', 0.5)))
                    analysis['momentum_threshold'] = max(0.3, min(0.8, analysis.get('momentum_threshold', 0.5)))
                    analysis['take_profit_multiplier'] = max(0.5, min(2.0, analysis.get('take_profit_multiplier', 1.0)))
                    analysis['stop_loss_multiplier'] = max(0.5, min(2.0, analysis.get('stop_loss_multiplier', 1.0)))

                    return analysis

            # Fallback if parsing fails
            return self._fallback_market_condition()

        except json.JSONDecodeError:
            return self._fallback_market_condition()

    def _fallback_market_condition(self) -> Dict:
        """Fallback market condition when AI unavailable"""
        return {
            'market_state': 'UNKNOWN',
            'trend_strength': 0.5,
            'volatility': 'MEDIUM',
            'scalping_suitability': 0.5,
            'recommended_action': 'NORMAL',
            'momentum_threshold': 0.5,
            'risk_level': 'MEDIUM',
            'take_profit_multiplier': 1.0,
            'stop_loss_multiplier': 1.0,
            'max_position_duration': 90,
            'key_insights': ['AI unavailable'],
            'reasoning': 'Using default parameters',
            'error': True
        }

    def test_connection(self) -> bool:
        """Test Perplexity API connection with retry logic"""
        for attempt in range(self.max_retries):
            try:
                # Simplified test payload
                payload = {
                    "model": self.model,
                    "messages": [
                        {
                            "role": "system",
                            "content": "You are a helpful assistant."
                        },
                        {
                            "role": "user",
                            "content": "Say 'Connection successful' in one word."
                        }
                    ],
                    "max_tokens": 10,
                    "temperature": 0.1
                }

                response = requests.post(
                    self.base_url,
                    headers=self.headers,
                    json=payload,
                    timeout=self.timeout
                )

                # Check for HTTP errors
                if response.status_code != 200:
                    error_detail = response.text
                    print(f"[FAIL] API returned status {response.status_code}: {error_detail}")
                    # Don't retry on 400 errors (bad request - likely API key or model issue)
                    if response.status_code == 400:
                        print("[INFO] 400 Bad Request - Check API key and model name")
                        print(f"[INFO] Current model: {self.model}")
                        print("[INFO] Bot will continue with technical indicators only")
                        return False
                    response.raise_for_status()

                result = response.json()
                if 'choices' in result and len(result['choices']) > 0:
                    print("[OK] Perplexity AI connection successful")
                    return True
                else:
                    print("[WARN] Unexpected API response format")
                    return False

            except requests.exceptions.Timeout as e:
                wait_time = 2 ** attempt  # Exponential backoff
                print(f"[WARN] Connection timeout (attempt {attempt + 1}/{self.max_retries}). Retrying in {wait_time}s...")
                if attempt < self.max_retries - 1:
                    time.sleep(wait_time)
                else:
                    print(f"[FAIL] Connection failed after {self.max_retries} attempts: Timeout")
                    print("[INFO] Bot will continue with technical indicators only")
                    return False

            except requests.exceptions.RequestException as e:
                print(f"[FAIL] Perplexity API connection failed: {e}")
                print("[INFO] Bot will continue with technical indicators only")
                return False

            except Exception as e:
                print(f"[FAIL] Unexpected error: {e}")
                print("[INFO] Bot will continue with technical indicators only")
                return False

        return False

