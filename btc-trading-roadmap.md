# BTC/USD Crypto Trading Bot Development Roadmap
## Using Perplexity AI API for Financial Analysis

### Project Overview
- **Focus**: BTC/USD trading only
- **AI Engine**: Perplexity AI API for market analysis
- **Timeline**: 3-4 months
- **Goal**: Automated profitable BTC trading system

---

## Phase 1: Foundation Setup (Days 1-5)

### 1.1 Environment & Prerequisites
```bash
# Create project directory
mkdir btc-trading-bot
cd btc-trading-bot

# Setup Python virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install core packages
pip install requests pandas numpy websocket-client python-binance ccxt
pip install sqlite3 asyncio aiohttp schedule python-dotenv
```

### 1.2 API Keys Setup
```python
# .env file
PERPLEXITY_API_KEY=your_perplexity_api_key
BINANCE_API_KEY=your_binance_api_key
BINANCE_SECRET_KEY=your_binance_secret_key
COINBASE_API_KEY=your_coinbase_api_key  # Backup exchange
COINBASE_SECRET=your_coinbase_secret
```

### 1.3 Project Structure
```
btc-trading-bot/
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── data/
│   │   ├── __init__.py
│   │   ├── market_data.py
│   │   └── storage.py
│   ├── ai/
│   │   ├── __init__.py
│   │   ├── perplexity_client.py
│   │   └── prompts.py
│   ├── trading/
│   │   ├── __init__.py
│   │   ├── signals.py
│   │   ├── executor.py
│   │   └── risk_manager.py
│   └── utils/
│       ├── __init__.py
│       ├── logger.py
│       └── helpers.py
├── tests/
├── data/
├── logs/
├── requirements.txt
└── main.py
```

### 1.4 Basic Configuration
```python
# src/config.py
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    # API Keys
    PERPLEXITY_API_KEY = os.getenv('PERPLEXITY_API_KEY')
    BINANCE_API_KEY = os.getenv('BINANCE_API_KEY')
    BINANCE_SECRET_KEY = os.getenv('BINANCE_SECRET_KEY')
    
    # Trading Parameters
    SYMBOL = 'BTCUSDT'
    BASE_CURRENCY = 'BTC'
    QUOTE_CURRENCY = 'USDT'
    
    # Risk Management
    MAX_POSITION_SIZE = 0.02  # 2% of portfolio per trade
    STOP_LOSS_PCT = 0.02      # 2% stop loss
    TAKE_PROFIT_PCT = 0.04    # 4% take profit
    
    # AI Parameters
    ANALYSIS_INTERVAL = 300   # 5 minutes
    CONFIDENCE_THRESHOLD = 0.7
    
    # Database
    DB_PATH = 'data/btc_trading.db'
```

**Phase 1 Deliverables:**
- ✅ Development environment ready
- ✅ All API keys configured
- ✅ Project structure created
- ✅ Basic configuration system

---

## Phase 2: Data Integration (Days 6-12)

### 2.1 Market Data Fetcher
```python
# src/data/market_data.py
import ccxt
import asyncio
import websocket
import json
import sqlite3
from datetime import datetime
import pandas as pd

class BTCDataFetcher:
    def __init__(self, config):
        self.config = config
        self.exchange = ccxt.binance({
            'apiKey': config.BINANCE_API_KEY,
            'secret': config.BINANCE_SECRET_KEY,
            'sandbox': True,  # Start with testnet
            'enableRateLimit': True,
        })
        
    def get_historical_data(self, timeframe='1h', limit=500):
        """Fetch historical BTC/USDT data"""
        try:
            ohlcv = self.exchange.fetch_ohlcv(
                symbol=self.config.SYMBOL,
                timeframe=timeframe,
                limit=limit
            )
            
            df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)
            
            return df
        except Exception as e:
            print(f"Error fetching historical data: {e}")
            return None
    
    def get_current_price(self):
        """Get current BTC/USDT price"""
        try:
            ticker = self.exchange.fetch_ticker(self.config.SYMBOL)
            return {
                'price': ticker['last'],
                'bid': ticker['bid'],
                'ask': ticker['ask'],
                'volume': ticker['baseVolume'],
                'change_24h': ticker['percentage'],
                'timestamp': datetime.now()
            }
        except Exception as e:
            print(f"Error fetching current price: {e}")
            return None
    
    def start_websocket_stream(self, callback):
        """Start real-time price stream"""
        def on_message(ws, message):
            data = json.loads(message)
            if 'c' in data:  # Close price
                price_data = {
                    'symbol': data['s'],
                    'price': float(data['c']),
                    'volume': float(data['v']),
                    'timestamp': datetime.now()
                }
                callback(price_data)
        
        def on_error(ws, error):
            print(f"WebSocket error: {error}")
        
        socket_url = "wss://stream.binance.com:9443/ws/btcusdt@ticker"
        ws = websocket.WebSocketApp(socket_url,
                                  on_message=on_message,
                                  on_error=on_error)
        ws.run_forever()
```

### 2.2 Technical Indicators
```python
# src/data/indicators.py
import pandas as pd
import numpy as np

class TechnicalIndicators:
    @staticmethod
    def sma(data, window):
        """Simple Moving Average"""
        return data.rolling(window=window).mean()
    
    @staticmethod
    def ema(data, window):
        """Exponential Moving Average"""
        return data.ewm(span=window).mean()
    
    @staticmethod
    def rsi(data, window=14):
        """Relative Strength Index"""
        delta = data.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))
    
    @staticmethod
    def macd(data, fast=12, slow=26, signal=9):
        """MACD Indicator"""
        exp1 = data.ewm(span=fast).mean()
        exp2 = data.ewm(span=slow).mean()
        macd_line = exp1 - exp2
        signal_line = macd_line.ewm(span=signal).mean()
        histogram = macd_line - signal_line
        
        return {
            'macd': macd_line,
            'signal': signal_line,
            'histogram': histogram
        }
    
    @staticmethod
    def bollinger_bands(data, window=20, num_std=2):
        """Bollinger Bands"""
        sma = data.rolling(window=window).mean()
        std = data.rolling(window=window).std()
        
        return {
            'upper': sma + (std * num_std),
            'middle': sma,
            'lower': sma - (std * num_std)
        }
```

