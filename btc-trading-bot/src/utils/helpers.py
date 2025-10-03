"""
Helper utility functions
"""
from datetime import datetime, timedelta
import json
import time
from functools import wraps


def format_currency(amount, decimals=2):
    """Format amount as currency"""
    return f"${amount:,.{decimals}f}"


def format_percentage(value, decimals=2):
    """Format value as percentage"""
    return f"{value*100:.{decimals}f}%"


def format_btc(amount, decimals=6):
    """Format BTC amount"""
    return f"{amount:.{decimals}f} BTC"


def calculate_percentage_change(old_value, new_value):
    """Calculate percentage change between two values"""
    if old_value == 0:
        return 0
    return (new_value - old_value) / old_value


def timestamp_to_string(timestamp, format_str='%Y-%m-%d %H:%M:%S'):
    """Convert timestamp to string"""
    if isinstance(timestamp, (int, float)):
        timestamp = datetime.fromtimestamp(timestamp)
    return timestamp.strftime(format_str)


def string_to_timestamp(date_string, format_str='%Y-%m-%d %H:%M:%S'):
    """Convert string to timestamp"""
    return datetime.strptime(date_string, format_str)


def retry_on_failure(max_retries=3, delay=1, backoff=2):
    """Decorator to retry function on failure"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            retries = 0
            current_delay = delay
            
            while retries < max_retries:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    retries += 1
                    if retries >= max_retries:
                        raise e
                    
                    print(f"Retry {retries}/{max_retries} after error: {e}")
                    time.sleep(current_delay)
                    current_delay *= backoff
            
            return None
        return wrapper
    return decorator


def rate_limit(calls_per_second=1):
    """Decorator to rate limit function calls"""
    min_interval = 1.0 / calls_per_second
    last_called = [0.0]
    
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            elapsed = time.time() - last_called[0]
            left_to_wait = min_interval - elapsed
            
            if left_to_wait > 0:
                time.sleep(left_to_wait)
            
            result = func(*args, **kwargs)
            last_called[0] = time.time()
            return result
        return wrapper
    return decorator


def safe_divide(numerator, denominator, default=0):
    """Safely divide two numbers"""
    try:
        if denominator == 0:
            return default
        return numerator / denominator
    except (TypeError, ZeroDivisionError):
        return default


def clamp(value, min_value, max_value):
    """Clamp value between min and max"""
    return max(min_value, min(value, max_value))


def is_market_hours():
    """Check if it's market hours (crypto trades 24/7, but can be used for filtering)"""
    # Crypto markets are always open, but you might want to avoid certain times
    # For example, avoid trading during low liquidity hours
    current_hour = datetime.now().hour
    
    # Example: Avoid 2-4 AM UTC (typically low liquidity)
    if 2 <= current_hour < 4:
        return False
    
    return True


def calculate_position_value(amount, price):
    """Calculate position value in quote currency"""
    return amount * price


def calculate_pnl(entry_price, exit_price, amount, side='BUY'):
    """Calculate profit/loss for a trade"""
    if side == 'BUY':
        return amount * (exit_price - entry_price)
    else:  # SELL (short)
        return amount * (entry_price - exit_price)


def calculate_pnl_percentage(entry_price, exit_price, side='BUY'):
    """Calculate profit/loss percentage"""
    if side == 'BUY':
        return (exit_price - entry_price) / entry_price
    else:  # SELL (short)
        return (entry_price - exit_price) / entry_price


def validate_api_key(api_key):
    """Validate API key format"""
    if not api_key or len(api_key) < 10:
        return False
    return True


def parse_json_safely(json_string, default=None):
    """Safely parse JSON string"""
    try:
        return json.loads(json_string)
    except (json.JSONDecodeError, TypeError):
        return default if default is not None else {}


def get_time_until_next_interval(interval_seconds):
    """Get seconds until next interval"""
    now = datetime.now()
    seconds_since_midnight = (now - now.replace(hour=0, minute=0, second=0, microsecond=0)).total_seconds()
    seconds_into_interval = seconds_since_midnight % interval_seconds
    return interval_seconds - seconds_into_interval


def format_duration(seconds):
    """Format duration in human-readable format"""
    if seconds < 60:
        return f"{seconds:.0f}s"
    elif seconds < 3600:
        return f"{seconds/60:.1f}m"
    elif seconds < 86400:
        return f"{seconds/3600:.1f}h"
    else:
        return f"{seconds/86400:.1f}d"


def truncate_string(text, max_length=100, suffix='...'):
    """Truncate string to max length"""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix

