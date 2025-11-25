"""Grid Trading Strategy - Place buy/sell orders at regular price intervals."""
import pandas as pd
import numpy as np
from typing import Dict, Any
import sys
import os

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from strategies.base_strategy import BaseStrategy, SignalType

class GridTradingStrategy(BaseStrategy):
    """Grid Trading Strategy."""
    
    def __init__(self):
        super().__init__(
            name="Grid Trading",
            description="Place buy orders below current price and sell orders above at regular intervals"
        )
    
    def get_default_config(self) -> Dict[str, Any]:
        return {
            "grid_spacing": 100,  # Price difference between grid levels
            "num_levels": 5,      # Number of grid levels on each side
            "min_candles": 10
        }
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        required = ["grid_spacing", "num_levels", "min_candles"]
        if not all(key in config for key in required):
            return False
        if config["grid_spacing"] <= 0 or config["num_levels"] < 1:
            return False
        return True
    
    def generate_signal(self, candles: pd.DataFrame, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate signal based on grid trading logic.
        
        Args:
            candles: DataFrame with OHLCV data
            config: Strategy config with grid_spacing, num_levels, min_candles
            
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
        
        current_price = candles['close'].iloc[-1]
        grid_spacing = config["grid_spacing"]
        num_levels = config["num_levels"]
        
        # Calculate grid levels
        buy_levels = [current_price - (i * grid_spacing) for i in range(1, num_levels + 1)]
        sell_levels = [current_price + (i * grid_spacing) for i in range(1, num_levels + 1)]
        
        # Check if price is near a grid level
        signal: SignalType = "hold"
        confidence = 0.5
        reason = "Price not near grid level"
        
        # Check if we should buy (price near lower grid)
        nearest_buy = min(buy_levels, key=lambda x: abs(x - current_price))
        if abs(current_price - nearest_buy) < grid_spacing * 0.1:  # Within 10% of grid spacing
            signal = "buy"
            confidence = 0.7
            reason = f"Price ({current_price:.2f}) near buy grid level ({nearest_buy:.2f})"
        
        # Check if we should sell (price near upper grid)
        nearest_sell = min(sell_levels, key=lambda x: abs(x - current_price))
        if abs(current_price - nearest_sell) < grid_spacing * 0.1:  # Within 10% of grid spacing
            signal = "sell"
            confidence = 0.7
            reason = f"Price ({current_price:.2f}) near sell grid level ({nearest_sell:.2f})"
        
        return {
            "signal": signal,
            "confidence": confidence,
            "reason": reason,
            "indicators": {
                "price": float(current_price),
                "buy_levels": [float(level) for level in buy_levels[:3]],  # Show first 3
                "sell_levels": [float(level) for level in sell_levels[:3]]  # Show first 3
            }
        }