### 2.3 Data Storage
```python
# src/data/storage.py
import sqlite3
import pandas as pd
from datetime import datetime

class DataStorage:
    def __init__(self, db_path):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Initialize database tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Price data table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS price_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME,
                open REAL,
                high REAL,
                low REAL,
                close REAL,
                volume REAL
            )
        ''')
        
        # Trading signals table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trading_signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME,
                signal VARCHAR(10),
                confidence REAL,
                price REAL,
                ai_analysis TEXT
            )
        ''')
        
        # Trades table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME,
                side VARCHAR(10),
                amount REAL,
                price REAL,
                pnl REAL,
                status VARCHAR(20)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def store_price_data(self, data):
        """Store price data"""
        conn = sqlite3.connect(self.db_path)
        data.to_sql('price_data', conn, if_exists='append', index=True)
        conn.close()
    
    def store_signal(self, signal_data):
        """Store trading signal"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO trading_signals (timestamp, signal, confidence, price, ai_analysis)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            signal_data['timestamp'],
            signal_data['signal'],
            signal_data['confidence'],
            signal_data['price'],
            signal_data['ai_analysis']
        ))
        
        conn.commit()
        conn.close()
```

**Phase 2 Deliverables:**
- ✅ Real-time BTC/USD data stream
- ✅ Historical data fetching
- ✅ Technical indicators calculation
- ✅ Data storage system

---

## Phase 3: Perplexity AI Integration (Days 13-22)

### 3.1 Perplexity AI Client
```python
# src/ai/perplexity_client.py
import requests
import json
import time
from typing import Dict, List

class PerplexityClient:
    def __init__(self, api_key):
        self.api_key = api_key
        self.base_url = "https://api.perplexity.ai/chat/completions"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        self.rate_limit_delay = 1  # 1 second between requests
        
    def analyze_btc_market(self, market_data: Dict, indicators: Dict) -> Dict:
        """Analyze BTC market using Perplexity AI"""
        
        prompt = self.create_btc_analysis_prompt(market_data, indicators)
        
        payload = {
            "model": "llama-3.1-sonar-large-128k-online",  # Best model for real-time data
            "messages": [
                {
                    "role": "system",
                    "content": "You are a professional cryptocurrency analyst specializing in BTC/USD trading. Provide detailed technical and fundamental analysis with specific trading recommendations."
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],
            "max_tokens": 1000,
            "temperature": 0.2,
            "top_p": 0.9,
            "search_domain_filter": ["finance", "crypto"],
            "return_citations": True
        }
        
        try:
            response = requests.post(self.base_url, 
                                   headers=self.headers, 
                                   json=payload)
            response.raise_for_status()
            
            result = response.json()
            
            # Extract and parse AI analysis
            analysis = self.parse_ai_response(result['choices'][0]['message']['content'])
            
            # Add citations if available
            if 'citations' in result:
                analysis['sources'] = result['citations']
            
            time.sleep(self.rate_limit_delay)  # Rate limiting
            return analysis
            
        except requests.exceptions.RequestException as e:
            print(f"Perplexity API error: {e}")
            return self.fallback_analysis()
    
    def create_btc_analysis_prompt(self, market_data: Dict, indicators: Dict) -> str:
        """Create comprehensive BTC analysis prompt"""
        
        current_price = market_data['price']
        volume_24h = market_data['volume']
        change_24h = market_data['change_24h']
        
        rsi = indicators['rsi']
        macd = indicators['macd']
        sma_20 = indicators['sma_20']
        sma_50 = indicators['sma_50']
        bb_upper = indicators['bb_upper']
        bb_lower = indicators['bb_lower']
        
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
            "entry_price": 45000.00,
            "stop_loss": 44000.00,
            "take_profit": 47000.00,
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
    
    def parse_ai_response(self, response_text: str) -> Dict:
        """Parse AI response and extract trading signal"""
        try:
            # Try to extract JSON from response
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            
            if start_idx != -1 and end_idx != -1:
                json_str = response_text[start_idx:end_idx]
                analysis = json.loads(json_str)
                
                # Validate required fields
                required_fields = ['signal', 'confidence', 'entry_price']
                if all(field in analysis for field in required_fields):
                    return analysis
            
            # Fallback parsing if JSON extraction fails
            return self.extract_signal_from_text(response_text)
            
        except json.JSONDecodeError:
            return self.extract_signal_from_text(response_text)
    
    def extract_signal_from_text(self, text: str) -> Dict:
        """Extract trading signal from plain text response"""
        text_upper = text.upper()
        
        # Determine signal
        if 'BUY' in text_upper and 'SELL' not in text_upper:
            signal = 'BUY'
        elif 'SELL' in text_upper and 'BUY' not in text_upper:
            signal = 'SELL'
        else:
            signal = 'HOLD'
        
        # Extract confidence (look for percentage or decimal)
        import re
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
            'parsing_method': 'text_extraction'
        }
    
    def fallback_analysis(self) -> Dict:
        """Fallback analysis when API fails"""
        return {
            'signal': 'HOLD',
            'confidence': 0.0,
            'entry_price': None,
            'analysis_text': 'API unavailable - using fallback',
            'error': True
        }
```

### 3.2 Prompt Engineering
```python
# src/ai/prompts.py
from datetime import datetime, timedelta

class BTCPromptTemplates:
    
    @staticmethod
    def scalping_prompt(market_data, indicators):
        """5-15 minute scalping analysis"""
        return f"""
        BTC/USD Scalping Analysis (5-15 min timeframe):
        
        Current: ${market_data['price']:,.2f}
        RSI: {indicators['rsi']:.1f}
        MACD: {indicators['macd']:.4f}
        
        Focus on:
        - Immediate momentum shifts
        - Support/resistance levels
        - Volume confirmation
        - Quick profit opportunities (0.5-2%)
        
        Provide RAPID trading decision with 60-second execution window.
        """
    
    @staticmethod
    def swing_trading_prompt(market_data, indicators, news_sentiment=None):
        """4-24 hour swing trading analysis"""
        return f"""
        BTC/USD Swing Trading Analysis (4-24 hour timeframe):
        
        Price: ${market_data['price']:,.2f}
        24h Change: {market_data['change_24h']:.2f}%
        RSI: {indicators['rsi']:.1f}
        SMA Cross: {'Bullish' if indicators['sma_20'] > indicators['sma_50'] else 'Bearish'}
        
        Consider:
        - Daily/4H chart patterns
        - Macro news impact
        - Institutional flows
        - Weekend/weekday patterns
        
        Target: 2-8% profit over 4-24 hours
        """
    
    @staticmethod
    def risk_assessment_prompt(market_data, position_size, portfolio_value):
        """Risk-focused analysis prompt"""
        position_pct = (position_size / portfolio_value) * 100
        
        return f"""
        BTC/USD Risk Assessment:
        
        Portfolio Value: ${portfolio_value:,.2f}
        Proposed Position: ${position_size:,.2f} ({position_pct:.1f}% of portfolio)
        Current BTC Price: ${market_data['price']:,.2f}
        24h Volatility: {market_data['change_24h']:.2f}%
        
        Evaluate:
        - Position sizing appropriateness
        - Current market volatility
        - Potential drawdown scenarios
        - Black swan event risks
        
        Maximum acceptable loss: 2% of portfolio
        """
```

