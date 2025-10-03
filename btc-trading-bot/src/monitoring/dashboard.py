"""
Performance monitoring dashboard
"""
import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime, timedelta
from typing import Optional
import numpy as np


class PerformanceDashboard:
    """Monitor and display trading performance"""
    
    def __init__(self, paper_trader):
        self.paper_trader = paper_trader
    
    def generate_report(self):
        """Generate comprehensive performance report"""
        stats = self.paper_trader.get_performance_stats()
        
        if not stats:
            print("\n" + "="*60)
            print("📊 PAPER TRADING PERFORMANCE REPORT")
            print("="*60)
            print("No trades to analyze yet")
            print("="*60 + "\n")
            return
        
        print("\n" + "="*60)
        print("📊 PAPER TRADING PERFORMANCE REPORT")
        print("="*60)
        print(f"Initial Balance:    ${self.paper_trader.initial_balance:>12,.2f}")
        print(f"Current Balance:    ${stats['current_balance']:>12,.2f}")
        print(f"Total P&L:          ${stats['total_pnl']:>12,.2f}")
        print(f"Total Return:       {stats['total_return_pct']:>12.2f}%")
        print("-"*60)
        print(f"Total Trades:       {stats['total_trades']:>12}")
        print(f"Winning Trades:     {stats['winning_trades']:>12}")
        print(f"Losing Trades:      {stats['losing_trades']:>12}")
        print(f"Win Rate:           {stats['win_rate']:>12.1%}")
        print("-"*60)
        
        if stats['winning_trades'] > 0:
            print(f"Average Win:        ${stats['avg_win']:>12.2f}")
        if stats['losing_trades'] > 0:
            print(f"Average Loss:       ${stats['avg_loss']:>12.2f}")
        
        print(f"Profit Factor:      {stats['profit_factor']:>12.2f}")
        print(f"Max Drawdown:       {stats['max_drawdown']:>12.1%}")
        print(f"Sharpe Ratio:       {stats['sharpe_ratio']:>12.2f}")
        print("="*60)
        
        # Performance assessment
        self._print_performance_assessment(stats)
        
        # Recent trades
        self._print_recent_trades()
        
        print()
    
    def _print_performance_assessment(self, stats: dict):
        """Print performance assessment"""
        print("\n📈 PERFORMANCE ASSESSMENT:")
        print("-"*60)
        
        # Win rate assessment
        if stats['win_rate'] >= 0.60:
            print("✅ Win Rate: Excellent (≥60%)")
        elif stats['win_rate'] >= 0.50:
            print("⚠️  Win Rate: Good (50-60%)")
        else:
            print("❌ Win Rate: Needs Improvement (<50%)")
        
        # Profit factor assessment
        if stats['profit_factor'] >= 1.5:
            print("✅ Profit Factor: Excellent (≥1.5)")
        elif stats['profit_factor'] >= 1.0:
            print("⚠️  Profit Factor: Acceptable (1.0-1.5)")
        else:
            print("❌ Profit Factor: Losing Strategy (<1.0)")
        
        # Max drawdown assessment
        if stats['max_drawdown'] <= 0.15:
            print("✅ Max Drawdown: Good (≤15%)")
        elif stats['max_drawdown'] <= 0.25:
            print("⚠️  Max Drawdown: Acceptable (15-25%)")
        else:
            print("❌ Max Drawdown: High Risk (>25%)")
        
        # Sharpe ratio assessment
        if stats['sharpe_ratio'] >= 1.0:
            print("✅ Sharpe Ratio: Good (≥1.0)")
        elif stats['sharpe_ratio'] >= 0.5:
            print("⚠️  Sharpe Ratio: Acceptable (0.5-1.0)")
        else:
            print("❌ Sharpe Ratio: Poor (<0.5)")
        
        print("-"*60)
    
    def _print_recent_trades(self, limit: int = 5):
        """Print recent trades"""
        if not self.paper_trader.closed_trades:
            return
        
        print(f"\n📋 RECENT TRADES (Last {limit}):")
        print("-"*60)
        
        recent_trades = self.paper_trader.closed_trades[-limit:]
        
        for trade in recent_trades:
            pnl_symbol = "🟢" if trade['pnl'] > 0 else "🔴"
            print(f"{pnl_symbol} {trade['close_time'].strftime('%Y-%m-%d %H:%M')} | "
                  f"{trade['side']:4} | "
                  f"${trade['pnl']:+8.2f} ({trade['pnl_pct']:+6.2%}) | "
                  f"{trade['close_reason']}")
        
        print("-"*60)
    
    def plot_performance(self, save_path: Optional[str] = None):
        """
        Plot performance charts
        
        Args:
            save_path: Optional path to save the plot
        """
        if not self.paper_trader.closed_trades:
            print("No trades to plot")
            return
        
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle('BTC Trading Bot Performance', fontsize=16, fontweight='bold')
        
        # Balance over time
        self._plot_balance_curve(ax1)
        
        # P&L histogram
        self._plot_pnl_histogram(ax2)
        
        # Win/Loss ratio
        self._plot_win_loss_ratio(ax3)
        
        # Trade duration
        self._plot_trade_duration(ax4)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            print(f"✅ Performance chart saved to: {save_path}")
        else:
            plt.show()
    
    def _plot_balance_curve(self, ax):
        """Plot balance curve over time"""
        balance_history = [self.paper_trader.initial_balance]
        timestamps = []
        
        if self.paper_trader.closed_trades:
            timestamps = [self.paper_trader.closed_trades[0]['open_time']]
        
        running_balance = self.paper_trader.initial_balance
        for trade in self.paper_trader.closed_trades:
            running_balance += trade['pnl']
            balance_history.append(running_balance)
            timestamps.append(trade['close_time'])
        
        ax.plot(timestamps, balance_history, 'b-', linewidth=2, label='Balance')
        ax.axhline(y=self.paper_trader.initial_balance, color='gray', 
                   linestyle='--', label='Initial Balance')
        ax.set_title('Portfolio Balance Over Time', fontweight='bold')
        ax.set_ylabel('Balance ($)')
        ax.set_xlabel('Date')
        ax.grid(True, alpha=0.3)
        ax.legend()
        
        # Format y-axis as currency
        ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, p: f'${x:,.0f}'))
    
    def _plot_pnl_histogram(self, ax):
        """Plot P&L distribution"""
        pnls = [trade['pnl'] for trade in self.paper_trader.closed_trades]
        
        # Separate wins and losses
        wins = [p for p in pnls if p > 0]
        losses = [p for p in pnls if p < 0]
        
        ax.hist(wins, bins=15, alpha=0.7, color='green', label='Wins', edgecolor='black')
        ax.hist(losses, bins=15, alpha=0.7, color='red', label='Losses', edgecolor='black')
        ax.axvline(x=0, color='black', linestyle='--', linewidth=1)
        ax.set_title('P&L Distribution', fontweight='bold')
        ax.set_xlabel('P&L ($)')
        ax.set_ylabel('Frequency')
        ax.grid(True, alpha=0.3)
        ax.legend()
    
    def _plot_win_loss_ratio(self, ax):
        """Plot win/loss ratio pie chart"""
        stats = self.paper_trader.get_performance_stats()
        
        if not stats:
            return
        
        labels = ['Wins', 'Losses']
        sizes = [stats['winning_trades'], stats['losing_trades']]
        colors = ['#2ecc71', '#e74c3c']
        explode = (0.05, 0)
        
        ax.pie(sizes, explode=explode, labels=labels, colors=colors, 
               autopct='%1.1f%%', startangle=90, textprops={'fontsize': 12})
        ax.set_title(f"Win/Loss Ratio\n(Win Rate: {stats['win_rate']:.1%})", 
                     fontweight='bold')
    
    def _plot_trade_duration(self, ax):
        """Plot trade duration distribution"""
        durations = [trade['duration'].total_seconds() / 3600 
                    for trade in self.paper_trader.closed_trades]  # Convert to hours
        
        ax.hist(durations, bins=20, alpha=0.7, color='purple', edgecolor='black')
        ax.set_title('Trade Duration Distribution', fontweight='bold')
        ax.set_xlabel('Duration (hours)')
        ax.set_ylabel('Frequency')
        ax.grid(True, alpha=0.3)
        
        # Add average line
        avg_duration = np.mean(durations)
        ax.axvline(x=avg_duration, color='red', linestyle='--', 
                   linewidth=2, label=f'Avg: {avg_duration:.1f}h')
        ax.legend()
    
    def print_live_status(self, current_price: float):
        """
        Print live trading status
        
        Args:
            current_price: Current BTC price
        """
        print("\n" + "="*60)
        print("🔴 LIVE STATUS")
        print("="*60)
        print(f"Current BTC Price:  ${current_price:>12,.2f}")
        print(f"Balance (USD):      ${self.paper_trader.balance:>12,.2f}")
        print(f"Balance (BTC):      {self.paper_trader.btc_balance:>12.6f} BTC")
        
        portfolio_value = self.paper_trader.get_portfolio_value(current_price)
        print(f"Portfolio Value:    ${portfolio_value:>12,.2f}")
        print(f"Total Return:       {self.paper_trader.get_total_return():>12.2%}")
        
        if self.paper_trader.current_position:
            pos = self.paper_trader.current_position
            entry_price = pos['entry_price']
            
            if pos['side'] == 'BUY':
                unrealized_pnl = pos['btc_amount'] * (current_price - entry_price)
            else:
                unrealized_pnl = pos['btc_amount'] * (entry_price - current_price)
            
            unrealized_pnl_pct = unrealized_pnl / pos['position_value']
            
            print("-"*60)
            print("📍 ACTIVE POSITION:")
            print(f"  Side:             {pos['side']}")
            print(f"  Entry Price:      ${entry_price:,.2f}")
            print(f"  Current Price:    ${current_price:,.2f}")
            print(f"  Amount:           {pos['btc_amount']:.6f} BTC")
            print(f"  Unrealized P&L:   ${unrealized_pnl:+,.2f} ({unrealized_pnl_pct:+.2%})")
            print(f"  Stop Loss:        ${pos['stop_loss']:,.2f}")
            print(f"  Take Profit:      ${pos['take_profit']:,.2f}")
            print(f"  Duration:         {datetime.now() - pos['timestamp']}")
        else:
            print("-"*60)
            print("📍 No active position")
        
        print("="*60 + "\n")

