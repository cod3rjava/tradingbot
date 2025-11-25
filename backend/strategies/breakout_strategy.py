"""Breakout Strategy - Buy when price breaks above resistance, sell when breaks below support."""
import pandas as pd
import numpy as np
from typing import Dict, Any
import sys
import os

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from strategies.base_strategy import BaseStrategy, SignalType

class BreakoutStrategy(BaseStrategy):
    """Breakout Strategy."""
    
    def __init__(self):
        super().__init__(
            name="Breakout Strategy",
            description="Buy when price breaks above resistance, sell when breaks below support"
        )
    
    def get_default_config(self) -> Dict[str, Any]:
        return {
            "lookback_period": 20,  # Period to calculate support/resistance
            "breakout_threshold": 0.02,  # 2% breakout threshold
            "min_candles": 30
        }
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        required = ["lookback_period", "breakout_threshold", "min_candles"]
        if not all(key in config for key in required):
            return False
        if config["lookback_period"] < 1 or config["breakout_threshold"] <= 0:
            return False
        return True
    
    def generate_signal(self, candles: pd.DataFrame, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate signal based on breakout logic.
        
        Args:
            candles: DataFrame with OHLCV data
            config: Strategy config with lookback_period, breakout_threshold, min_candles
            
        Returns:
            Signal dict with signal, confidence, reason, indicators
        """
        if not self.validate_config(config):
            return {
                "signal": "hold",
                "confidence": 0.0,
                "reason": "Invalid configuration",
                "indicators": {}
            }
        
        if len(candles) < config["min_candles"]:
            return {
                "signal": "hold",
                "confidence": 0.0,
                "reason": f"Not enough candles (need {config['min_candles']}, have {len(candles)})",
                "indicators": {}
            }
        
        lookback = config["lookback_period"]
        threshold = config["breakout_threshold"]
        
        # Calculate support (low) and resistance (high) over lookback period
        recent_candles = candles.tail(lookback)
        support = recent_candles['low'].min()
        resistance = recent_candles['high'].max()
        
        current_price = candles['close'].iloc[-1]
        previous_price = candles['close'].iloc[-2] if len(candles) > 1 else current_price
        
        signal: SignalType = "hold"
        confidence = 0.5
        reason = "No breakout detected"
        
        # Bullish breakout: price breaks above resistance
        if previous_price <= resistance and current_price > resistance * (1 + threshold):
            signal = "buy"
            confidence = 0.85
            reason = f"Bullish breakout: Price ({current_price:.2f}) broke above resistance ({resistance:.2f})"
        
        # Bearish breakout: price breaks below support
        elif previous_price >= support and current_price < support * (1 - threshold):
            signal = "sell"
            confidence = 0.85
            reason = f"Bearish breakout: Price ({current_price:.2f}) broke below support ({support:.2f})"
        
        # Near resistance: potential sell
        elif current_price > resistance * 0.98:  # Within 2% of resistance
            signal = "sell"
            confidence = 0.6
            reason = f"Near resistance: Price ({current_price:.2f}) close to resistance ({resistance:.2f})"
        
        # Near support: potential buy
        elif current_price < support * 1.02:  # Within 2% of support
            signal = "buy"
            confidence = 0.6
            reason = f"Near support: Price ({current_price:.2f}) close to support ({support:.2f})"
        
        return {
            "signal": signal,
            "confidence": confidence,
            "reason": reason,
            "indicators": {
                "price": float(current_price),
                "support": float(support),
                "resistance": float(resistance)
            }
        }