**Phase 3 Deliverables:**
- ✅ Perplexity AI client integration
- ✅ Prompt engineering for BTC analysis
- ✅ Response parsing and validation
- ✅ Rate limiting and error handling

---

## Phase 4: Basic Trading Logic (Days 23-36)

### 4.1 Signal Generation Engine
```python
# src/trading/signals.py
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List
import numpy as np

class BTCSignalGenerator:
    def __init__(self, perplexity_client, data_fetcher, config):
        self.ai_client = perplexity_client
        self.data_fetcher = data_fetcher
        self.config = config
        self.signal_history = []
        
    async def generate_signal(self) -> Dict:
        """Generate comprehensive BTC trading signal"""
        
        # Get current market data
        market_data = self.data_fetcher.get_current_price()
        if not market_data:
            return self.no_signal_response("Market data unavailable")
        
        # Get historical data for indicators
        historical_data = self.data_fetcher.get_historical_data(timeframe='1h', limit=100)
        if historical_data is None:
            return self.no_signal_response("Historical data unavailable")
        
        # Calculate technical indicators
        indicators = self.calculate_indicators(historical_data)
        
        # Get AI analysis
        ai_analysis = await self.get_ai_analysis(market_data, indicators)
        
        # Combine technical and AI signals
        combined_signal = self.combine_signals(indicators, ai_analysis, market_data)
        
        # Store signal
        self.store_signal(combined_signal)
        
        return combined_signal
    
    def calculate_indicators(self, data):
        """Calculate all technical indicators"""
        close_prices = data['close']
        
        indicators = {
            'rsi': self.rsi(close_prices).iloc[-1],
            'macd': self.macd(close_prices)['macd'].iloc[-1],
            'macd_signal': self.macd(close_prices)['signal'].iloc[-1],
            'sma_20': close_prices.rolling(20).mean().iloc[-1],
            'sma_50': close_prices.rolling(50).mean().iloc[-1],
            'ema_12': close_prices.ewm(span=12).mean().iloc[-1],
            'ema_26': close_prices.ewm(span=26).mean().iloc[-1],
            'bb_upper': self.bollinger_bands(close_prices)['upper'].iloc[-1],
            'bb_lower': self.bollinger_bands(close_prices)['lower'].iloc[-1],
            'volume_sma': data['volume'].rolling(20).mean().iloc[-1],
            'current_volume': data['volume'].iloc[-1]
        }
        
        # Add derived indicators
        indicators['macd_histogram'] = indicators['macd'] - indicators['macd_signal']
        indicators['sma_cross'] = 1 if indicators['sma_20'] > indicators['sma_50'] else 0
        indicators['volume_ratio'] = indicators['current_volume'] / indicators['volume_sma']
        
        return indicators
    
    async def get_ai_analysis(self, market_data, indicators):
        """Get Perplexity AI analysis"""
        try:
            analysis = self.ai_client.analyze_btc_market(market_data, indicators)
            return analysis
        except Exception as e:
            print(f"AI analysis error: {e}")
            return self.fallback_ai_analysis()
    
    def combine_signals(self, indicators, ai_analysis, market_data):
        """Combine technical and AI signals"""
        
        # Technical signal scoring
        tech_score = self.calculate_technical_score(indicators, market_data)
        
        # AI signal processing
        ai_signal = ai_analysis.get('signal', 'HOLD')
        ai_confidence = ai_analysis.get('confidence', 0.5)
        
        # Weight the signals (60% AI, 40% Technical)
        ai_weight = 0.6
        tech_weight = 0.4
        
        # Convert signals to numeric scores
        signal_map = {'BUY': 1, 'HOLD': 0, 'SELL': -1}
        ai_score = signal_map.get(ai_signal, 0)
        
        # Combined score
        combined_score = (ai_score * ai_confidence * ai_weight) + (tech_score * tech_weight)
        
        # Determine final signal
        if combined_score > 0.3:
            final_signal = 'BUY'
            confidence = min(abs(combined_score), 1.0)
        elif combined_score < -0.3:
            final_signal = 'SELL'
            confidence = min(abs(combined_score), 1.0)
        else:
            final_signal = 'HOLD'
            confidence = 0.5
        
        # Risk adjustments
        final_signal, confidence = self.apply_risk_filters(
            final_signal, confidence, indicators, market_data
        )
        
        return {
            'timestamp': datetime.now(),
            'signal': final_signal,
            'confidence': confidence,
            'entry_price': market_data['price'],
            'stop_loss': self.calculate_stop_loss(market_data['price'], final_signal),
            'take_profit': self.calculate_take_profit(market_data['price'], final_signal),
            'position_size': self.calculate_position_size(confidence),
            'technical_score': tech_score,
            'ai_analysis': ai_analysis,
            'indicators': indicators,
            'reasoning': f"Combined score: {combined_score:.3f}, AI: {ai_signal}({ai_confidence:.2f}), Tech: {tech_score:.2f}"
        }
    
    def calculate_technical_score(self, indicators, market_data):
        """Calculate technical analysis score (-1 to 1)"""
        score = 0
        
        # RSI scoring
        rsi = indicators['rsi']
        if rsi < 30:  # Oversold
            score += 0.3
        elif rsi > 70:  # Overbought  
            score -= 0.3
        
        # MACD scoring
        if indicators['macd_histogram'] > 0:
            score += 0.2
        else:
            score -= 0.2
        
        # SMA cross scoring
        if indicators['sma_cross'] == 1:  # Bullish cross
            score += 0.2
        else:
            score -= 0.2
        
        # Volume confirmation
        if indicators['volume_ratio'] > 1.2:  # High volume
            score *= 1.1  # Amplify signal
        elif indicators['volume_ratio'] < 0.8:  # Low volume
            score *= 0.8  # Dampen signal
        
        # Bollinger Bands
        current_price = market_data['price']
        if current_price <= indicators['bb_lower']:  # Near lower band
            score += 0.1
        elif current_price >= indicators['bb_upper']:  # Near upper band
            score -= 0.1
        
        return max(-1, min(1, score))  # Clamp to [-1, 1]
    
    def apply_risk_filters(self, signal, confidence, indicators, market_data):
        """Apply risk-based filters to signals"""
        
        # High volatility filter
        if market_data['change_24h'] > 15:  # Very high volatility
            confidence *= 0.7  # Reduce confidence
        
        # Extreme RSI filter
        if indicators['rsi'] > 85 or indicators['rsi'] < 15:
            if signal == 'BUY' and indicators['rsi'] > 85:
                signal = 'HOLD'  # Don't buy in extreme overbought
            elif signal == 'SELL' and indicators['rsi'] < 15:
                signal = 'HOLD'  # Don't sell in extreme oversold
        
        # Weekend filter (if applicable)
        if datetime.now().weekday() >= 5:  # Weekend
            confidence *= 0.9  # Slightly reduce weekend confidence
        
        return signal, confidence
    
    def calculate_stop_loss(self, entry_price, signal):
        """Calculate stop loss price"""
        if signal == 'BUY':
            return entry_price * (1 - self.config.STOP_LOSS_PCT)
        elif signal == 'SELL':
            return entry_price * (1 + self.config.STOP_LOSS_PCT)
        return None
    
    def calculate_take_profit(self, entry_price, signal):
        """Calculate take profit price"""
        if signal == 'BUY':
            return entry_price * (1 + self.config.TAKE_PROFIT_PCT)
        elif signal == 'SELL':
            return entry_price * (1 - self.config.TAKE_PROFIT_PCT)
        return None
    
    def calculate_position_size(self, confidence):
        """Calculate position size based on confidence"""
        base_size = self.config.MAX_POSITION_SIZE
        return base_size * confidence
    
    # Helper methods for technical indicators
    def rsi(self, prices, window=14):
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
        rs = gain / loss
        return 100 - (100 / (1 + rs))
    
    def macd(self, prices, fast=12, slow=26, signal=9):
        exp1 = prices.ewm(span=fast).mean()
        exp2 = prices.ewm(span=slow).mean()
        macd_line = exp1 - exp2
        signal_line = macd_line.ewm(span=signal).mean()
        return {'macd': macd_line, 'signal': signal_line}
    
    def bollinger_bands(self, prices, window=20, num_std=2):
        sma = prices.rolling(window=window).mean()
        std = prices.rolling(window=window).std()
        return {
            'upper': sma + (std * num_std),
            'lower': sma - (std * num_std)
        }
```

