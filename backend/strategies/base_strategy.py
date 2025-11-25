"""Base strategy class for all trading strategies."""
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Literal
import pandas as pd

SignalType = Literal["buy", "sell", "hold"]

class BaseStrategy(ABC):
    """Base class for all trading strategies."""
    
    def __init__(self, name: str, description: str):
        self.name = name
        self.description = description
    
    @abstractmethod
    def generate_signal(self, candles: pd.DataFrame, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate trading signal based on candles and configuration.
        
        Args:
            candles: DataFrame with OHLCV data (columns: open, high, low, close, volume, time)
            config: Strategy-specific configuration dictionary
            
        Returns:
            Dict with:
                - signal: "buy", "sell", or "hold"
                - confidence: float between 0 and 1
                - reason: str explaining the signal
                - indicators: dict with calculated indicators
        """
        pass
    
    @abstractmethod
    def get_default_config(self) -> Dict[str, Any]:
        """Get default configuration for the strategy."""
        pass
    
    @abstractmethod
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """Validate strategy configuration."""
        pass

