"""RSI Mean Reversion Strategy - Buy oversold, sell overbought."""
import pandas as pd
import numpy as np
from typing import Dict, Any
import sys
import os

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from strategies.base_strategy import BaseStrategy, SignalType

class RSIMeanReversionStrategy(BaseStrategy):
    """RSI Mean Reversion Strategy."""
    
    def __init__(self):
        super().__init__(
            name="RSI Mean Reversion",
            description="Buy when RSI is oversold (<30), sell when overbought (>70)"
        )
    
    def get_default_config(self) -> Dict[str, Any]:
        return {
            "period": 14,
            "oversold": 30,
            "overbought": 70,
            "min_candles": 20
        }
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        required = ["period", "oversold", "overbought", "min_candles"]
        if not all(key in config for key in required):
            return False
        if config["oversold"] >= config["overbought"]:
            return False
        if config["oversold"] < 0 or config["overbought"] > 100:
            return False
        return True
    
    def calculate_rsi(self, prices: pd.Series, period: int) -> pd.Series:
        """Calculate RSI indicator."""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
        
        rs = gain / loss
        rsi = 100 - (100 / (1 + rs))
        return rsi
    
    def generate_signal(self, candles: pd.DataFrame, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate signal based on RSI mean reversion.
        
        Args:
            candles: DataFrame with OHLCV data
            config: Strategy config with period, oversold, overbought, min_candles
            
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
        
        # Calculate RSI
        rsi = self.calculate_rsi(candles['close'], config["period"])
        current_rsi = rsi.iloc[-1]
        
        signal: SignalType = "hold"
        confidence = 0.5
        reason = "RSI in neutral zone"
        
        # Oversold: Buy signal
        if current_rsi < config["oversold"]:
            signal = "buy"
            confidence = 0.8
            reason = f"Oversold: RSI ({current_rsi:.2f}) < {config['oversold']}"
        
        # Overbought: Sell signal
        elif current_rsi > config["overbought"]:
            signal = "sell"
            confidence = 0.8
            reason = f"Overbought: RSI ({current_rsi:.2f}) > {config['overbought']}"
        
        # Neutral zone
        else:
            if current_rsi < 50:
                signal = "buy"
                confidence = 0.4
                reason = f"RSI below 50 ({current_rsi:.2f}), potential buy"
            else:
                signal = "sell"
                confidence = 0.4
                reason = f"RSI above 50 ({current_rsi:.2f}), potential sell"
        
        return {
            "signal": signal,
            "confidence": confidence,
            "reason": reason,
            "indicators": {
                "rsi": float(current_rsi),
                "price": float(candles['close'].iloc[-1])
            }
        }