### 4.2 Decision Engine
```python
# src/trading/decision_engine.py
from datetime import datetime, timedelta
import asyncio

class BTCDecisionEngine:
    def __init__(self, signal_generator, risk_manager, config):
        self.signal_generator = signal_generator
        self.risk_manager = risk_manager
        self.config = config
        self.last_signal_time = None
        self.active_position = None
        
    async def make_trading_decision(self):
        """Main decision-making logic"""
        
        # Check if enough time has passed since last signal
        if self.last_signal_time:
            time_diff = datetime.now() - self.last_signal_time
            if time_diff.total_seconds() < self.config.ANALYSIS_INTERVAL:
                return None
        
        # Generate new signal
        signal = await self.signal_generator.generate_signal()
        self.last_signal_time = datetime.now()
        
        # Apply risk management filters
        risk_approved = self.risk_manager.evaluate_signal(signal, self.active_position)
        
        if not risk_approved:
            print(f"Signal rejected by risk management: {signal['signal']}")
            return None
        
        # Check confidence threshold
        if signal['confidence'] < self.config.CONFIDENCE_THRESHOLD:
            print(f"Signal confidence too low: {signal['confidence']:.2f}")
            return None
        
        # Make decision based on current position
        decision = self.determine_action(signal)
        
        return decision
    
    def determine_action(self, signal):
        """Determine what action to take based on signal and current position"""
        
        current_signal = signal['signal']
        
        # No position - can open new position
        if not self.active_position:
            if current_signal in ['BUY', 'SELL']:
                return {
                    'action': 'OPEN_POSITION',
                    'side': current_signal,
                    'signal': signal
                }
        
        # Have position - check if should close or hold
        else:
            position_side = self.active_position['side']
            
            # Check stop loss / take profit
            current_price = signal['entry_price']
            entry_price = self.active_position['entry_price']
            
            if position_side == 'BUY':
                # Check stop loss
                if current_price <= self.active_position['stop_loss']:
                    return {
                        'action': 'CLOSE_POSITION',
                        'reason': 'STOP_LOSS',
                        'signal': signal
                    }
                # Check take profit
                elif current_price >= self.active_position['take_profit']:
                    return {
                        'action': 'CLOSE_POSITION', 
                        'reason': 'TAKE_PROFIT',
                        'signal': signal
                    }
                # Check for reversal signal
                elif current_signal == 'SELL' and signal['confidence'] > 0.8:
                    return {
                        'action': 'CLOSE_POSITION',
                        'reason': 'REVERSAL_SIGNAL',
                        'signal': signal
                    }
            
            elif position_side == 'SELL':
                # Similar logic for short positions
                if current_price >= self.active_position['stop_loss']:
                    return {
                        'action': 'CLOSE_POSITION',
                        'reason': 'STOP_LOSS',
                        'signal': signal
                    }
                elif current_price <= self.active_position['take_profit']:
                    return {
                        'action': 'CLOSE_POSITION',
                        'reason': 'TAKE_PROFIT', 
                        'signal': signal
                    }
                elif current_signal == 'BUY' and signal['confidence'] > 0.8:
                    return {
                        'action': 'CLOSE_POSITION',
                        'reason': 'REVERSAL_SIGNAL',
                        'signal': signal
                    }
        
        # Default: hold position or wait
        return {
            'action': 'HOLD',
            'signal': signal
        }
```

**Phase 4 Deliverables:**
- ✅ Signal generation engine
- ✅ Technical analysis integration
- ✅ AI + Technical signal combination
- ✅ Decision-making logic

---

## Phase 5: Risk Management (Days 37-46)

