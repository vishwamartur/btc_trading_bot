"""
Market data fetcher for BTC/USD
"""
import ccxt
import asyncio
import websocket
import json
import threading
from datetime import datetime
import pandas as pd
from typing import Callable, Optional, Dict
import time


class BTCDataFetcher:
    """Fetch BTC/USD market data from exchanges"""

    def __init__(self, config):
        self.config = config
        self.exchange = None
        self.exchange_mainnet = None  # Separate connection for historical data
        self.ws = None
        self.ws_thread = None
        self.is_streaming = False
        self.historical_data_cache = []  # Cache for accumulating data
        self._initialize_exchange()

    def _initialize_exchange(self):
        """Initialize exchange connection"""
        try:
            # Primary exchange (testnet for paper trading)
            self.exchange = ccxt.binance({
                'apiKey': self.config.BINANCE_API_KEY,
                'secret': self.config.BINANCE_SECRET_KEY,
                'sandbox': self.config.USE_SANDBOX,
                'enableRateLimit': self.config.ENABLE_RATE_LIMIT,
                'options': {
                    'defaultType': 'spot',
                }
            })
            print(f"✓ Connected to Binance ({'Testnet' if self.config.USE_SANDBOX else 'Live'})")

            # Mainnet connection for historical data (read-only, no API keys needed)
            # This is safe because we're only reading public market data
            if self.config.USE_SANDBOX:
                try:
                    self.exchange_mainnet = ccxt.binance({
                        'enableRateLimit': True,
                        'options': {
                            'defaultType': 'spot',
                        }
                    })
                    print(f"✓ Connected to Binance Mainnet (read-only for historical data)")
                except Exception as e:
                    print(f"⚠ Warning: Could not connect to mainnet for historical data: {e}")
                    print(f"⚠ Will use testnet data (may have limited history)")
                    self.exchange_mainnet = None

        except Exception as e:
            print(f"✗ Failed to initialize exchange: {e}")
            self.exchange = None
    
    def get_historical_data(self, timeframe='1h', limit=500) -> Optional[pd.DataFrame]:
        """
        Fetch historical BTC/USDT data

        Uses mainnet for historical data if testnet is active (testnet has limited history).
        This is safe because we're only reading public market data, not trading.

        Args:
            timeframe: Candle timeframe (1m, 5m, 15m, 1h, 4h, 1d)
            limit: Number of candles to fetch

        Returns:
            DataFrame with OHLCV data
        """
        if not self.exchange:
            print("[ERROR] Exchange not initialized")
            return None

        # Choose which exchange to use for historical data
        # Use mainnet if available (better historical data), otherwise use primary exchange
        data_exchange = self.exchange_mainnet if self.exchange_mainnet else self.exchange
        exchange_label = "Mainnet" if self.exchange_mainnet else ("Testnet" if self.config.USE_SANDBOX else "Live")

        try:
            print(f"[INFO] Fetching {limit} candles ({timeframe}) from Binance {exchange_label}...")

            ohlcv = data_exchange.fetch_ohlcv(
                symbol=self.config.SYMBOL,
                timeframe=timeframe,
                limit=limit
            )

            if not ohlcv or len(ohlcv) == 0:
                print(f"[ERROR] No data returned from exchange")
                return None

            df = pd.DataFrame(
                ohlcv,
                columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
            )
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            df.set_index('timestamp', inplace=True)

            candles_received = len(df)
            print(f"✓ Fetched {candles_received} candles ({timeframe}) from {exchange_label}")

            # Warn if we didn't get enough data
            if candles_received < limit:
                print(f"[WARN] Requested {limit} candles but only received {candles_received}")
                if candles_received < 50:
                    print(f"[WARN] Insufficient data for technical indicators (need at least 50, got {candles_received})")

            # Cache the data for potential accumulation strategy
            if candles_received > 0:
                self._update_data_cache(df)

            return df

        except Exception as e:
            print(f"[ERROR] Error fetching historical data from {exchange_label}: {e}")

            # Try fallback to cached data if available
            if len(self.historical_data_cache) >= 50:
                print(f"[INFO] Using cached historical data ({len(self.historical_data_cache)} candles)")
                return self._get_cached_data()

            return None

    def _update_data_cache(self, new_data: pd.DataFrame):
        """Update the historical data cache with new candles"""
        try:
            if len(self.historical_data_cache) == 0:
                self.historical_data_cache = new_data.copy()
            else:
                # Merge new data with cache, removing duplicates
                combined = pd.concat([self.historical_data_cache, new_data])
                combined = combined[~combined.index.duplicated(keep='last')]
                combined = combined.sort_index()

                # Keep only the most recent 500 candles
                if len(combined) > 500:
                    combined = combined.tail(500)

                self.historical_data_cache = combined
        except Exception as e:
            print(f"[WARN] Error updating data cache: {e}")

    def _get_cached_data(self) -> Optional[pd.DataFrame]:
        """Get cached historical data"""
        if len(self.historical_data_cache) > 0:
            return self.historical_data_cache.copy()
        return None

    def get_data_availability_info(self) -> Dict:
        """
        Get information about data availability

        Returns:
            Dictionary with data availability information
        """
        info = {
            'exchange_connected': self.exchange is not None,
            'mainnet_available': self.exchange_mainnet is not None,
            'using_sandbox': self.config.USE_SANDBOX,
            'cached_candles': len(self.historical_data_cache),
            'data_source': 'mainnet' if self.exchange_mainnet else ('testnet' if self.config.USE_SANDBOX else 'live')
        }

        # Test fetch to see how many candles we can get
        try:
            test_data = self.get_historical_data(timeframe='1h', limit=100)
            if test_data is not None:
                info['available_candles'] = len(test_data)
                info['sufficient_data'] = len(test_data) >= 50
            else:
                info['available_candles'] = 0
                info['sufficient_data'] = False
        except Exception as e:
            info['available_candles'] = 0
            info['sufficient_data'] = False
            info['error'] = str(e)

        return info
    
    def get_current_price(self) -> Optional[Dict]:
        """
        Get current BTC/USDT price and market data
        
        Returns:
            Dictionary with current market data
        """
        if not self.exchange:
            print("Exchange not initialized")
            return None
        
        try:
            ticker = self.exchange.fetch_ticker(self.config.SYMBOL)
            
            return {
                'price': ticker['last'],
                'bid': ticker['bid'],
                'ask': ticker['ask'],
                'volume': ticker['baseVolume'],
                'change_24h': ticker['percentage'],
                'high_24h': ticker['high'],
                'low_24h': ticker['low'],
                'timestamp': datetime.now()
            }
            
        except Exception as e:
            print(f"✗ Error fetching current price: {e}")
            return None
    
    def get_order_book(self, limit=20) -> Optional[Dict]:
        """
        Get order book data
        
        Args:
            limit: Number of orders to fetch
            
        Returns:
            Dictionary with bids and asks
        """
        if not self.exchange:
            return None
        
        try:
            order_book = self.exchange.fetch_order_book(self.config.SYMBOL, limit)
            return {
                'bids': order_book['bids'],
                'asks': order_book['asks'],
                'timestamp': datetime.now()
            }
        except Exception as e:
            print(f"✗ Error fetching order book: {e}")
            return None
    
    def start_websocket_stream(self, callback: Callable):
        """
        Start real-time price stream via WebSocket
        
        Args:
            callback: Function to call with price updates
        """
        if self.is_streaming:
            print("WebSocket already streaming")
            return
        
        def on_message(ws, message):
            try:
                data = json.loads(message)
                if 'c' in data:  # Close price
                    price_data = {
                        'symbol': data['s'],
                        'price': float(data['c']),
                        'volume': float(data['v']),
                        'high': float(data['h']),
                        'low': float(data['l']),
                        'timestamp': datetime.now()
                    }
                    callback(price_data)
            except Exception as e:
                print(f"WebSocket message error: {e}")
        
        def on_error(ws, error):
            print(f"WebSocket error: {error}")
            self.is_streaming = False
        
        def on_close(ws, close_status_code, close_msg):
            print("WebSocket connection closed")
            self.is_streaming = False
        
        def on_open(ws):
            print("✓ WebSocket connection opened")
            self.is_streaming = True
        
        # Use appropriate WebSocket URL based on sandbox mode
        if self.config.USE_SANDBOX:
            socket_url = "wss://testnet.binance.vision/ws/btcusdt@ticker"
        else:
            socket_url = "wss://stream.binance.com:9443/ws/btcusdt@ticker"
        
        self.ws = websocket.WebSocketApp(
            socket_url,
            on_message=on_message,
            on_error=on_error,
            on_close=on_close,
            on_open=on_open
        )
        
        # Run WebSocket in separate thread
        self.ws_thread = threading.Thread(target=self.ws.run_forever)
        self.ws_thread.daemon = True
        self.ws_thread.start()
    
    def stop_websocket_stream(self):
        """Stop WebSocket stream"""
        if self.ws:
            self.ws.close()
            self.is_streaming = False
            print("✓ WebSocket stream stopped")
    
    def get_account_balance(self) -> Optional[Dict]:
        """
        Get account balance
        
        Returns:
            Dictionary with balance information
        """
        if not self.exchange:
            return None
        
        try:
            balance = self.exchange.fetch_balance()
            return {
                'BTC': {
                    'free': balance['BTC']['free'] if 'BTC' in balance else 0,
                    'used': balance['BTC']['used'] if 'BTC' in balance else 0,
                    'total': balance['BTC']['total'] if 'BTC' in balance else 0,
                },
                'USDT': {
                    'free': balance['USDT']['free'] if 'USDT' in balance else 0,
                    'used': balance['USDT']['used'] if 'USDT' in balance else 0,
                    'total': balance['USDT']['total'] if 'USDT' in balance else 0,
                },
                'timestamp': datetime.now()
            }
        except Exception as e:
            print(f"✗ Error fetching balance: {e}")
            return None
    
    def test_connection(self) -> bool:
        """Test exchange connection"""
        try:
            if not self.exchange:
                return False
            
            # Try to fetch ticker
            ticker = self.exchange.fetch_ticker(self.config.SYMBOL)
            print(f"✓ Connection test successful - BTC Price: ${ticker['last']:,.2f}")
            return True
            
        except Exception as e:
            print(f"✗ Connection test failed: {e}")
            return False

