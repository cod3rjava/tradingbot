"""SMA Crossover Strategy - Buy when short SMA crosses above long SMA."""
import pandas as pd
import numpy as np
from typing import Dict, Any
import sys
import os

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from strategies.base_strategy import BaseStrategy, SignalType

class SMACrossoverStrategy(BaseStrategy):
    """Simple Moving Average Crossover Strategy."""
    
    def __init__(self):
        super().__init__(
            name="SMA Crossover",
            description="Buy when short SMA crosses above long SMA, sell when it crosses below"
        )
    
    def get_default_config(self) -> Dict[str, Any]:
        return {
            "short_period": 10,
            "long_period": 30,
            "min_candles": 50
        }
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        required = ["short_period", "long_period", "min_candles"]
        if not all(key in config for key in required):
            return False
        if config["short_period"] >= config["long_period"]:
            return False
        if config["short_period"] < 1 or config["long_period"] < 1:
            return False
        return True
    
    def generate_signal(self, candles: pd.DataFrame, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate signal based on SMA crossover.
        
        Args:
            candles: DataFrame with OHLCV data
            config: Strategy config with short_period, long_period, min_candles
            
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
        
        # Calculate SMAs
        short_period = config["short_period"]
        long_period = config["long_period"]
        
        short_sma = candles['close'].rolling(window=short_period).mean()
        long_sma = candles['close'].rolling(window=long_period).mean()
        
        # Get current and previous values
        current_short = short_sma.iloc[-1]
        current_long = long_sma.iloc[-1]
        prev_short = short_sma.iloc[-2] if len(short_sma) > 1 else current_short
        prev_long = long_sma.iloc[-2] if len(long_sma) > 1 else current_long
        
        # Check for crossover
        signal: SignalType = "hold"
        confidence = 0.5
        reason = "No crossover detected"
        
        # Golden cross: short SMA crosses above long SMA
        if prev_short <= prev_long and current_short > current_long:
            signal = "buy"
            confidence = 0.8
            reason = f"Golden cross: Short SMA ({current_short:.2f}) crossed above Long SMA ({current_long:.2f})"
        
        # Death cross: short SMA crosses below long SMA
        elif prev_short >= prev_long and current_short < current_long:
            signal = "sell"
            confidence = 0.8
            reason = f"Death cross: Short SMA ({current_short:.2f}) crossed below Long SMA ({current_long:.2f})"
        
        # Trend following: both SMAs trending
        elif current_short > current_long:
            signal = "buy"
            confidence = 0.6
            reason = f"Uptrend: Short SMA ({current_short:.2f}) > Long SMA ({current_long:.2f})"
        elif current_short < current_long:
            signal = "sell"
            confidence = 0.6
            reason = f"Downtrend: Short SMA ({current_short:.2f}) < Long SMA ({current_long:.2f})"
        
        return {
            "signal": signal,
            "confidence": confidence,
            "reason": reason,
            "indicators": {
                "short_sma": float(current_short),
                "long_sma": float(current_long),
                "price": float(candles['close'].iloc[-1])
            }
        }