### 5.1 Risk Manager
```python
# src/trading/risk_manager.py
from datetime import datetime, timedelta
import numpy as np

class BTCRiskManager:
    def __init__(self, config):
        self.config = config
        self.daily_pnl = 0
        self.max_daily_loss = config.MAX_DAILY_LOSS
        self.max_position_size = config.MAX_POSITION_SIZE
        self.consecutive_losses = 0
        self.last_reset_date = datetime.now().date()
        
    def evaluate_signal(self, signal, current_position=None):
        """Evaluate if signal meets risk criteria"""
        
        # Reset daily counters if new day
        self.reset_daily_counters()
        
        # Check daily loss limit
        if abs(self.daily_pnl) >= self.max_daily_loss:
            print(f"Daily loss limit reached: {self.daily_pnl:.4f}")
            return False
        
        # Check position size
        if signal['position_size'] > self.max_position_size:
            print(f"Position size too large: {signal['position_size']:.4f}")
            return False
        
        # Check confidence threshold
        if signal['confidence'] < self.config.CONFIDENCE_THRESHOLD:
            print(f"Confidence too low: {signal['confidence']:.2f}")
            return False
        
        # Check consecutive losses
        if self.consecutive_losses >= 3:
            print(f"Too many consecutive losses: {self.consecutive_losses}")
            return False
        
        # Volatility check
        if not self.check_volatility_limits(signal):
            return False
        
        # Position correlation check
        if not self.check_position_correlation(signal, current_position):
            return False
        
        return True
    
    def check_volatility_limits(self, signal):
        """Check if market volatility is within acceptable limits"""
        # Get market data from signal
        if 'indicators' in signal:
            # Calculate volatility from price changes
            # This would need historical data - simplified here
            volatility_threshold = 0.20  # 20% max volatility
            # In real implementation, calculate actual volatility
            return True
        return True
    
    def check_position_correlation(self, signal, current_position):
        """Check for position correlation issues"""
        if not current_position:
            return True
            
        # Don't allow same-direction signals too close together
        if (signal['signal'] == current_position.get('side') and 
            signal['confidence'] < 0.9):
            return False
            
        return True
    
    def calculate_position_size(self, signal, portfolio_value):
        """Calculate safe position size"""
        base_size = signal['position_size']
        confidence = signal['confidence']
        
        # Risk-adjusted position size
        risk_adjusted_size = base_size * confidence
        
        # Kelly criterion adjustment (simplified)
        win_rate = 0.6  # Estimated win rate
        avg_win = 0.04  # 4% average win
        avg_loss = 0.02  # 2% average loss
        
        kelly_fraction = (win_rate * avg_win - (1 - win_rate) * avg_loss) / avg_win
        kelly_adjusted_size = min(risk_adjusted_size, kelly_fraction * 0.5)  # Conservative Kelly
        
        # Final position size
        final_size = min(kelly_adjusted_size, self.max_position_size)
        
        return max(0.001, final_size)  # Minimum 0.1% position
    
    def update_pnl(self, pnl):
        """Update daily P&L tracking"""
        self.daily_pnl += pnl
        
        if pnl < 0:
            self.consecutive_losses += 1
        else:
            self.consecutive_losses = 0
    
    def reset_daily_counters(self):
        """Reset daily counters at start of new day"""
        current_date = datetime.now().date()
        if current_date > self.last_reset_date:
            self.daily_pnl = 0
            self.last_reset_date = current_date
    
    def emergency_shutdown_check(self, portfolio_value, initial_portfolio_value):
        """Check if emergency shutdown is needed"""
        total_loss_pct = (initial_portfolio_value - portfolio_value) / initial_portfolio_value
        
        if total_loss_pct > 0.10:  # 10% total portfolio loss
            return True, "Emergency shutdown: 10% portfolio loss reached"
        
        if abs(self.daily_pnl) > self.max_daily_loss * 2:
            return True, "Emergency shutdown: Excessive daily loss"
        
        return False, None
```

**Phase 5 Deliverables:**
- ✅ Position sizing algorithms
- ✅ Stop loss mechanisms
- ✅ Daily loss limits
- ✅ Emergency shutdown triggers

---

## Phase 6: Paper Trading (Days 47-67)

### 6.1 Paper Trading Engine
```python
# src/trading/paper_trader.py
import asyncio
from datetime import datetime
import pandas as pd

class BTCPaperTrader:
    def __init__(self, initial_balance=10000):
        self.balance = initial_balance
        self.initial_balance = initial_balance
        self.positions = []
        self.closed_trades = []
        self.current_position = None
        
    def execute_trade(self, decision):
        """Execute paper trade based on decision"""
        
        if decision['action'] == 'OPEN_POSITION':
            return self.open_position(decision)
        elif decision['action'] == 'CLOSE_POSITION':
            return self.close_position(decision)
        
        return None
    
    def open_position(self, decision):
        """Open new paper position"""
        signal = decision['signal']
        
        if self.current_position:
            print("Cannot open position: Already have active position")
            return None
        
        # Calculate position details
        entry_price = signal['entry_price']
        position_size_pct = signal['position_size']
        position_value = self.balance * position_size_pct
        
        if signal['signal'] == 'BUY':
            btc_amount = position_value / entry_price
        else:  # SELL (short)
            btc_amount = -position_value / entry_price
        
        position = {
            'id': len(self.positions) + 1,
            'timestamp': datetime.now(),
            'side': signal['signal'],
            'entry_price': entry_price,
            'btc_amount': btc_amount,
            'position_value': position_value,
            'stop_loss': signal['stop_loss'],
            'take_profit': signal['take_profit'],
            'ai_confidence': signal['confidence'],
            'reasoning': signal['reasoning']
        }
        
        self.current_position = position
        self.positions.append(position)
        
        print(f"PAPER TRADE OPENED:")
        print(f"  Side: {position['side']}")
        print(f"  Amount: {btc_amount:.6f} BTC") 
        print(f"  Entry: ${entry_price:,.2f}")
        print(f"  Stop Loss: ${signal['stop_loss']:,.2f}")
        print(f"  Take Profit: ${signal['take_profit']:,.2f}")
        
        return position
    
    def close_position(self, decision):
        """Close current paper position"""
        
        if not self.current_position:
            print("No position to close")
            return None
        
        signal = decision['signal']
        exit_price = signal['entry_price']
        
        # Calculate P&L
        position = self.current_position
        
        if position['side'] == 'BUY':
            pnl = position['btc_amount'] * (exit_price - position['entry_price'])
        else:  # SELL (short)
            pnl = abs(position['btc_amount']) * (position['entry_price'] - exit_price)
        
        pnl_pct = pnl / position['position_value']
        
        # Update balance
        self.balance += pnl
        
        # Create closed trade record
        closed_trade = {
            'position_id': position['id'],
            'open_time': position['timestamp'],
            'close_time': datetime.now(),
            'side': position['side'],
            'entry_price': position['entry_price'],
            'exit_price': exit_price,
            'btc_amount': position['btc_amount'],
            'pnl': pnl,
            'pnl_pct': pnl_pct,
            'close_reason': decision['reason'],
            'duration': datetime.now() - position['timestamp']
        }
        
        self.closed_trades.append(closed_trade)
        self.current_position = None
        
        print(f"PAPER TRADE CLOSED:")
        print(f"  P&L: ${pnl:+,.2f} ({pnl_pct:+.2%})")
        print(f"  Reason: {decision['reason']}")
        print(f"  New Balance: ${self.balance:,.2f}")
        
        return closed_trade
    
    def get_performance_stats(self):
        """Calculate performance statistics"""
        if not self.closed_trades:
            return None
        
        df = pd.DataFrame(self.closed_trades)
        
        total_return = (self.balance - self.initial_balance) / self.initial_balance
        total_trades = len(self.closed_trades)
        winning_trades = len(df[df['pnl'] > 0])
        losing_trades = len(df[df['pnl'] < 0])
        win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
        avg_win = df[df['pnl'] > 0]['pnl'].mean() if winning_trades > 0 else 0
        avg_loss = df[df['pnl'] < 0]['pnl'].mean() if losing_trades > 0 else 0
        
        profit_factor = abs(avg_win * winning_trades / (avg_loss * losing_trades)) if losing_trades > 0 else float('inf')
        
        max_drawdown = self.calculate_max_drawdown()
        
        stats = {
            'total_return': total_return,
            'total_return_pct': total_return * 100,
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': losing_trades,
            'win_rate': win_rate,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'profit_factor': profit_factor,
            'max_drawdown': max_drawdown,
            'current_balance': self.balance,
            'sharpe_ratio': self.calculate_sharpe_ratio()
        }
        
        return stats
    
    def calculate_max_drawdown(self):
        """Calculate maximum drawdown"""
        if len(self.closed_trades) < 2:
            return 0
        
        balance_history = [self.initial_balance]
        running_balance = self.initial_balance
        
        for trade in self.closed_trades:
            running_balance += trade['pnl']
            balance_history.append(running_balance)
        
        peak = balance_history[0]
        max_dd = 0
        
        for balance in balance_history:
            if balance > peak:
                peak = balance
            drawdown = (peak - balance) / peak
            if drawdown > max_dd:
                max_dd = drawdown
        
        return max_dd
    
    def calculate_sharpe_ratio(self):
        """Calculate Sharpe ratio"""
        if len(self.closed_trades) < 2:
            return 0
        
        returns = [trade['pnl_pct'] for trade in self.closed_trades]
        
        if len(returns) == 0:
            return 0
        
        mean_return = np.mean(returns)
        std_return = np.std(returns)
        
        if std_return == 0:
            return 0
        
        # Annualized Sharpe (assuming daily trading)
        sharpe = (mean_return * 365) / (std_return * np.sqrt(365))
        
        return sharpe
```

### 6.2 Performance Dashboard
```python
# src/monitoring/dashboard.py
import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime, timedelta

class PerformanceDashboard:
    def __init__(self, paper_trader):
        self.paper_trader = paper_trader
    
    def generate_report(self):
        """Generate comprehensive performance report"""
        
        stats = self.paper_trader.get_performance_stats()
        if not stats:
            print("No trades to analyze yet")
            return
        
        print("\n" + "="*50)
        print("PAPER TRADING PERFORMANCE REPORT")
        print("="*50)
        
        print(f"Initial Balance: ${self.paper_trader.initial_balance:,.2f}")
        print(f"Current Balance: ${stats['current_balance']:,.2f}")
        print(f"Total Return: {stats['total_return_pct']:+.2f}%")
        print(f"Total Trades: {stats['total_trades']}")
        print(f"Win Rate: {stats['win_rate']:.1%}")
        print(f"Profit Factor: {stats['profit_factor']:.2f}")
        print(f"Max Drawdown: {stats['max_drawdown']:.1%}")
        print(f"Sharpe Ratio: {stats['sharpe_ratio']:.2f}")
        
        if stats['winning_trades'] > 0:
            print(f"Average Win: ${stats['avg_win']:+.2f}")
        if stats['losing_trades'] > 0:
            print(f"Average Loss: ${stats['avg_loss']:+.2f}")
        
        # Trade breakdown
        print(f"\nTrade Breakdown:")
        print(f"  Winning Trades: {stats['winning_trades']}")
        print(f"  Losing Trades: {stats['losing_trades']}")
        
        # Recent trades
        print(f"\nRecent Trades:")
        for trade in self.paper_trader.closed_trades[-5:]:
            print(f"  {trade['close_time'].strftime('%Y-%m-%d %H:%M')} | "
                  f"{trade['side']} | ${trade['pnl']:+.2f} | {trade['close_reason']}")
    
    def plot_performance(self):
        """Plot performance charts"""
        if not self.paper_trader.closed_trades:
            return
        
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 10))
        
        # Balance over time
        self.plot_balance_curve(ax1)
        
        # P&L histogram
        self.plot_pnl_histogram(ax2)
        
        # Win/Loss ratio
        self.plot_win_loss_ratio(ax3)
        
        # Trade duration
        self.plot_trade_duration(ax4)
        
        plt.tight_layout()
        plt.show()
    
    def plot_balance_curve(self, ax):
        """Plot balance curve over time"""
        balance_history = [self.paper_trader.initial_balance]
        timestamps = [self.paper_trader.closed_trades[0]['open_time'] if self.paper_trader.closed_trades else datetime.now()]
        
        running_balance = self.paper_trader.initial_balance
        for trade in self.paper_trader.closed_trades:
            running_balance += trade['pnl']
            balance_history.append(running_balance)
            timestamps.append(trade['close_time'])
        
        ax.plot(timestamps, balance_history, 'b-', linewidth=2)
        ax.set_title('Portfolio Balance Over Time')
        ax.set_ylabel('Balance ($)')
        ax.grid(True)
    
    def plot_pnl_histogram(self, ax):
        """Plot P&L distribution"""
        pnls = [trade['pnl'] for trade in self.paper_trader.closed_trades]
        ax.hist(pnls, bins=20, alpha=0.7, color='green', edgecolor='black')
        ax.set_title('P&L Distribution')
        ax.set_xlabel('P&L ($)')
        ax.set_ylabel('Frequency')
        ax.grid(True)
    
    def plot_win_loss_ratio(self, ax):
        """Plot win/loss ratio pie chart"""
        stats = self.paper_trader.get_performance_stats()
        labels = ['Wins', 'Losses']
        sizes = [stats['winning_trades'], stats['losing_trades']]
        colors = ['green', 'red']
        
        ax.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90)
        ax.set_title('Win/Loss Ratio')
```

