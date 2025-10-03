"""
Paper trading engine for testing strategies without real money
"""
import asyncio
from datetime import datetime
import pandas as pd
import numpy as np
from typing import Dict, Optional, List


class BTCPaperTrader:
    """Paper trading engine for BTC/USD"""
    
    def __init__(self, initial_balance: float = 10000, storage=None):
        self.balance = initial_balance
        self.initial_balance = initial_balance
        self.btc_balance = 0.0
        self.positions = []
        self.closed_trades = []
        self.current_position = None
        self.storage = storage
        
    def execute_trade(self, decision: Dict) -> Optional[Dict]:
        """
        Execute paper trade based on decision
        
        Args:
            decision: Trading decision from decision engine
            
        Returns:
            Trade result dictionary
        """
        action = decision.get('action')
        
        if action == 'OPEN_POSITION':
            return self.open_position(decision)
        elif action == 'CLOSE_POSITION':
            return self.close_position(decision)
        elif action == 'HOLD':
            return None
        
        return None
    
    def open_position(self, decision: Dict) -> Optional[Dict]:
        """
        Open new paper position
        
        Args:
            decision: Trading decision
            
        Returns:
            Position dictionary
        """
        signal = decision['signal']
        
        if self.current_position:
            print("❌ Cannot open position: Already have active position")
            return None
        
        # Calculate position details
        entry_price = signal['entry_price']
        position_size_pct = signal['position_size']
        position_value = self.balance * position_size_pct
        
        # Check if we have enough balance
        if position_value > self.balance:
            print(f"❌ Insufficient balance: ${self.balance:.2f} < ${position_value:.2f}")
            return None
        
        if signal['signal'] == 'BUY':
            btc_amount = position_value / entry_price
            self.balance -= position_value
            self.btc_balance += btc_amount
        else:  # SELL (short) - for paper trading we simulate shorting
            btc_amount = position_value / entry_price
            # In paper trading, we don't actually need BTC to short
            # We just track the position
        
        position = {
            'id': len(self.positions) + 1,
            'timestamp': datetime.now().isoformat(),
            'side': signal['signal'],
            'entry_price': entry_price,
            'btc_amount': btc_amount,
            'position_value': position_value,
            'stop_loss': signal['stop_loss'],
            'take_profit': signal['take_profit'],
            'confidence': signal['confidence'],
            'reasoning': signal.get('reasoning', ''),
            'status': 'OPEN'
        }
        
        self.current_position = position
        self.positions.append(position)
        
        # Store in database if available
        if self.storage:
            trade_data = {
                'open_timestamp': position['timestamp'],
                'side': position['side'],
                'amount': btc_amount,
                'entry_price': entry_price,
                'stop_loss': signal['stop_loss'],
                'take_profit': signal['take_profit'],
                'status': 'OPEN',
                'confidence': signal['confidence'],
                'signal_id': signal.get('signal_id')
            }
            trade_id = self.storage.store_trade(trade_data)
            position['trade_id'] = trade_id
        
        print(f"\n{'='*60}")
        print(f"📈 PAPER TRADE OPENED")
        print(f"{'='*60}")
        print(f"  Side: {position['side']}")
        print(f"  Amount: {btc_amount:.6f} BTC")
        print(f"  Entry: ${entry_price:,.2f}")
        print(f"  Position Value: ${position_value:,.2f}")
        print(f"  Stop Loss: ${signal['stop_loss']:,.2f}")
        print(f"  Take Profit: ${signal['take_profit']:,.2f}")
        print(f"  Confidence: {signal['confidence']:.2%}")
        print(f"  Remaining Balance: ${self.balance:,.2f}")
        print(f"{'='*60}\n")
        
        return position
    
    def close_position(self, decision: Dict) -> Optional[Dict]:
        """
        Close current paper position
        
        Args:
            decision: Trading decision
            
        Returns:
            Closed trade dictionary
        """
        if not self.current_position:
            print("❌ No position to close")
            return None
        
        signal = decision['signal']
        exit_price = signal['entry_price']
        reason = decision.get('reason', 'MANUAL')
        
        # Calculate P&L
        position = self.current_position
        
        if position['side'] == 'BUY':
            pnl = position['btc_amount'] * (exit_price - position['entry_price'])
            self.balance += (position['btc_amount'] * exit_price)
            self.btc_balance -= position['btc_amount']
        else:  # SELL (short)
            pnl = position['btc_amount'] * (position['entry_price'] - exit_price)
            self.balance += (position['position_value'] + pnl)
        
        pnl_pct = pnl / position['position_value']

        # Calculate duration
        close_time = datetime.now()
        open_time = datetime.fromisoformat(position['timestamp'])
        duration = close_time - open_time

        # Create closed trade record
        closed_trade = {
            'position_id': position['id'],
            'open_time': position['timestamp'],
            'close_time': close_time.isoformat(),
            'side': position['side'],
            'entry_price': position['entry_price'],
            'exit_price': exit_price,
            'btc_amount': position['btc_amount'],
            'pnl': pnl,
            'pnl_pct': pnl_pct,
            'close_reason': reason,
            'duration': str(duration),
            'confidence': position['confidence']
        }
        
        self.closed_trades.append(closed_trade)
        position['status'] = 'CLOSED'
        
        # Update database if available
        if self.storage and position.get('trade_id'):
            update_data = {
                'close_timestamp': closed_trade['close_time'],
                'exit_price': exit_price,
                'pnl': pnl,
                'pnl_pct': pnl_pct,
                'status': 'CLOSED',
                'close_reason': reason
            }
            self.storage.update_trade(position['trade_id'], update_data)
        
        self.current_position = None
        
        print(f"\n{'='*60}")
        print(f"📊 PAPER TRADE CLOSED")
        print(f"{'='*60}")
        print(f"  Side: {position['side']}")
        print(f"  Entry: ${position['entry_price']:,.2f}")
        print(f"  Exit: ${exit_price:,.2f}")
        print(f"  P&L: ${pnl:+,.2f} ({pnl_pct:+.2%})")
        print(f"  Reason: {reason}")
        print(f"  Duration: {closed_trade['duration']}")
        print(f"  New Balance: ${self.balance:,.2f}")
        print(f"  Total Return: {self.get_total_return():.2%}")
        print(f"{'='*60}\n")
        
        return closed_trade
    
    def get_total_return(self) -> float:
        """Calculate total return percentage"""
        current_value = self.get_portfolio_value()
        return (current_value - self.initial_balance) / self.initial_balance
    
    def get_portfolio_value(self, current_btc_price: float = None) -> float:
        """
        Get total portfolio value
        
        Args:
            current_btc_price: Current BTC price for valuation
            
        Returns:
            Total portfolio value in USD
        """
        value = self.balance
        
        if self.btc_balance > 0 and current_btc_price:
            value += self.btc_balance * current_btc_price
        
        return value
    
    def get_performance_stats(self) -> Optional[Dict]:
        """
        Calculate performance statistics
        
        Returns:
            Dictionary with performance metrics
        """
        if not self.closed_trades:
            return None
        
        df = pd.DataFrame(self.closed_trades)
        
        total_return = self.get_total_return()
        total_trades = len(self.closed_trades)
        winning_trades = len(df[df['pnl'] > 0])
        losing_trades = len(df[df['pnl'] < 0])
        win_rate = winning_trades / total_trades if total_trades > 0 else 0
        
        avg_win = df[df['pnl'] > 0]['pnl'].mean() if winning_trades > 0 else 0
        avg_loss = df[df['pnl'] < 0]['pnl'].mean() if losing_trades > 0 else 0
        
        total_wins = df[df['pnl'] > 0]['pnl'].sum() if winning_trades > 0 else 0
        total_losses = abs(df[df['pnl'] < 0]['pnl'].sum()) if losing_trades > 0 else 0
        
        profit_factor = total_wins / total_losses if total_losses > 0 else float('inf')
        
        max_drawdown = self._calculate_max_drawdown()
        sharpe_ratio = self._calculate_sharpe_ratio()
        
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
            'sharpe_ratio': sharpe_ratio,
            'total_pnl': self.balance - self.initial_balance
        }
        
        return stats
    
    def _calculate_max_drawdown(self) -> float:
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
    
    def _calculate_sharpe_ratio(self) -> float:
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

