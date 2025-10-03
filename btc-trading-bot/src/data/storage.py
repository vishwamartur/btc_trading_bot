"""
Data storage module using SQLite
"""
import sqlite3
import pandas as pd
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Dict
import json


class DataStorage:
    """Handle data storage and retrieval using SQLite"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._ensure_db_directory()
        self.init_database()
    
    def _ensure_db_directory(self):
        """Ensure database directory exists"""
        db_dir = Path(self.db_path).parent
        db_dir.mkdir(parents=True, exist_ok=True)
    
    def init_database(self):
        """Initialize database tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Price data table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS price_data (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME NOT NULL,
                open REAL NOT NULL,
                high REAL NOT NULL,
                low REAL NOT NULL,
                close REAL NOT NULL,
                volume REAL NOT NULL,
                UNIQUE(timestamp)
            )
        ''')
        
        # Trading signals table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trading_signals (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME NOT NULL,
                signal VARCHAR(10) NOT NULL,
                confidence REAL NOT NULL,
                price REAL NOT NULL,
                technical_score REAL,
                ai_analysis TEXT,
                indicators TEXT,
                reasoning TEXT
            )
        ''')
        
        # Trades table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS trades (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                open_timestamp DATETIME NOT NULL,
                close_timestamp DATETIME,
                side VARCHAR(10) NOT NULL,
                amount REAL NOT NULL,
                entry_price REAL NOT NULL,
                exit_price REAL,
                stop_loss REAL,
                take_profit REAL,
                pnl REAL,
                pnl_pct REAL,
                status VARCHAR(20) NOT NULL,
                close_reason VARCHAR(50),
                confidence REAL,
                signal_id INTEGER,
                FOREIGN KEY (signal_id) REFERENCES trading_signals(id)
            )
        ''')
        
        # Performance metrics table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS performance_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME NOT NULL,
                total_trades INTEGER,
                winning_trades INTEGER,
                losing_trades INTEGER,
                win_rate REAL,
                total_pnl REAL,
                total_pnl_pct REAL,
                avg_win REAL,
                avg_loss REAL,
                profit_factor REAL,
                max_drawdown REAL,
                sharpe_ratio REAL,
                current_balance REAL
            )
        ''')
        
        # System logs table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS system_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME NOT NULL,
                level VARCHAR(20) NOT NULL,
                message TEXT NOT NULL,
                details TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
        print(f"✓ Database initialized: {self.db_path}")
    
    def store_price_data(self, data: pd.DataFrame):
        """
        Store price data
        
        Args:
            data: DataFrame with OHLCV data
        """
        try:
            conn = sqlite3.connect(self.db_path)
            data.to_sql('price_data', conn, if_exists='append', index=True, index_label='timestamp')
            conn.close()
        except sqlite3.IntegrityError:
            # Duplicate timestamp, skip
            pass
        except Exception as e:
            print(f"Error storing price data: {e}")
    
    def store_signal(self, signal_data: Dict) -> Optional[int]:
        """
        Store trading signal
        
        Args:
            signal_data: Dictionary with signal information
            
        Returns:
            Signal ID if successful, None otherwise
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO trading_signals
                (timestamp, signal, confidence, price, technical_score, ai_analysis, indicators, reasoning)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                signal_data.get('timestamp', datetime.now().isoformat()),
                signal_data['signal'],
                signal_data['confidence'],
                signal_data['entry_price'],
                signal_data.get('technical_score'),
                json.dumps(signal_data.get('ai_analysis', {})),
                json.dumps(signal_data.get('indicators', {})),
                signal_data.get('reasoning', '')
            ))
            
            signal_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            return signal_id
            
        except Exception as e:
            print(f"Error storing signal: {e}")
            return None
    
    def store_trade(self, trade_data: Dict) -> Optional[int]:
        """
        Store trade information
        
        Args:
            trade_data: Dictionary with trade information
            
        Returns:
            Trade ID if successful, None otherwise
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO trades
                (open_timestamp, close_timestamp, side, amount, entry_price, exit_price,
                 stop_loss, take_profit, pnl, pnl_pct, status, close_reason, confidence, signal_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                trade_data.get('open_timestamp', datetime.now().isoformat()),
                trade_data.get('close_timestamp'),
                trade_data['side'],
                trade_data['amount'],
                trade_data['entry_price'],
                trade_data.get('exit_price'),
                trade_data.get('stop_loss'),
                trade_data.get('take_profit'),
                trade_data.get('pnl'),
                trade_data.get('pnl_pct'),
                trade_data['status'],
                trade_data.get('close_reason'),
                trade_data.get('confidence'),
                trade_data.get('signal_id')
            ))
            
            trade_id = cursor.lastrowid
            conn.commit()
            conn.close()
            
            return trade_id
            
        except Exception as e:
            print(f"Error storing trade: {e}")
            return None
    
    def update_trade(self, trade_id: int, update_data: Dict):
        """
        Update existing trade
        
        Args:
            trade_id: Trade ID to update
            update_data: Dictionary with fields to update
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Build update query dynamically
            fields = []
            values = []
            for key, value in update_data.items():
                fields.append(f"{key} = ?")
                values.append(value)
            
            values.append(trade_id)
            query = f"UPDATE trades SET {', '.join(fields)} WHERE id = ?"
            
            cursor.execute(query, values)
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"Error updating trade: {e}")
    
    def get_recent_signals(self, limit: int = 10) -> List[Dict]:
        """Get recent trading signals"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM trading_signals 
                ORDER BY timestamp DESC 
                LIMIT ?
            ''', (limit,))
            
            columns = [desc[0] for desc in cursor.description]
            results = [dict(zip(columns, row)) for row in cursor.fetchall()]
            
            conn.close()
            return results
            
        except Exception as e:
            print(f"Error fetching signals: {e}")
            return []
    
    def get_recent_trades(self, limit: int = 10) -> List[Dict]:
        """Get recent trades"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM trades 
                ORDER BY open_timestamp DESC 
                LIMIT ?
            ''', (limit,))
            
            columns = [desc[0] for desc in cursor.description]
            results = [dict(zip(columns, row)) for row in cursor.fetchall()]
            
            conn.close()
            return results
            
        except Exception as e:
            print(f"Error fetching trades: {e}")
            return []
    
    def get_open_trades(self) -> List[Dict]:
        """Get all open trades"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM trades 
                WHERE status = 'OPEN'
                ORDER BY open_timestamp DESC
            ''')
            
            columns = [desc[0] for desc in cursor.description]
            results = [dict(zip(columns, row)) for row in cursor.fetchall()]
            
            conn.close()
            return results
            
        except Exception as e:
            print(f"Error fetching open trades: {e}")
            return []
    
    def store_performance_metrics(self, metrics: Dict):
        """Store performance metrics"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO performance_metrics
                (timestamp, total_trades, winning_trades, losing_trades, win_rate,
                 total_pnl, total_pnl_pct, avg_win, avg_loss, profit_factor,
                 max_drawdown, sharpe_ratio, current_balance)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                datetime.now().isoformat(),
                metrics.get('total_trades', 0),
                metrics.get('winning_trades', 0),
                metrics.get('losing_trades', 0),
                metrics.get('win_rate', 0),
                metrics.get('total_pnl', 0),
                metrics.get('total_pnl_pct', 0),
                metrics.get('avg_win', 0),
                metrics.get('avg_loss', 0),
                metrics.get('profit_factor', 0),
                metrics.get('max_drawdown', 0),
                metrics.get('sharpe_ratio', 0),
                metrics.get('current_balance', 0)
            ))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"Error storing performance metrics: {e}")
    
    def log_system_event(self, level: str, message: str, details: str = None):
        """Log system event"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO system_logs (timestamp, level, message, details)
                VALUES (?, ?, ?, ?)
            ''', (datetime.now().isoformat(), level, message, details))
            
            conn.commit()
            conn.close()
            
        except Exception as e:
            print(f"Error logging system event: {e}")