**Phase 6 Deliverables:**
- ✅ Paper trading environment
- ✅ Performance tracking
- ✅ Real-time monitoring
- ✅ 2+ weeks of testing data

---

## Phase 7: Live Trading (Days 68-81)

### 7.1 Live Trading Engine
```python
# src/trading/live_trader.py
import ccxt
import asyncio
from datetime import datetime

class BTCLiveTrader:
    def __init__(self, exchange_config, risk_manager):
        self.exchange = ccxt.binance({
            'apiKey': exchange_config['api_key'],
            'secret': exchange_config['secret'],
            'sandbox': False,  # LIVE TRADING
            'enableRateLimit': True,
        })
        
        self.risk_manager = risk_manager
        self.active_orders = {}
        self.positions = []
        
    def execute_live_trade(self, decision):
        """Execute real trade on exchange"""
        
        try:
            if decision['action'] == 'OPEN_POSITION':
                return self.open_live_position(decision)
            elif decision['action'] == 'CLOSE_POSITION':
                return self.close_live_position(decision)
                
        except Exception as e:
            print(f"Live trading error: {e}")
            return None
    
    def open_live_position(self, decision):
        """Open live position on exchange"""
        
        signal = decision['signal']
        
        # Get account balance
        balance = self.exchange.fetch_balance()
        usdt_balance = balance['USDT']['free']
        
        # Calculate position size
        position_value = usdt_balance * signal['position_size']
        
        if position_value < 10:  # Minimum order size
            print(f"Position size too small: ${position_value:.2f}")
            return None
        
        # Place market order
        if signal['signal'] == 'BUY':
            order = self.exchange.create_market_buy_order('BTC/USDT', None, position_value)
        else:
            # For short selling, would need futures account
            print("Short selling not implemented for spot trading")
            return None
        
        if order['status'] == 'closed':
            # Place stop loss order
            stop_loss_order = self.place_stop_loss(order, signal['stop_loss'])
            
            # Place take profit order  
            take_profit_order = self.place_take_profit(order, signal['take_profit'])
            
            position = {
                'order_id': order['id'],
                'timestamp': datetime.now(),
                'side': signal['signal'],
                'amount': order['amount'],
                'entry_price': order['price'],
                'stop_loss_order': stop_loss_order,
                'take_profit_order': take_profit_order,
                'signal': signal
            }
            
            self.positions.append(position)
            
            print(f"LIVE POSITION OPENED:")
            print(f"  Amount: {order['amount']:.6f} BTC")
            print(f"  Price: ${order['price']:,.2f}")
            print(f"  Value: ${order['cost']:,.2f}")
            
            return position
        
        return None
    
    def place_stop_loss(self, original_order, stop_price):
        """Place stop loss order"""
        try:
            stop_order = self.exchange.create_stop_loss_order(
                'BTC/USDT',
                original_order['amount'],
                stop_price,
                None,
                'sell'
            )
            return stop_order
        except Exception as e:
            print(f"Failed to place stop loss: {e}")
            return None
    
    def place_take_profit(self, original_order, target_price):
        """Place take profit order"""
        try:
            limit_order = self.exchange.create_limit_sell_order(
                'BTC/USDT',
                original_order['amount'],
                target_price
            )
            return limit_order
        except Exception as e:
            print(f"Failed to place take profit: {e}")
            return None
    
    def monitor_positions(self):
        """Monitor active positions and orders"""
        for position in self.positions:
            try:
                # Check if stop loss or take profit was triggered
                if position.get('stop_loss_order'):
                    stop_order = self.exchange.fetch_order(
                        position['stop_loss_order']['id'], 
                        'BTC/USDT'
                    )
                    
                    if stop_order['status'] == 'closed':
                        self.handle_position_closed(position, 'STOP_LOSS')
                
                if position.get('take_profit_order'):
                    tp_order = self.exchange.fetch_order(
                        position['take_profit_order']['id'],
                        'BTC/USDT'
                    )
                    
                    if tp_order['status'] == 'closed':
                        self.handle_position_closed(position, 'TAKE_PROFIT')
                        
            except Exception as e:
                print(f"Error monitoring position: {e}")
    
    def handle_position_closed(self, position, reason):
        """Handle position closure"""
        print(f"Position closed: {reason}")
        
        # Calculate P&L
        if reason == 'STOP_LOSS':
            exit_price = position['signal']['stop_loss']
        elif reason == 'TAKE_PROFIT':
            exit_price = position['signal']['take_profit']
        else:
            exit_price = None
        
        if exit_price:
            pnl = position['amount'] * (exit_price - position['entry_price'])
            print(f"P&L: ${pnl:+,.2f}")
            
            # Update risk manager
            self.risk_manager.update_pnl(pnl)
        
        # Remove from active positions
        self.positions.remove(position)
```

### 7.2 Live Monitoring System
```python
# src/monitoring/live_monitor.py
import asyncio
import smtplib
from email.mime.text import MIMEText
from datetime import datetime

class LiveTradingMonitor:
    def __init__(self, trader, config):
        self.trader = trader
        self.config = config
        self.alerts_sent = []
        
    async def monitor_trading_system(self):
        """Main monitoring loop"""
        while True:
            try:
                # Check system health  
                await self.check_api_connectivity()
                await self.check_balance_safety()
                await self.check_position_limits()
                await self.check_performance_metrics()
                
                # Monitor every 60 seconds
                await asyncio.sleep(60)
                
            except Exception as e:
                await self.send_alert(f"Monitoring system error: {e}")
                await asyncio.sleep(60)
    
    async def check_api_connectivity(self):
        """Check if exchange API is responding"""
        try:
            self.trader.exchange.fetch_ticker('BTC/USDT')
        except Exception as e:
            await self.send_alert(f"API connectivity issue: {e}")
    
    async def check_balance_safety(self):
        """Check if balance is within safe limits"""
        try:
            balance = self.trader.exchange.fetch_balance()
            total_value = balance['total']['USDT']
            
            # Check if loss exceeds emergency threshold
            initial_balance = self.config.INITIAL_BALANCE
            loss_pct = (initial_balance - total_value) / initial_balance
            
            if loss_pct > 0.15:  # 15% total loss
                await self.send_alert(f"EMERGENCY: {loss_pct:.1%} total loss!")
                # Could implement emergency shutdown here
                
        except Exception as e:
            await self.send_alert(f"Balance check error: {e}")
    
    async def send_alert(self, message):
        """Send alert via email/SMS"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        full_message = f"[{timestamp}] BTC Trading Bot Alert: {message}"
        
        print(f"ALERT: {full_message}")
        
        # Prevent spam
        if message not in self.alerts_sent:
            self.alerts_sent.append(message)
            # Implement email/SMS sending here
            # self.send_email(full_message)
```

