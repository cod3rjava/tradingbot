"""ATR Volatility Trend Strategy - Uses EMA and ATR bands for trend following."""
import pandas as pd
import numpy as np
from typing import Dict, Any
import sys
import os

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from strategies.base_strategy import BaseStrategy, SignalType

class ATRTrendStrategy(BaseStrategy):
    """ATR Volatility Trend Strategy."""
    
    def __init__(self):
        super().__init__(
            name="ATR Volatility Trend Strategy",
            description="Buy when price breaks above EMA + k*ATR, sell when breaks below EMA - k*ATR"
        )
    
    def get_default_config(self) -> Dict[str, Any]:
        return {
            "ema_period": 20,
            "atr_period": 14,
            "k": 0.7,
            "min_candles": 50
        }
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        required = ["ema_period", "atr_period", "k", "min_candles"]
        if not all(key in config for key in required):
            return False
        if config["ema_period"] < 1 or config["atr_period"] < 1:
            return False
        if config["min_candles"] < 1:
            return False
        return True
    
    def calculate_atr(self, candles: pd.DataFrame, period: int) -> pd.Series:
        """
        Calculate Average True Range (ATR) using True Range.
        
        TR = max(
            high - low,
            abs(high - prev_close),
            abs(low - prev_close)
        )
        ATR = rolling mean(TR, period)
        """
        high = candles['high']
        low = candles['low']
        close = candles['close']
        
        # Calculate previous close (shifted by 1)
        prev_close = close.shift(1)
        
        # True Range calculation
        tr1 = high - low
        tr2 = abs(high - prev_close)
        tr3 = abs(low - prev_close)
        
        # True Range = max of the three
        true_range = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        
        # ATR = rolling mean of True Range
        atr = true_range.rolling(window=period).mean()
        
        return atr
    
    def calculate_ema(self, prices: pd.Series, period: int) -> pd.Series:
        """Calculate Exponential Moving Average (EMA)."""
        return prices.ewm(span=period, adjust=False).mean()
    
    def generate_historical_signals(self, candles: pd.DataFrame, config: Dict[str, Any]) -> pd.DataFrame:
        """
        Generate historical signals for ALL candles at once (vectorized approach).
        This matches the external reference script logic exactly.
        
        Returns a DataFrame containing:
        timestamp, open, high, low, close, volume,
        ema, atr, upper_band, lower_band,
        signal, position, strategy_ret, equity
        
        Args:
            candles: DataFrame with OHLCV data
            config: Strategy config with ema_period, atr_period, k, min_candles
            
        Returns:
            DataFrame with all calculated indicators and signals
        """
        if not self.validate_config(config):
            raise ValueError("Invalid configuration")
        
        if len(candles) < config["min_candles"]:
            raise ValueError(f"Not enough candles (need {config['min_candles']}, have {len(candles)})")
        
        # Create a copy to avoid modifying original
        df = candles.copy()
        
        # Calculate EMA on close
        ema = self.calculate_ema(df['close'], config["ema_period"])
        df['ema'] = ema
        
        # Calculate ATR
        atr = self.calculate_atr(df, config["atr_period"])
        df['atr'] = atr
        
        # Calculate bands
        k = config["k"]
        df['upper_band'] = df['ema'] + (k * df['atr'])
        df['lower_band'] = df['ema'] - (k * df['atr'])
        
        # Generate signals per row
        # if close > upper → signal = 1
        # elif close < lower → signal = -1
        # else → signal = 0
        df['signal'] = 0
        df.loc[df['close'] > df['upper_band'], 'signal'] = 1
        df.loc[df['close'] < df['lower_band'], 'signal'] = -1
        
        # Position (no lookahead): forward fill signals
        # position = signal.ffill().fillna(0)
        # When signal = 0, we HOLD the previous position (do NOT close)
        # So we replace 0 with NaN, then forward fill, then fill remaining NaN with 0
        df['position'] = df['signal'].replace(0, np.nan).ffill().fillna(0)
        
        # Returns: close.pct_change().fillna(0)
        df['returns'] = df['close'].pct_change().fillna(0)
        
        # Strategy return: position.shift(1) * returns
        # IMPORTANT: shift by 1 to avoid lookahead bias
        df['strategy_ret'] = df['position'].shift(1) * df['returns']
        df['strategy_ret'] = df['strategy_ret'].fillna(0)
        
        # Equity: (1 + strategy_ret).cumprod()
        df['equity'] = (1 + df['strategy_ret']).cumprod()
        
        return df
    
    def generate_signal(self, candles: pd.DataFrame, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate signal for single candle (for compatibility with other strategies).
        This is kept for backward compatibility but ATR strategy should use generate_historical_signals.
        
        Args:
            candles: DataFrame with OHLCV data
            config: Strategy config with ema_period, atr_period, k, min_candles
            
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
        
        # Calculate EMA on close
        ema = self.calculate_ema(candles['close'], config["ema_period"])
        current_ema = ema.iloc[-1]
        
        # Calculate ATR
        atr = self.calculate_atr(candles, config["atr_period"])
        current_atr = atr.iloc[-1]
        
        # Calculate bands
        k = config["k"]
        upper_band = current_ema + (k * current_atr)
        lower_band = current_ema - (k * current_atr)
        
        # Current price
        current_price = candles['close'].iloc[-1]
        
        # Generate signal based on price position relative to bands
        signal: SignalType = "hold"
        confidence = 0.5
        reason = "Price within bands"
        
        # Signal logic: close > upper → long (buy), close < lower → short (sell)
        if current_price > upper_band:
            signal = "buy"  # Long position (signal = 1)
            confidence = 0.8
            reason = f"Price ({current_price:.2f}) above upper band ({upper_band:.2f})"
        
        elif current_price < lower_band:
            signal = "sell"  # Short position (signal = -1)
            confidence = 0.8
            reason = f"Price ({current_price:.2f}) below lower band ({lower_band:.2f})"
        
        else:
            # Price within bands - hold (signal = 0)
            signal = "hold"
            confidence = 0.3
            reason = f"Price ({current_price:.2f}) within bands [{lower_band:.2f}, {upper_band:.2f}]"
        
        return {
            "signal": signal,
            "confidence": confidence,
            "reason": reason,
            "indicators": {
                "ema": float(current_ema),
                "atr": float(current_atr),
                "upper_band": float(upper_band),
                "lower_band": float(lower_band),
                "price": float(current_price)
            }
        }
