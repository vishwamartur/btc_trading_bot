"""
Technical indicators for BTC/USD analysis
"""
import pandas as pd
import numpy as np
from typing import Dict, Optional


class TechnicalIndicators:
    """Calculate technical indicators for trading analysis"""
    
    @staticmethod
    def sma(data: pd.Series, window: int) -> pd.Series:
        """
        Simple Moving Average
        
        Args:
            data: Price data series
            window: Period for SMA
            
        Returns:
            SMA series
        """
        return data.rolling(window=window).mean()
    
    @staticmethod
    def ema(data: pd.Series, window: int) -> pd.Series:
        """
        Exponential Moving Average
        
        Args:
            data: Price data series
            window: Period for EMA
            
        Returns:
            EMA series
        """
        return data.ewm(span=window, adjust=False).mean()
    
    @staticmethod
    def rsi(data: pd.Series, window: int = 14) -> pd.Series:
        """
        Relative Strength Index
        
        Args:
            data: Price data series
            window: Period for RSI (default 14)
            
        Returns:
            RSI series (0-100)
        """
        delta = data.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=window).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=window).mean()
        
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        
        return rsi
    
    @staticmethod
    def macd(data: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> Dict[str, pd.Series]:
        """
        MACD (Moving Average Convergence Divergence)
        
        Args:
            data: Price data series
            fast: Fast EMA period (default 12)
            slow: Slow EMA period (default 26)
            signal: Signal line period (default 9)
            
        Returns:
            Dictionary with 'macd', 'signal', and 'histogram' series
        """
        exp1 = data.ewm(span=fast, adjust=False).mean()
        exp2 = data.ewm(span=slow, adjust=False).mean()
        macd_line = exp1 - exp2
        signal_line = macd_line.ewm(span=signal, adjust=False).mean()
        histogram = macd_line - signal_line
        
        return {
            'macd': macd_line,
            'signal': signal_line,
            'histogram': histogram
        }
    
    @staticmethod
    def bollinger_bands(data: pd.Series, window: int = 20, num_std: int = 2) -> Dict[str, pd.Series]:
        """
        Bollinger Bands
        
        Args:
            data: Price data series
            window: Period for moving average (default 20)
            num_std: Number of standard deviations (default 2)
            
        Returns:
            Dictionary with 'upper', 'middle', and 'lower' bands
        """
        sma = data.rolling(window=window).mean()
        std = data.rolling(window=window).std()
        
        return {
            'upper': sma + (std * num_std),
            'middle': sma,
            'lower': sma - (std * num_std)
        }
    
    @staticmethod
    def atr(high: pd.Series, low: pd.Series, close: pd.Series, window: int = 14) -> pd.Series:
        """
        Average True Range (volatility indicator)
        
        Args:
            high: High price series
            low: Low price series
            close: Close price series
            window: Period for ATR
            
        Returns:
            ATR series
        """
        high_low = high - low
        high_close = np.abs(high - close.shift())
        low_close = np.abs(low - close.shift())
        
        ranges = pd.concat([high_low, high_close, low_close], axis=1)
        true_range = np.max(ranges, axis=1)
        
        return true_range.rolling(window).mean()
    
    @staticmethod
    def stochastic(high: pd.Series, low: pd.Series, close: pd.Series, 
                   k_period: int = 14, d_period: int = 3) -> Dict[str, pd.Series]:
        """
        Stochastic Oscillator
        
        Args:
            high: High price series
            low: Low price series
            close: Close price series
            k_period: %K period
            d_period: %D period
            
        Returns:
            Dictionary with '%K' and '%D' series
        """
        lowest_low = low.rolling(window=k_period).min()
        highest_high = high.rolling(window=k_period).max()
        
        k_percent = 100 * ((close - lowest_low) / (highest_high - lowest_low))
        d_percent = k_percent.rolling(window=d_period).mean()
        
        return {
            '%K': k_percent,
            '%D': d_percent
        }
    
    @staticmethod
    def obv(close: pd.Series, volume: pd.Series) -> pd.Series:
        """
        On-Balance Volume
        
        Args:
            close: Close price series
            volume: Volume series
            
        Returns:
            OBV series
        """
        obv = (np.sign(close.diff()) * volume).fillna(0).cumsum()
        return obv
    
    @staticmethod
    def vwap(high: pd.Series, low: pd.Series, close: pd.Series, volume: pd.Series) -> pd.Series:
        """
        Volume Weighted Average Price
        
        Args:
            high: High price series
            low: Low price series
            close: Close price series
            volume: Volume series
            
        Returns:
            VWAP series
        """
        typical_price = (high + low + close) / 3
        return (typical_price * volume).cumsum() / volume.cumsum()
    
    @staticmethod
    def calculate_all_indicators(df: pd.DataFrame, config) -> Dict:
        """
        Calculate all technical indicators for a DataFrame
        
        Args:
            df: DataFrame with OHLCV data
            config: Configuration object with indicator settings
            
        Returns:
            Dictionary with all calculated indicators
        """
        close = df['close']
        high = df['high']
        low = df['low']
        volume = df['volume']
        
        # Moving Averages
        sma_20 = TechnicalIndicators.sma(close, config.SMA_SHORT)
        sma_50 = TechnicalIndicators.sma(close, config.SMA_LONG)
        ema_12 = TechnicalIndicators.ema(close, config.MACD_FAST)
        ema_26 = TechnicalIndicators.ema(close, config.MACD_SLOW)
        
        # RSI
        rsi = TechnicalIndicators.rsi(close, config.RSI_PERIOD)
        
        # MACD
        macd_data = TechnicalIndicators.macd(
            close, 
            config.MACD_FAST, 
            config.MACD_SLOW, 
            config.MACD_SIGNAL
        )
        
        # Bollinger Bands
        bb = TechnicalIndicators.bollinger_bands(close, config.BB_PERIOD, config.BB_STD)
        
        # ATR
        atr = TechnicalIndicators.atr(high, low, close)
        
        # Stochastic
        stoch = TechnicalIndicators.stochastic(high, low, close)
        
        # OBV
        obv = TechnicalIndicators.obv(close, volume)
        
        # VWAP
        vwap = TechnicalIndicators.vwap(high, low, close, volume)
        
        # Volume SMA
        volume_sma = TechnicalIndicators.sma(volume, 20)
        
        return {
            'rsi': rsi.iloc[-1] if len(rsi) > 0 else 50,
            'macd': macd_data['macd'].iloc[-1] if len(macd_data['macd']) > 0 else 0,
            'macd_signal': macd_data['signal'].iloc[-1] if len(macd_data['signal']) > 0 else 0,
            'macd_histogram': macd_data['histogram'].iloc[-1] if len(macd_data['histogram']) > 0 else 0,
            'sma_20': sma_20.iloc[-1] if len(sma_20) > 0 else close.iloc[-1],
            'sma_50': sma_50.iloc[-1] if len(sma_50) > 0 else close.iloc[-1],
            'ema_12': ema_12.iloc[-1] if len(ema_12) > 0 else close.iloc[-1],
            'ema_26': ema_26.iloc[-1] if len(ema_26) > 0 else close.iloc[-1],
            'bb_upper': bb['upper'].iloc[-1] if len(bb['upper']) > 0 else close.iloc[-1],
            'bb_middle': bb['middle'].iloc[-1] if len(bb['middle']) > 0 else close.iloc[-1],
            'bb_lower': bb['lower'].iloc[-1] if len(bb['lower']) > 0 else close.iloc[-1],
            'atr': atr.iloc[-1] if len(atr) > 0 else 0,
            'stoch_k': stoch['%K'].iloc[-1] if len(stoch['%K']) > 0 else 50,
            'stoch_d': stoch['%D'].iloc[-1] if len(stoch['%D']) > 0 else 50,
            'obv': obv.iloc[-1] if len(obv) > 0 else 0,
            'vwap': vwap.iloc[-1] if len(vwap) > 0 else close.iloc[-1],
            'volume_sma': volume_sma.iloc[-1] if len(volume_sma) > 0 else volume.iloc[-1],
            'current_volume': volume.iloc[-1] if len(volume) > 0 else 0,
            'volume_ratio': (volume.iloc[-1] / volume_sma.iloc[-1]) if len(volume_sma) > 0 and volume_sma.iloc[-1] > 0 else 1,
            'sma_cross': 1 if (len(sma_20) > 0 and len(sma_50) > 0 and sma_20.iloc[-1] > sma_50.iloc[-1]) else 0,
        }

