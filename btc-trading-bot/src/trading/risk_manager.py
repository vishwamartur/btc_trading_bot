"""
Risk management module
"""
from datetime import datetime, timedelta
import numpy as np
from typing import Dict, Optional, Tuple


class BTCRiskManager:
    """Manage trading risk and position sizing"""
    
    def __init__(self, config):
        self.config = config
        self.daily_pnl = 0
        self.max_daily_loss = config.MAX_DAILY_LOSS  # This is a percentage (e.g., 0.03 = 3%)
        self.max_position_size = config.MAX_POSITION_SIZE
        self.consecutive_losses = 0
        self.last_reset_date = datetime.now().date()
        self.total_trades = 0
        self.winning_trades = 0
        self.losing_trades = 0
        self.initial_balance = config.INITIAL_BALANCE  # Store initial balance for calculations
        
    def evaluate_signal(self, signal: Dict, current_position: Optional[Dict] = None) -> bool:
        """
        Evaluate if signal meets risk criteria
        
        Args:
            signal: Trading signal to evaluate
            current_position: Current open position if any
            
        Returns:
            True if signal passes risk checks, False otherwise
        """
        # Reset daily counters if new day
        self._reset_daily_counters()

        # Check daily loss limit (convert percentage to dollar amount)
        max_daily_loss_dollars = self.initial_balance * self.max_daily_loss
        if abs(self.daily_pnl) >= max_daily_loss_dollars:
            print(f"❌ Daily loss limit reached: ${self.daily_pnl:.2f} (limit: ${max_daily_loss_dollars:.2f})")
            return False
        
        # Check position size
        if signal.get('position_size', 0) > self.max_position_size:
            print(f"❌ Position size too large: {signal['position_size']:.4f}")
            return False
        
        # Check confidence threshold
        if signal.get('confidence', 0) < self.config.CONFIDENCE_THRESHOLD:
            print(f"❌ Confidence too low: {signal['confidence']:.2%}")
            return False
        
        # Check consecutive losses
        if self.consecutive_losses >= 3:
            print(f"❌ Too many consecutive losses: {self.consecutive_losses}")
            # Reduce position size instead of blocking
            signal['position_size'] *= 0.5
            print(f"   Reducing position size to: {signal['position_size']:.4f}")
        
        # Volatility check
        if not self._check_volatility_limits(signal):
            return False
        
        # Position correlation check
        if not self._check_position_correlation(signal, current_position):
            return False
        
        # Check if we already have a position
        if current_position and signal['signal'] != 'HOLD':
            # Don't open new position if we already have one
            if signal['signal'] in ['BUY', 'SELL']:
                print(f"❌ Already have open position")
                return False
        
        return True
    
    def _check_volatility_limits(self, signal: Dict) -> bool:
        """Check if market volatility is within acceptable limits"""
        market_data = signal.get('market_data', {})
        change_24h = abs(market_data.get('change_24h', 0))
        
        # Maximum acceptable volatility: 20%
        volatility_threshold = 20.0
        
        if change_24h > volatility_threshold:
            print(f"❌ Volatility too high: {change_24h:.2f}% > {volatility_threshold}%")
            return False
        
        return True
    
    def _check_position_correlation(self, signal: Dict, current_position: Optional[Dict]) -> bool:
        """Check for position correlation issues"""
        if not current_position:
            return True
        
        # Don't allow same-direction signals too close together
        if (signal['signal'] == current_position.get('side') and 
            signal['confidence'] < 0.9):
            print(f"❌ Position correlation issue")
            return False
        
        return True
    
    def calculate_position_size(self, signal: Dict, portfolio_value: float) -> float:
        """
        Calculate safe position size
        
        Args:
            signal: Trading signal
            portfolio_value: Current portfolio value
            
        Returns:
            Position size as fraction of portfolio
        """
        base_size = signal.get('position_size', self.max_position_size)
        confidence = signal.get('confidence', 0.5)
        
        # Risk-adjusted position size
        risk_adjusted_size = base_size * confidence
        
        # Reduce size if consecutive losses
        if self.consecutive_losses > 0:
            reduction_factor = 0.9 ** self.consecutive_losses
            risk_adjusted_size *= reduction_factor
        
        # Kelly criterion adjustment (simplified)
        if self.total_trades > 10:
            win_rate = self.winning_trades / self.total_trades
            avg_win = 0.04  # 4% average win (estimate)
            avg_loss = 0.02  # 2% average loss (estimate)
            
            kelly_fraction = (win_rate * avg_win - (1 - win_rate) * avg_loss) / avg_win
            kelly_adjusted_size = min(risk_adjusted_size, kelly_fraction * 0.5)  # Conservative Kelly
            risk_adjusted_size = kelly_adjusted_size
        
        # Final position size
        final_size = min(risk_adjusted_size, self.max_position_size)
        
        return max(0.001, final_size)  # Minimum 0.1% position
    
    def update_pnl(self, pnl: float):
        """
        Update daily P&L tracking
        
        Args:
            pnl: Profit/loss from closed trade
        """
        self.daily_pnl += pnl
        self.total_trades += 1
        
        if pnl < 0:
            self.consecutive_losses += 1
            self.losing_trades += 1
        else:
            self.consecutive_losses = 0
            self.winning_trades += 1
        
        print(f"📊 Daily P&L: {self.daily_pnl:+.4f} | Consecutive Losses: {self.consecutive_losses}")
    
    def _reset_daily_counters(self):
        """Reset daily counters at start of new day"""
        current_date = datetime.now().date()
        if current_date > self.last_reset_date:
            print(f"🔄 Resetting daily counters (Previous P&L: {self.daily_pnl:+.4f})")
            self.daily_pnl = 0
            self.last_reset_date = current_date
    
    def emergency_shutdown_check(self, portfolio_value: float, initial_portfolio_value: float) -> Tuple[bool, Optional[str]]:
        """
        Check if emergency shutdown is needed

        Args:
            portfolio_value: Current portfolio value
            initial_portfolio_value: Initial portfolio value

        Returns:
            Tuple of (should_shutdown, reason)
        """
        total_loss_pct = (initial_portfolio_value - portfolio_value) / initial_portfolio_value

        # Check total portfolio loss (5% emergency stop)
        if total_loss_pct >= self.config.EMERGENCY_STOP_LOSS:
            return True, f"Emergency shutdown: {total_loss_pct:.1%} portfolio loss reached"

        # Check daily loss (convert percentage to dollar amount)
        # Emergency shutdown at 2x daily loss limit (6% = $600 on $10k balance)
        max_daily_loss_dollars = self.initial_balance * self.max_daily_loss * 2
        if abs(self.daily_pnl) > max_daily_loss_dollars:
            daily_loss_pct = abs(self.daily_pnl) / self.initial_balance
            return True, f"Emergency shutdown: Excessive daily loss ${abs(self.daily_pnl):.2f} ({daily_loss_pct:.1%})"

        # Check consecutive losses
        if self.consecutive_losses >= 5:
            return True, f"Emergency shutdown: {self.consecutive_losses} consecutive losses"

        return False, None
    
    def get_risk_metrics(self) -> Dict:
        """Get current risk metrics"""
        win_rate = self.winning_trades / self.total_trades if self.total_trades > 0 else 0
        
        return {
            'daily_pnl': self.daily_pnl,
            'consecutive_losses': self.consecutive_losses,
            'total_trades': self.total_trades,
            'winning_trades': self.winning_trades,
            'losing_trades': self.losing_trades,
            'win_rate': win_rate,
            'daily_loss_limit': self.max_daily_loss,
            'daily_loss_remaining': self.max_daily_loss - abs(self.daily_pnl),
            'max_position_size': self.max_position_size
        }
    
    def adjust_risk_parameters(self, performance_metrics: Dict):
        """
        Dynamically adjust risk parameters based on performance
        
        Args:
            performance_metrics: Recent performance metrics
        """
        win_rate = performance_metrics.get('win_rate', 0.5)
        profit_factor = performance_metrics.get('profit_factor', 1.0)
        
        # Increase position size if performing well
        if win_rate > 0.65 and profit_factor > 1.5:
            self.max_position_size = min(self.max_position_size * 1.1, 0.03)  # Max 3%
            print(f"📈 Increasing max position size to {self.max_position_size:.4f}")
        
        # Decrease position size if performing poorly
        elif win_rate < 0.45 or profit_factor < 1.0:
            self.max_position_size = max(self.max_position_size * 0.9, 0.01)  # Min 1%
            print(f"📉 Decreasing max position size to {self.max_position_size:.4f}")
    
    def calculate_stop_loss_price(self, entry_price: float, side: str, atr: float = None) -> float:
        """
        Calculate dynamic stop loss based on ATR if available
        
        Args:
            entry_price: Entry price
            side: BUY or SELL
            atr: Average True Range (optional)
            
        Returns:
            Stop loss price
        """
        if atr and atr > 0:
            # Use ATR-based stop loss (2x ATR)
            stop_distance = 2 * atr
        else:
            # Use percentage-based stop loss
            stop_distance = entry_price * self.config.STOP_LOSS_PCT
        
        if side == 'BUY':
            return entry_price - stop_distance
        else:  # SELL
            return entry_price + stop_distance
    
    def calculate_take_profit_price(self, entry_price: float, side: str, 
                                    risk_reward_ratio: float = 2.0) -> float:
        """
        Calculate take profit based on risk-reward ratio
        
        Args:
            entry_price: Entry price
            side: BUY or SELL
            risk_reward_ratio: Risk-reward ratio (default 2:1)
            
        Returns:
            Take profit price
        """
        stop_distance = entry_price * self.config.STOP_LOSS_PCT
        profit_distance = stop_distance * risk_reward_ratio
        
        if side == 'BUY':
            return entry_price + profit_distance
        else:  # SELL
            return entry_price - profit_distance

