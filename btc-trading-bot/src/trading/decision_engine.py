"""
Decision engine for trading logic
"""
from datetime import datetime, timedelta
import asyncio
from typing import Dict, Optional


class BTCDecisionEngine:
    """Make trading decisions based on signals and risk management"""
    
    def __init__(self, signal_generator, risk_manager, config):
        self.signal_generator = signal_generator
        self.risk_manager = risk_manager
        self.config = config
        self.last_signal_time = None
        self.active_position = None
        
    async def make_trading_decision(self) -> Optional[Dict]:
        """
        Main decision-making logic
        
        Returns:
            Trading decision dictionary or None
        """
        # Check if enough time has passed since last signal
        if self.last_signal_time:
            time_diff = datetime.now() - self.last_signal_time
            if time_diff.total_seconds() < self.config.ANALYSIS_INTERVAL:
                return None
        
        # Generate new signal
        signal = await self.signal_generator.generate_signal()
        self.last_signal_time = datetime.now()
        
        # Check for errors in signal
        if signal.get('error', False):
            print(f"Signal generation error: {signal.get('reasoning', 'Unknown error')}")
            return None
        
        # Apply risk management filters
        risk_approved = self.risk_manager.evaluate_signal(signal, self.active_position)
        
        if not risk_approved:
            print(f"Signal rejected by risk management: {signal['signal']}")
            return None
        
        # Check confidence threshold
        if signal['confidence'] < self.config.CONFIDENCE_THRESHOLD:
            print(f"Signal confidence too low: {signal['confidence']:.2%} < {self.config.CONFIDENCE_THRESHOLD:.2%}")
            return None
        
        # Make decision based on current position
        decision = self._determine_action(signal)
        
        return decision
    
    def _determine_action(self, signal: Dict) -> Optional[Dict]:
        """
        Determine what action to take based on signal and current position
        
        Args:
            signal: Trading signal
            
        Returns:
            Decision dictionary
        """
        current_signal = signal['signal']
        
        # No position - can open new position
        if not self.active_position:
            if current_signal in ['BUY', 'SELL']:
                return {
                    'action': 'OPEN_POSITION',
                    'side': current_signal,
                    'signal': signal,
                    'timestamp': datetime.now()
                }
            else:
                return {
                    'action': 'HOLD',
                    'signal': signal,
                    'timestamp': datetime.now()
                }
        
        # Have position - check if should close or hold
        else:
            position_side = self.active_position['side']
            current_price = signal['entry_price']
            entry_price = self.active_position['entry_price']
            
            # Check stop loss
            if self._check_stop_loss(current_price, position_side):
                return {
                    'action': 'CLOSE_POSITION',
                    'reason': 'STOP_LOSS',
                    'signal': signal,
                    'timestamp': datetime.now()
                }
            
            # Check take profit
            if self._check_take_profit(current_price, position_side):
                return {
                    'action': 'CLOSE_POSITION',
                    'reason': 'TAKE_PROFIT',
                    'signal': signal,
                    'timestamp': datetime.now()
                }
            
            # Check for reversal signal
            if self._check_reversal(current_signal, position_side, signal['confidence']):
                return {
                    'action': 'CLOSE_POSITION',
                    'reason': 'REVERSAL_SIGNAL',
                    'signal': signal,
                    'timestamp': datetime.now()
                }
            
            # Check position age
            if self._check_position_age():
                return {
                    'action': 'CLOSE_POSITION',
                    'reason': 'MAX_HOLD_TIME',
                    'signal': signal,
                    'timestamp': datetime.now()
                }
        
        # Default: hold position or wait
        return {
            'action': 'HOLD',
            'signal': signal,
            'timestamp': datetime.now()
        }
    
    def _check_stop_loss(self, current_price: float, position_side: str) -> bool:
        """Check if stop loss is triggered"""
        if not self.active_position:
            return False
        
        stop_loss = self.active_position.get('stop_loss')
        if not stop_loss:
            return False
        
        if position_side == 'BUY':
            return current_price <= stop_loss
        elif position_side == 'SELL':
            return current_price >= stop_loss
        
        return False
    
    def _check_take_profit(self, current_price: float, position_side: str) -> bool:
        """Check if take profit is triggered"""
        if not self.active_position:
            return False
        
        take_profit = self.active_position.get('take_profit')
        if not take_profit:
            return False
        
        if position_side == 'BUY':
            return current_price >= take_profit
        elif position_side == 'SELL':
            return current_price <= take_profit
        
        return False
    
    def _check_reversal(self, current_signal: str, position_side: str, confidence: float) -> bool:
        """Check for reversal signal"""
        # Only close on strong reversal signals
        if confidence < 0.8:
            return False
        
        if position_side == 'BUY' and current_signal == 'SELL':
            return True
        elif position_side == 'SELL' and current_signal == 'BUY':
            return True
        
        return False
    
    def _check_position_age(self, max_hours: int = 48) -> bool:
        """Check if position has been open too long"""
        if not self.active_position:
            return False
        
        open_time = self.active_position.get('timestamp')
        if not open_time:
            return False
        
        age = datetime.now() - open_time
        return age.total_seconds() > (max_hours * 3600)
    
    def set_active_position(self, position: Optional[Dict]):
        """Set the active position"""
        self.active_position = position
    
    def get_active_position(self) -> Optional[Dict]:
        """Get the active position"""
        return self.active_position
    
    def clear_active_position(self):
        """Clear the active position"""
        self.active_position = None
    
    def update_position_price(self, current_price: float):
        """Update position with current price for P&L calculation"""
        if self.active_position:
            entry_price = self.active_position['entry_price']
            amount = self.active_position.get('amount', 0)
            side = self.active_position['side']
            
            if side == 'BUY':
                unrealized_pnl = amount * (current_price - entry_price)
            else:  # SELL
                unrealized_pnl = amount * (entry_price - current_price)
            
            self.active_position['current_price'] = current_price
            self.active_position['unrealized_pnl'] = unrealized_pnl
            self.active_position['unrealized_pnl_pct'] = unrealized_pnl / (entry_price * amount) if (entry_price * amount) > 0 else 0

