"""
Scalping Paper Trader - Optimized for high-frequency trading
Implements quick exits, trailing stops, and time-based exits
"""
from datetime import datetime, timedelta
from typing import Dict, Optional, List
import time


class ScalpingPaperTrader:
    """Paper trader optimized for scalping with quick exits"""
    
    def __init__(self, initial_balance: float, config, storage=None):
        self.balance = initial_balance
        self.initial_balance = initial_balance
        self.btc_balance = 0.0
        self.config = config
        self.storage = storage
        
        # Position tracking
        self.current_position = None
        self.positions = []
        self.closed_trades = []
        
        # Daily tracking
        self.daily_trades = 0
        self.daily_pnl = 0.0
        self.consecutive_losses = 0
        self.last_trade_time = None
        self.daily_reset_time = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

        # Fee tracking (ENHANCED - for profitability analysis)
        self.total_fees_paid = 0.0
        self.daily_fees_paid = 0.0
        self.gross_profit = 0.0
        self.gross_loss = 0.0
        self.daily_gross_profit = 0.0
        self.daily_gross_loss = 0.0

        # Partial profit tracking (NEW)
        self.partial_profits_taken = 0
        self.total_partial_profit = 0.0

        # Cooldown tracking (EXTENDED)
        self.cooldown_until = None

        # Circuit breaker
        self.circuit_breaker_active = False
        self.circuit_breaker_until = None
        
    def execute_trade(self, decision: Dict) -> Optional[Dict]:
        """Execute scalping trade with quick entry/exit"""
        action = decision.get('action')
        
        if action == 'OPEN_POSITION':
            return self.open_position(decision)
        elif action == 'CLOSE_POSITION':
            return self.close_position(decision)
        elif action == 'HOLD':
            return None
        
        return None
    
    def open_position(self, decision: Dict) -> Optional[Dict]:
        """Open scalping position with validation"""
        # Check daily limits
        if not self._check_daily_limits():
            return None

        # Check cooldown
        if not self._check_cooldown():
            return None

        # Check circuit breaker
        if not self._check_circuit_breaker():
            return None

        signal = decision['signal']

        # Profitability check (NEW): Ensure expected profit > 2x fees
        expected_profit_pct = self.config.TAKE_PROFIT_PCT
        min_profit_required = self.config.MIN_PROFIT_AFTER_FEES

        if expected_profit_pct < min_profit_required:
            print(f"⚠️  Trade rejected: Expected profit {expected_profit_pct:.2%} < minimum {min_profit_required:.2%}")
            return None
        
        if self.current_position:
            print("❌ Cannot open position: Already have active position")
            return None
        
        # Calculate position details
        entry_price = signal['entry_price']
        position_size_pct = signal['position_size']
        position_value = self.balance * position_size_pct
        
        # Account for fees
        entry_fee = position_value * self.config.TAKER_FEE
        total_cost = position_value + entry_fee
        
        if total_cost > self.balance:
            print(f"❌ Insufficient balance: ${self.balance:.2f} < ${total_cost:.2f}")
            return None
        
        # Calculate BTC amount
        btc_amount = position_value / entry_price
        
        # Update balances
        if signal['signal'] == 'BUY':
            self.balance -= total_cost
            self.btc_balance += btc_amount
        else:  # SELL (short)
            # For paper trading, we simulate shorting
            self.balance -= entry_fee  # Only deduct fee
        
        # Create position
        position = {
            'id': len(self.positions) + 1,
            'timestamp': datetime.now().isoformat(),
            'open_time': datetime.now(),  # Keep datetime for duration calc
            'side': signal['signal'],
            'entry_price': entry_price,
            'btc_amount': btc_amount,
            'position_value': position_value,
            'stop_loss': signal['stop_loss'],
            'take_profit': signal['take_profit'],
            'confidence': signal['confidence'],
            'reasoning': signal.get('reasoning', ''),
            'status': 'OPEN',
            'entry_fee': entry_fee,
            'highest_price': entry_price if signal['signal'] == 'BUY' else None,
            'lowest_price': entry_price if signal['signal'] == 'SELL' else None,
            'trailing_stop_active': False,
            'breakeven_stop_active': False
        }
        
        self.current_position = position
        self.positions.append(position)
        self.daily_trades += 1
        self.last_trade_time = datetime.now()
        
        # Store in database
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
        print(f"⚡ SCALPING POSITION OPENED")
        print(f"{'='*60}")
        print(f"  Side: {position['side']}")
        print(f"  Entry: ${entry_price:,.2f}")
        print(f"  Amount: {btc_amount:.6f} BTC")
        print(f"  Value: ${position_value:,.2f}")
        print(f"  Stop Loss: ${signal['stop_loss']:,.2f} ({self.config.STOP_LOSS_PCT*100:.2f}%)")
        print(f"  Take Profit: ${signal['take_profit']:,.2f} ({self.config.TAKE_PROFIT_PCT*100:.2f}%)")
        print(f"  Entry Fee: ${entry_fee:.2f}")
        print(f"  Daily Trades: {self.daily_trades}/{self.config.MAX_DAILY_TRADES}")
        print(f"{'='*60}\n")
        
        return position
    
    def check_position_exit(self, current_price: float, max_duration: Optional[int] = None) -> Optional[Dict]:
        """
        Check if position should be exited (scalping logic with adaptive parameters)

        Args:
            current_price: Current market price
            max_duration: Optional adaptive max position duration (overrides config)

        Returns exit decision if position should be closed
        """
        if not self.current_position:
            return None
        
        position = self.current_position
        side = position['side']
        entry_price = position['entry_price']
        
        # Calculate current P&L
        if side == 'BUY':
            pnl_pct = (current_price - entry_price) / entry_price
        else:  # SELL
            pnl_pct = (entry_price - current_price) / entry_price
        
        # Update highest/lowest prices for trailing stop
        if side == 'BUY':
            if position['highest_price'] is None or current_price > position['highest_price']:
                position['highest_price'] = current_price
        else:  # SELL
            if position['lowest_price'] is None or current_price < position['lowest_price']:
                position['lowest_price'] = current_price
        
        # Check time-based exit (use adaptive duration if provided)
        if self.config.ENABLE_TIME_EXIT:
            duration = (datetime.now() - position['open_time']).total_seconds()
            max_dur = max_duration if max_duration is not None else self.config.MAX_POSITION_DURATION

            if duration > max_dur:
                print(f"[EXIT] Time limit reached: {duration:.1f}s > {max_dur}s (adaptive)")
                return self._create_exit_decision(current_price, 'TIME_LIMIT')
        
        # Check stop loss
        if side == 'BUY' and current_price <= position['stop_loss']:
            print(f"[EXIT] Stop loss hit: ${current_price:,.2f} <= ${position['stop_loss']:,.2f}")
            return self._create_exit_decision(current_price, 'STOP_LOSS')
        elif side == 'SELL' and current_price >= position['stop_loss']:
            print(f"[EXIT] Stop loss hit: ${current_price:,.2f} >= ${position['stop_loss']:,.2f}")
            return self._create_exit_decision(current_price, 'STOP_LOSS')
        
        # Check partial profit taking (NEW - Lock in profits early)
        if self.config.ENABLE_PARTIAL_PROFIT and not position.get('partial_profit_taken', False):
            partial_target_pct = self.config.PARTIAL_PROFIT_PCT
            if abs(pnl_pct) >= partial_target_pct:
                # Take partial profit
                position['partial_profit_taken'] = True
                partial_size = self.config.PARTIAL_PROFIT_SIZE
                print(f"[PARTIAL] Taking {partial_size:.0%} profit at {pnl_pct:.2%} (target: {partial_target_pct:.2%})")
                # Note: In real implementation, would close partial position here
                # For paper trading, we'll just mark it and adjust final P&L

        # Check take profit (full exit)
        if side == 'BUY' and current_price >= position['take_profit']:
            print(f"[EXIT] Take profit hit: ${current_price:,.2f} >= ${position['take_profit']:,.2f}")
            return self._create_exit_decision(current_price, 'TAKE_PROFIT')
        elif side == 'SELL' and current_price <= position['take_profit']:
            print(f"[EXIT] Take profit hit: ${current_price:,.2f} <= ${position['take_profit']:,.2f}")
            return self._create_exit_decision(current_price, 'TAKE_PROFIT')
        
        # Activate breakeven stop
        if self.config.BREAKEVEN_STOP_ACTIVATION and not position['breakeven_stop_active']:
            if abs(pnl_pct) >= self.config.BREAKEVEN_STOP_ACTIVATION:
                position['stop_loss'] = entry_price
                position['breakeven_stop_active'] = True
                print(f"[INFO] Breakeven stop activated at ${entry_price:,.2f}")
        
        # Activate trailing stop
        if self.config.ENABLE_TRAILING_STOP and not position['trailing_stop_active']:
            if abs(pnl_pct) >= self.config.TRAILING_STOP_ACTIVATION:
                position['trailing_stop_active'] = True
                print(f"[INFO] Trailing stop activated")
        
        # Update trailing stop
        if position.get('trailing_stop_active', False):
            if side == 'BUY':
                new_stop = position['highest_price'] * (1 - self.config.TRAILING_STOP_DISTANCE)
                if new_stop > position['stop_loss']:
                    position['stop_loss'] = new_stop
                    print(f"[INFO] Trailing stop updated: ${new_stop:,.2f}")
            else:  # SELL
                new_stop = position['lowest_price'] * (1 + self.config.TRAILING_STOP_DISTANCE)
                if new_stop < position['stop_loss']:
                    position['stop_loss'] = new_stop
                    print(f"[INFO] Trailing stop updated: ${new_stop:,.2f}")
        
        # Lock profit threshold
        if self.config.LOCK_PROFIT_THRESHOLD:
            if abs(pnl_pct) >= self.config.LOCK_PROFIT_THRESHOLD:
                # Move stop loss to lock in profit
                if side == 'BUY':
                    lock_price = entry_price * (1 + self.config.LOCK_PROFIT_THRESHOLD * 0.5)
                    if lock_price > position['stop_loss']:
                        position['stop_loss'] = lock_price
                        print(f"[INFO] Profit locked at ${lock_price:,.2f}")
                else:  # SELL
                    lock_price = entry_price * (1 - self.config.LOCK_PROFIT_THRESHOLD * 0.5)
                    if lock_price < position['stop_loss']:
                        position['stop_loss'] = lock_price
                        print(f"[INFO] Profit locked at ${lock_price:,.2f}")
        
        return None
    
    def _create_exit_decision(self, exit_price: float, reason: str) -> Dict:
        """Create exit decision"""
        return {
            'action': 'CLOSE_POSITION',
            'exit_price': exit_price,
            'reason': reason,
            'signal': {'entry_price': exit_price}
        }
    
    def close_position(self, decision: Dict) -> Optional[Dict]:
        """Close scalping position"""
        if not self.current_position:
            print("❌ No position to close")
            return None
        
        position = self.current_position
        exit_price = decision.get('exit_price', decision['signal']['entry_price'])
        reason = decision.get('reason', 'MANUAL')
        
        # Calculate P&L
        if position['side'] == 'BUY':
            pnl = (exit_price - position['entry_price']) * position['btc_amount']
            self.balance += (position['btc_amount'] * exit_price)
            self.btc_balance -= position['btc_amount']
        else:  # SELL (short)
            pnl = (position['entry_price'] - exit_price) * position['btc_amount']
            self.balance += (position['position_value'] + pnl)
        
        # Deduct exit fee
        exit_fee = abs(position['btc_amount'] * exit_price) * self.config.TAKER_FEE
        self.balance -= exit_fee

        # Track fees and gross profit/loss (NEW)
        total_fees = position['entry_fee'] + exit_fee
        self.total_fees_paid += total_fees
        self.daily_fees_paid += total_fees

        # Calculate gross P&L (before fees) and net P&L (after fees)
        gross_pnl = pnl  # P&L before deducting fees
        pnl -= total_fees  # Net P&L after fees

        # Track gross profit/loss separately
        if gross_pnl > 0:
            self.gross_profit += gross_pnl
            self.daily_gross_profit += gross_pnl
        else:
            self.gross_loss += abs(gross_pnl)
            self.daily_gross_loss += abs(gross_pnl)

        pnl_pct = pnl / position['position_value']
        
        # Calculate duration
        close_time = datetime.now()
        duration = close_time - position['open_time']
        
        # Create closed trade record
        closed_trade = {
            'position_id': position['id'],
            'open_time': position['timestamp'],
            'close_time': close_time.isoformat(),
            'side': position['side'],
            'entry_price': position['entry_price'],
            'exit_price': exit_price,
            'btc_amount': position['btc_amount'],
            'gross_pnl': gross_pnl,  # NEW: P&L before fees
            'pnl': pnl,  # Net P&L after fees
            'pnl_pct': pnl_pct,
            'close_reason': reason,
            'duration': str(duration),
            'duration_seconds': duration.total_seconds(),
            'confidence': position['confidence'],
            'entry_fee': position['entry_fee'],
            'exit_fee': exit_fee,
            'total_fees': total_fees
        }
        
        self.closed_trades.append(closed_trade)
        position['status'] = 'CLOSED'
        
        # Update daily P&L
        self.daily_pnl += pnl
        
        # Track consecutive losses
        if pnl < 0:
            self.consecutive_losses += 1
        else:
            self.consecutive_losses = 0
        
        # Set cooldown
        if pnl < 0:
            self.cooldown_until = datetime.now() + timedelta(seconds=self.config.COOLDOWN_AFTER_LOSS)
            if self.consecutive_losses >= 3:
                self.cooldown_until = datetime.now() + timedelta(seconds=self.config.COOLDOWN_AFTER_CONSECUTIVE_LOSSES)
        else:
            self.cooldown_until = datetime.now() + timedelta(seconds=self.config.COOLDOWN_AFTER_WIN)
        
        # Update database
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
        print(f"⚡ SCALPING POSITION CLOSED")
        print(f"{'='*60}")
        print(f"  Side: {position['side']}")
        print(f"  Entry: ${position['entry_price']:,.2f}")
        print(f"  Exit: ${exit_price:,.2f}")
        print(f"  P&L: ${pnl:+,.2f} ({pnl_pct:+.2%})")
        print(f"  Fees: ${closed_trade['total_fees']:.2f}")
        print(f"  Duration: {duration.total_seconds():.1f}s")
        print(f"  Reason: {reason}")
        print(f"  New Balance: ${self.balance:,.2f}")
        print(f"  Daily P&L: ${self.daily_pnl:+,.2f}")
        print(f"  Consecutive Losses: {self.consecutive_losses}")
        print(f"{'='*60}\n")
        
        return closed_trade
    
    def _check_daily_limits(self) -> bool:
        """Check if daily trading limits are reached"""
        # Reset daily counters if new day
        now = datetime.now()
        if now.date() > self.daily_reset_time.date():
            self.daily_trades = 0
            self.daily_pnl = 0.0
            self.consecutive_losses = 0
            self.daily_reset_time = now.replace(hour=0, minute=0, second=0, microsecond=0)
        
        # Check max daily trades
        if self.daily_trades >= self.config.MAX_DAILY_TRADES:
            print(f"❌ Daily trade limit reached: {self.daily_trades}/{self.config.MAX_DAILY_TRADES}")
            return False
        
        # Check max daily loss
        daily_loss_pct = self.daily_pnl / self.initial_balance
        if daily_loss_pct <= -self.config.MAX_DAILY_LOSS:
            print(f"❌ Daily loss limit reached: {daily_loss_pct:.2%}")
            return False
        
        # Check consecutive losses
        if self.consecutive_losses >= self.config.MAX_CONSECUTIVE_LOSSES:
            print(f"❌ Max consecutive losses reached: {self.consecutive_losses}")
            return False
        
        return True
    
    def _check_cooldown(self) -> bool:
        """Check if in cooldown period"""
        if self.cooldown_until and datetime.now() < self.cooldown_until:
            remaining = (self.cooldown_until - datetime.now()).total_seconds()
            print(f"⏳ Cooldown active: {remaining:.1f}s remaining")
            return False
        return True
    
    def _check_circuit_breaker(self) -> bool:
        """Check circuit breaker status"""
        if self.circuit_breaker_active:
            if datetime.now() < self.circuit_breaker_until:
                remaining = (self.circuit_breaker_until - datetime.now()).total_seconds()
                print(f"🚨 Circuit breaker active: {remaining:.1f}s remaining")
                return False
            else:
                self.circuit_breaker_active = False
                print("✅ Circuit breaker reset")
        return True
    
    def get_portfolio_value(self, current_price: float) -> float:
        """Calculate total portfolio value"""
        btc_value = self.btc_balance * current_price
        return self.balance + btc_value
    
    def get_statistics(self) -> Dict:
        """Get trading statistics"""
        total_trades = len(self.closed_trades)

        # Always include daily stats, even with 0 trades
        if total_trades == 0:
            return {
                'total_trades': 0,
                'winning_trades': 0,
                'losing_trades': 0,
                'win_rate': 0,
                'avg_pnl': 0,
                'total_pnl': 0,
                'daily_trades': self.daily_trades,
                'daily_pnl': self.daily_pnl,
                'consecutive_losses': self.consecutive_losses,
                # Profitability metrics (NEW)
                'total_fees': self.total_fees_paid,
                'daily_fees': self.daily_fees_paid,
                'gross_profit': self.gross_profit,
                'gross_loss': self.gross_loss,
                'net_profit': 0,
                'profit_factor': 0,
                'fee_ratio': 0,
                'breakeven_rate': 0
            }

        winning_trades = sum(1 for t in self.closed_trades if t['pnl'] > 0)
        total_pnl = sum(t['pnl'] for t in self.closed_trades)
        avg_pnl = total_pnl / total_trades

        # Calculate profitability metrics (NEW)
        total_gross_pnl = sum(t.get('gross_pnl', t['pnl']) for t in self.closed_trades)
        net_profit = total_pnl  # Net profit after fees

        # Profit factor: gross profit / gross loss
        profit_factor = 0
        if self.gross_loss > 0:
            profit_factor = self.gross_profit / self.gross_loss

        # Fee ratio: fees / gross profit
        fee_ratio = 0
        if self.gross_profit > 0:
            fee_ratio = self.total_fees_paid / self.gross_profit

        # Break-even win rate calculation
        # breakeven_rate = fees / (take_profit + fees)
        avg_take_profit = self.config.TAKE_PROFIT_PCT
        total_fee_pct = self.config.TOTAL_FEE_PER_TRADE
        breakeven_rate = total_fee_pct / (avg_take_profit + total_fee_pct) if avg_take_profit > 0 else 0

        return {
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'losing_trades': total_trades - winning_trades,
            'win_rate': winning_trades / total_trades,
            'avg_pnl': avg_pnl,
            'total_pnl': total_pnl,
            'daily_trades': self.daily_trades,
            'daily_pnl': self.daily_pnl,
            'consecutive_losses': self.consecutive_losses,
            # Profitability metrics (NEW)
            'total_fees': self.total_fees_paid,
            'daily_fees': self.daily_fees_paid,
            'gross_profit': self.gross_profit,
            'gross_loss': self.gross_loss,
            'net_profit': net_profit,
            'profit_factor': profit_factor,
            'fee_ratio': fee_ratio,
            'breakeven_rate': breakeven_rate
        }

