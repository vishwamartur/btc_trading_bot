"""
Logging utility for the trading bot
"""
import logging
import sys
import io
from pathlib import Path
from datetime import datetime


class UnicodeStreamHandler(logging.StreamHandler):
    """Custom stream handler that handles Unicode on Windows"""

    def __init__(self, stream=None):
        # Force UTF-8 encoding for console output on Windows
        if stream is None:
            stream = sys.stdout

        # Wrap the stream with UTF-8 encoding
        if hasattr(stream, 'buffer'):
            stream = io.TextIOWrapper(stream.buffer, encoding='utf-8', errors='replace')

        super().__init__(stream)

    def emit(self, record):
        try:
            msg = self.format(record)
            # Replace Unicode emojis with ASCII equivalents for Windows compatibility
            msg = self._sanitize_message(msg)
            stream = self.stream
            stream.write(msg + self.terminator)
            self.flush()
        except Exception:
            self.handleError(record)

    def _sanitize_message(self, msg):
        """Replace Unicode emojis with ASCII equivalents"""
        replacements = {
            '✅': '[OK]',
            '❌': '[FAIL]',
            '⚠️': '[WARN]',
            '📊': '[DATA]',
            '📈': '[UP]',
            '📉': '[DOWN]',
            '💰': '[MONEY]',
            '🚀': '[START]',
            '🔴': '[LIVE]',
            '🟢': '[ACTIVE]',
            '⏸️': '[PAUSE]',
            '🤖': '[AI]',
            '🔍': '[CHECK]',
            '💡': '[INFO]',
            '🎯': '[TARGET]',
            '🔒': '[SAFE]',
        }

        for emoji, replacement in replacements.items():
            msg = msg.replace(emoji, replacement)

        return msg


class TradingLogger:
    """Custom logger for trading bot"""

    def __init__(self, name='TradingBot', log_file=None, level=logging.INFO):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(level)

        # Prevent duplicate handlers
        if self.logger.handlers:
            return

        # Create formatters
        detailed_formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )

        simple_formatter = logging.Formatter(
            '%(asctime)s - %(levelname)s - %(message)s',
            datefmt='%H:%M:%S'
        )

        # Console handler with Unicode support
        console_handler = UnicodeStreamHandler(sys.stdout)
        console_handler.setLevel(logging.INFO)
        console_handler.setFormatter(simple_formatter)
        self.logger.addHandler(console_handler)

        # File handler with UTF-8 encoding
        if log_file:
            log_path = Path(log_file)
            log_path.parent.mkdir(parents=True, exist_ok=True)

            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(detailed_formatter)
            self.logger.addHandler(file_handler)
    
    def info(self, message):
        """Log info message"""
        self.logger.info(message)
    
    def debug(self, message):
        """Log debug message"""
        self.logger.debug(message)
    
    def warning(self, message):
        """Log warning message"""
        self.logger.warning(message)
    
    def error(self, message):
        """Log error message"""
        self.logger.error(message)
    
    def critical(self, message):
        """Log critical message"""
        self.logger.critical(message)
    
    def trade(self, action, details):
        """Log trading action"""
        self.logger.info(f"TRADE: {action} - {details}")
    
    def signal(self, signal_type, confidence, price):
        """Log trading signal"""
        self.logger.info(f"SIGNAL: {signal_type} | Confidence: {confidence:.2%} | Price: ${price:,.2f}")
    
    def performance(self, stats):
        """Log performance statistics"""
        self.logger.info(f"PERFORMANCE: {stats}")


def get_logger(name='TradingBot', log_file=None):
    """Get or create a logger instance"""
    return TradingLogger(name, log_file)