**Phase 7 Deliverables:**
- ✅ Live trading execution
- ✅ Real order management
- ✅ Position monitoring
- ✅ Alert system

---

## Phase 8: Optimization & Scaling (Days 82+)

### 8.1 Machine Learning Enhancements
```python
# src/ml/model_optimizer.py
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score
import joblib

class TradingModelOptimizer:
    def __init__(self):
        self.model = RandomForestClassifier(n_estimators=100, random_state=42)
        self.feature_columns = []
        
    def prepare_training_data(self, signals_history, outcomes):
        """Prepare data for ML training"""
        
        features = []
        labels = []
        
        for signal, outcome in zip(signals_history, outcomes):
            # Extract features from signal
            feature_vector = [
                signal['confidence'],
                signal['technical_score'],
                signal['indicators']['rsi'],
                signal['indicators']['macd'],
                signal['indicators']['volume_ratio'],
                1 if signal['signal'] == 'BUY' else 0,
                signal['entry_price']
            ]
            
            features.append(feature_vector)
            labels.append(1 if outcome['pnl'] > 0 else 0)  # Binary: profitable or not
        
        return np.array(features), np.array(labels)
    
    def train_model(self, features, labels):
        """Train ML model to improve signal accuracy"""
        
        self.model.fit(features, labels)
        
        # Calculate accuracy
        predictions = self.model.predict(features)
        accuracy = accuracy_score(labels, predictions)
        
        print(f"Model trained with {accuracy:.2%} accuracy")
        
        # Save model
        joblib.dump(self.model, 'models/trading_model.pkl')
        
        return accuracy
    
    def enhance_signal(self, signal):
        """Use ML to enhance signal confidence"""
        
        feature_vector = [[
            signal['confidence'],
            signal['technical_score'],
            signal['indicators']['rsi'],
            signal['indicators']['macd'],
            signal['indicators']['volume_ratio'],
            1 if signal['signal'] == 'BUY' else 0,
            signal['entry_price']
        ]]
        
        # Get probability prediction
        probabilities = self.model.predict_proba(feature_vector)[0]
        ml_confidence = probabilities[1]  # Probability of success
        
        # Combine with original confidence
        enhanced_confidence = (signal['confidence'] * 0.7) + (ml_confidence * 0.3)
        
        signal['ml_confidence'] = ml_confidence
        signal['original_confidence'] = signal['confidence']
        signal['confidence'] = enhanced_confidence
        
        return signal
```

### 8.2 Advanced Strategy Framework
```python
# src/strategies/advanced_strategies.py

class MultiTimeframeStrategy:
    def __init__(self, perplexity_client, data_fetcher):
        self.ai_client = perplexity_client
        self.data_fetcher = data_fetcher
        self.timeframes = ['1m', '5m', '15m', '1h', '4h', '1d']
        
    async def analyze_multiple_timeframes(self):
        """Analyze BTC across multiple timeframes"""
        
        timeframe_signals = {}
        
        for tf in self.timeframes:
            try:
                data = self.data_fetcher.get_historical_data(timeframe=tf, limit=100)
                signal = await self.analyze_timeframe(data, tf)
                timeframe_signals[tf] = signal
            except Exception as e:
                print(f"Error analyzing {tf}: {e}")
        
        # Combine signals from different timeframes
        combined_signal = self.combine_timeframe_signals(timeframe_signals)
        
        return combined_signal
    
    def combine_timeframe_signals(self, signals):
        """Combine signals from multiple timeframes with weights"""
        
        # Timeframe weights (longer timeframes have more weight)
        weights = {
            '1m': 0.05,
            '5m': 0.10, 
            '15m': 0.15,
            '1h': 0.20,
            '4h': 0.25,
            '1d': 0.25
        }
        
        weighted_score = 0
        total_weight = 0
        
        signal_values = {'BUY': 1, 'HOLD': 0, 'SELL': -1}
        
        for tf, signal in signals.items():
            if signal and tf in weights:
                signal_value = signal_values.get(signal['signal'], 0)
                confidence = signal['confidence']
                weight = weights[tf]
                
                weighted_score += signal_value * confidence * weight
                total_weight += weight
        
        if total_weight > 0:
            final_score = weighted_score / total_weight
            
            # Convert back to signal
            if final_score > 0.3:
                final_signal = 'BUY'
                confidence = min(abs(final_score), 1.0)
            elif final_score < -0.3:
                final_signal = 'SELL'
                confidence = min(abs(final_score), 1.0)
            else:
                final_signal = 'HOLD'
                confidence = 0.5
        else:
            final_signal = 'HOLD'
            confidence = 0.0
        
        return {
            'signal': final_signal,
            'confidence': confidence,
            'timeframe_analysis': signals,
            'combined_score': final_score
        }
```

**Phase 8 Deliverables:**
- ✅ ML model integration
- ✅ Multi-timeframe analysis
- ✅ Advanced strategies
- ✅ Automated optimization

---

## Technology Stack & Dependencies

```python
# requirements.txt
ccxt==4.1.0
websocket-client==1.6.4
requests==2.31.0
pandas==2.1.3
numpy==1.25.2
python-dotenv==1.0.0
asyncio==3.4.3
sqlite3==2.6.0
matplotlib==3.8.2
scikit-learn==1.3.2
schedule==1.2.0
smtplib==3.4.3
```

## Risk Management Summary

- **Max Position Size**: 2% of portfolio per trade
- **Daily Loss Limit**: 5% of portfolio
- **Stop Loss**: 2% per trade
- **Take Profit**: 4% per trade
- **Emergency Shutdown**: 10% total portfolio loss
- **Confidence Threshold**: 70% minimum

## Expected Performance Targets

- **Win Rate**: 60-70%
- **Profit Factor**: >1.5
- **Max Drawdown**: <15%
- **Monthly Return**: 5-15%
- **Sharpe Ratio**: >1.0

## Timeline Summary

- **Total Development**: 3-4 months
- **Paper Trading**: 2-3 weeks minimum
- **Live Trading Start**: Small positions only
- **Full Deployment**: After 1 month of profitable live trading

This roadmap provides a comprehensive path from development to deployment of a BTC/USD trading bot using Perplexity AI. Each phase builds upon the previous one, ensuring a robust and profitable trading system.