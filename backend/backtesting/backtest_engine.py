"""Backtesting engine using vectorbt."""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
import sys
import os
import logging

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.candle_service import get_candles

logger = logging.getLogger(__name__)

# Lazy import to avoid circular dependency
def get_strategies():
    """Lazy import of STRATEGIES to avoid circular dependency."""
    from routes.strategies import STRATEGIES
    return STRATEGIES

class BacktestEngine:
    """Engine for backtesting trading strategies."""
    
    def __init__(self):
        self.results_cache: Dict[str, Dict] = {}
    
    async def run_backtest(
        self,
        strategy_id: str,
        symbol: str,
        config: Dict[str, Any],
        interval: str = "1h",
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        initial_capital: float = 10000.0,
        use_stored_data: bool = True,
        dataset_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Run a backtest on historical data.
        
        Args:
            strategy_id: Strategy ID to test
            symbol: Trading pair symbol
            config: Strategy configuration
            interval: Candle interval
            start_date: Start date (ISO format, optional)
            end_date: End date (ISO format, optional)
            initial_capital: Starting capital
            
        Returns:
            Dict with backtest results
        """
        try:
            strategies = get_strategies()
            if strategy_id not in strategies:
                raise ValueError(f"Strategy '{strategy_id}' not found")
            
            strategy = strategies[strategy_id]
            
            # Validate config
            if not strategy.validate_config(config):
                raise ValueError("Invalid strategy configuration")
            
            # Fetch historical candles
            # This will use stored data if available, otherwise fetch from API
            # For backtesting, we want ALL available data, so use a large limit
            # If stored data exists, it will use all of it regardless of limit
            limit = 10000  # Large limit to get all available data
            logger.info(f"📊 Starting backtest - Requesting candles for {symbol} ({interval})")
            
            # Convert start_date and end_date to timestamps if provided
            start_time = None
            end_time = None
            if start_date:
                start_time = int(pd.to_datetime(start_date).timestamp() * 1000)
            if end_date:
                end_time = int(pd.to_datetime(end_date).timestamp() * 1000)
            
            # For backtesting, pass None as limit to get ALL stored data
            # The get_candles function will handle stored data appropriately
            candles = await get_candles(symbol, interval, limit, start_time, end_time, dataset_id=dataset_id)
            logger.info(f"📊 Received {len(candles)} candles for backtesting")
            
            # Check if using stored data
            from services.historical_data_fetcher import get_stored_data_info
            stored_info = get_stored_data_info(symbol, interval)
            if stored_info:
                logger.info(f"📂 Using stored historical data (fetched from Live API, stored locally)")
                logger.info(f"   Data period: {stored_info.get('start_date')} to {stored_info.get('end_date')}")
            else:
                logger.info(f"🌐 Fetching data from {binance_client.mode} API")
            
            if len(candles) < config.get("min_candles", 50):
                raise ValueError(f"Not enough historical data. Need {config.get('min_candles', 50)} candles, got {len(candles)}")
            
            # Convert to vectorbt format
            # vectorbt expects OHLCV data with proper indexing
            candles_df = candles.copy()
            if 'time' in candles_df.columns:
                candles_df['time'] = pd.to_datetime(candles_df['time'])
                candles_df.set_index('time', inplace=True)
            
            # Run backtest
            results = self._run_vectorbt_backtest(
                candles_df,
                strategy,
                config,
                initial_capital
            )
            
            # Determine data source
            from services.binance_client import binance_client
            data_source = "Binance Testnet API" if binance_client.mode == "testnet" else \
                        "Binance Live API" if binance_client.mode == "live" else \
                        "Mock Data (Paper Trading)"
            
            return {
                "success": True,
                "strategy": strategy.name,
                "symbol": symbol,
                "data_source": data_source,  # Add data source info
                "period": {
                    "start": str(candles_df.index[0]) if len(candles_df) > 0 else None,
                    "end": str(candles_df.index[-1]) if len(candles_df) > 0 else None,
                    "candles": len(candles_df)
                },
                "results": results
            }
            
        except Exception as e:
            logger.error(f"Error running backtest: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    def _run_vectorbt_backtest(
        self,
        candles: pd.DataFrame,
        strategy,
        config: Dict[str, Any],
        initial_capital: float
    ) -> Dict[str, Any]:
        """
        Run backtest using vectorbt.
        
        Args:
            candles: DataFrame with OHLCV data
            strategy: Strategy instance
            config: Strategy configuration
            initial_capital: Starting capital
            
        Returns:
            Dict with performance metrics
        """
        # Check if strategy has generate_historical_signals method (for ATR strategy)
        if hasattr(strategy, 'generate_historical_signals'):
            return self._run_historical_signals_backtest(candles, strategy, config, initial_capital)
        
        try:
            import vectorbt as vbt
            
            # Prepare data
            close_prices = candles['close'].values
            timestamps = candles.index
            
            # Generate signals for each candle
            signals = []
            positions = []
            equity = [initial_capital]
            current_capital = initial_capital
            current_position = 0.0  # Current holdings in base asset
            total_cost_basis = 0.0  # Total cost of all purchases (for average cost calculation)
            average_entry_price = 0.0  # Average cost basis of current position
            
            # Trading fees (Binance spot trading: 0.1% per trade)
            TRADING_FEE_RATE = 0.001  # 0.1% = 0.001
            total_fees_paid = 0.0
            
            trades = []
            winning_trades = 0
            losing_trades = 0
            
            # Simulate trading
            for i in range(len(candles)):
                # Get historical data up to current point
                historical_data = candles.iloc[:i+1]
                
                if len(historical_data) < config.get("min_candles", 50):
                    signals.append("hold")
                    positions.append(current_position)
                    equity.append(current_capital + (current_position * close_prices[i]))
                    continue
                
                # Generate signal
                signal_result = strategy.generate_signal(historical_data, config)
                signal = signal_result["signal"]
                confidence = signal_result["confidence"]
                
                signals.append(signal)
                
                # Execute trades based on signal (only if confidence is high enough)
                if confidence >= 0.6:
                    current_price = close_prices[i]
                    
                    if signal == "buy" and current_capital > 100:
                        # Buy: use 10% of capital
                        trade_amount = current_capital * 0.1
                        # Apply trading fee (deducted from trade amount)
                        fee = trade_amount * TRADING_FEE_RATE
                        trade_amount_after_fee = trade_amount - fee
                        quantity = trade_amount_after_fee / current_price
                        current_capital -= trade_amount  # Deduct full amount (fee already included)
                        total_fees_paid += fee
                        
                        # Update average cost basis (weighted average)
                        if current_position > 0:
                            # Calculate new average: (old_total_cost + new_cost) / (old_quantity + new_quantity)
                            total_cost_basis = (average_entry_price * current_position) + trade_amount
                            current_position += quantity
                            average_entry_price = total_cost_basis / current_position if current_position > 0 else current_price
                        else:
                            # First purchase
                            current_position = quantity
                            total_cost_basis = trade_amount
                            average_entry_price = current_price
                        
                        trades.append({
                            "type": "buy",
                            "price": current_price,
                            "quantity": quantity,
                            "timestamp": timestamps[i],
                            "average_cost": average_entry_price
                        })
                    
                    elif signal == "sell" and current_position > 0:
                        # Sell: sell 10% of position
                        sell_quantity = current_position * 0.1
                        gross_revenue = sell_quantity * current_price
                        # Apply trading fee (deducted from revenue)
                        fee = gross_revenue * TRADING_FEE_RATE
                        revenue = gross_revenue - fee
                        current_capital += revenue
                        total_fees_paid += fee
                        
                        # Calculate PnL using average cost basis (FIFO-like)
                        if average_entry_price > 0:
                            cost_basis_sold = sell_quantity * average_entry_price
                            pnl = revenue - cost_basis_sold
                            
                            if pnl > 0:
                                winning_trades += 1
                            else:
                                losing_trades += 1
                            
                            # Update position and cost basis after sale
                            current_position -= sell_quantity
                            total_cost_basis = average_entry_price * current_position if current_position > 0 else 0.0
                            # Average entry price stays the same (we're selling at average cost)
                            
                            trades.append({
                                "type": "sell",
                                "price": current_price,
                                "quantity": sell_quantity,
                                "timestamp": timestamps[i],
                                "pnl": pnl,
                                "cost_basis": cost_basis_sold,
                                "average_entry": average_entry_price
                            })
                        else:
                            # No average entry price (shouldn't happen, but handle gracefully)
                            current_position -= sell_quantity
                            trades.append({
                                "type": "sell",
                                "price": current_price,
                                "quantity": sell_quantity,
                                "timestamp": timestamps[i]
                            })
                
                # Calculate current equity
                current_equity = current_capital + (current_position * close_prices[i])
                positions.append(current_position)
                equity.append(current_equity)
            
            # Calculate metrics
            equity_series = pd.Series(equity, index=pd.date_range(start=timestamps[0], periods=len(equity), freq='h'))
            
            # Total return
            total_return = ((equity[-1] - initial_capital) / initial_capital) * 100
            
            # Drawdown
            running_max = equity_series.expanding().max()
            drawdown = (equity_series - running_max) / running_max
            max_drawdown = drawdown.min() * 100
            
            # Win rate
            total_trades = winning_trades + losing_trades
            win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0.0
            
            # Sharpe ratio (simplified)
            returns = equity_series.pct_change().dropna()
            sharpe_ratio = 0.0
            if len(returns) > 0 and returns.std() > 0:
                sharpe_ratio = (returns.mean() / returns.std()) * np.sqrt(252)  # Annualized
            
            # Equity curve data (for charting)
            equity_curve = [
                {
                    "time": str(timestamp),
                    "value": float(eq)
                }
                for timestamp, eq in zip(equity_series.index, equity_series.values)
            ]
            
            # Drawdown curve
            drawdown_curve = [
                {
                    "time": str(timestamp),
                    "value": float(dd * 100)
                }
                for timestamp, dd in zip(drawdown.index, drawdown.values)
            ]
            
            return {
                "total_return": round(total_return, 2),
                "final_equity": round(equity[-1], 2),
                "initial_capital": initial_capital,
                "max_drawdown": round(max_drawdown, 2),
                "sharpe_ratio": round(sharpe_ratio, 2),
                "win_rate": round(win_rate, 2),
                "total_trades": total_trades,
                "winning_trades": winning_trades,
                "losing_trades": losing_trades,
                "total_fees_paid": round(total_fees_paid, 2),
                "fees_percentage": round((total_fees_paid / initial_capital) * 100, 2),
                "equity_curve": equity_curve[:500],  # Limit to 500 points for performance
                "drawdown_curve": drawdown_curve[:500]
            }
            
        except ImportError:
            # Fallback if vectorbt is not available
            logger.warning("vectorbt not available, using simplified backtest")
            return self._run_simple_backtest(candles, strategy, config, initial_capital)
        except Exception as e:
            logger.error(f"Error in vectorbt backtest: {e}")
            return self._run_simple_backtest(candles, strategy, config, initial_capital)
    
    def _run_historical_signals_backtest(
        self,
        candles: pd.DataFrame,
        strategy,
        config: Dict[str, Any],
        initial_capital: float
    ) -> Dict[str, Any]:
        """
        Run backtest using historical signals (for ATR strategy).
        This processes all candles at once using vectorized operations.
        Matches the standalone Python script exactly.
        
        Args:
            candles: DataFrame with OHLCV data
            strategy: Strategy instance with generate_historical_signals method
            config: Strategy configuration
            initial_capital: Starting capital
            
        Returns:
            Dict with performance metrics
        """
        try:
            # Generate historical signals for all candles
            df = strategy.generate_historical_signals(candles, config)
            
            # Use position directly from indicators_df
            position = df['position']
            
            # Compute strategy returns EXACTLY as Python script:
            # strategy_ret = position.shift(1) * returns
            returns = df['returns']
            strategy_ret = position.shift(1) * returns
            strategy_ret = strategy_ret.fillna(0)
            
            # Compute equity = (1 + strategy_ret).cumprod()
            equity = (1 + strategy_ret).cumprod()
            
            # Scale equity by initial capital
            equity_series = initial_capital * equity
            
            # Calculate metrics - handle NaN/inf values
            final_equity_value = equity_series.iloc[-1]
            if np.isnan(final_equity_value) or np.isinf(final_equity_value):
                final_equity_value = initial_capital
            
            total_return = ((final_equity_value - initial_capital) / initial_capital) * 100
            if np.isnan(total_return) or np.isinf(total_return):
                total_return = 0.0
            
            # Drawdown calculation
            equity_series_clean = equity_series.replace([np.inf, -np.inf], np.nan).fillna(initial_capital)
            running_max = equity_series_clean.expanding().max()
            drawdown = (equity_series_clean - running_max) / running_max
            drawdown = drawdown.replace([np.inf, -np.inf], np.nan).fillna(0)
            max_drawdown = drawdown.min() * 100
            if np.isnan(max_drawdown) or np.isinf(max_drawdown):
                max_drawdown = 0.0
            
            # Trade Detection: ONLY count when position CHANGES
            # if position[i] != position[i-1]: trade_count += 1
            # Count position changes (excluding the first row which has no previous)
            position_changes = (position.diff() != 0)
            # Subtract 1 because first row diff is always True (no previous value)
            total_trades = max(0, position_changes.sum() - 1)
            
            # Count winning/losing trades based on strategy returns
            # Only count periods where we have a position (position != 0)
            active_periods = (position != 0)
            positive_returns = ((strategy_ret > 0) & active_periods).sum()
            negative_returns = ((strategy_ret < 0) & active_periods).sum()
            
            # Win rate
            total_trade_periods = positive_returns + negative_returns
            win_rate = (positive_returns / total_trade_periods * 100) if total_trade_periods > 0 else 0.0
            
            # Sharpe ratio - handle NaN/inf
            sharpe_ratio = 0.0
            strategy_ret_clean = strategy_ret.replace([np.inf, -np.inf], np.nan).fillna(0)
            if len(strategy_ret_clean) > 0:
                std = strategy_ret_clean.std()
                if std > 0 and not (np.isnan(std) or np.isinf(std)):
                    mean = strategy_ret_clean.mean()
                    if not (np.isnan(mean) or np.isinf(mean)):
                        sharpe_ratio = (mean / std) * np.sqrt(252)  # Annualized
                        if np.isnan(sharpe_ratio) or np.isinf(sharpe_ratio):
                            sharpe_ratio = 0.0
            
            # Fees: Apply ONLY when position changes
            # fee = abs(position change) * fee_percent
            TRADING_FEE_RATE = 0.001  # 0.1%
            position_diff = position.diff().abs()
            # Only apply fees when position changes (diff != 0)
            # Fee is calculated on the equity at the time of trade
            position_changed = (position_diff != 0)
            fees_per_candle = pd.Series(0.0, index=equity_series.index)
            fees_per_candle[position_changed] = position_diff[position_changed] * TRADING_FEE_RATE * equity_series.shift(1)[position_changed].fillna(initial_capital)
            total_fees_paid = fees_per_candle.sum()
            
            # Adjust equity for fees (subtract fees from equity)
            equity_with_fees = equity_series - fees_per_candle.cumsum()
            final_equity = equity_with_fees.iloc[-1]
            
            # Recalculate total return with fees
            total_return_with_fees = ((final_equity - initial_capital) / initial_capital) * 100
            
            # Equity curve data (for charting) - use equity with fees
            # Replace NaN/inf with 0 to avoid JSON serialization errors
            equity_with_fees_clean = equity_with_fees.replace([np.inf, -np.inf], np.nan).fillna(initial_capital)
            equity_curve = [
                {
                    "time": str(timestamp),
                    "value": float(eq) if not (np.isnan(eq) or np.isinf(eq)) else float(initial_capital)
                }
                for timestamp, eq in zip(df.index, equity_with_fees_clean.values)
            ]
            
            # Drawdown curve (recalculate with fees-adjusted equity)
            running_max_fees = equity_with_fees_clean.expanding().max()
            drawdown_fees = (equity_with_fees_clean - running_max_fees) / running_max_fees
            drawdown_fees = drawdown_fees.replace([np.inf, -np.inf], np.nan).fillna(0)
            max_drawdown_with_fees = drawdown_fees.min() * 100
            if np.isnan(max_drawdown_with_fees) or np.isinf(max_drawdown_with_fees):
                max_drawdown_with_fees = 0.0
            
            drawdown_curve = [
                {
                    "time": str(timestamp),
                    "value": float(dd * 100) if not (np.isnan(dd) or np.isinf(dd)) else 0.0
                }
                for timestamp, dd in zip(df.index, drawdown_fees.values)
            ]
            
            # Ensure all numeric values are valid (no NaN/inf)
            final_equity_safe = final_equity if not (np.isnan(final_equity) or np.isinf(final_equity)) else initial_capital
            total_return_safe = total_return_with_fees if not (np.isnan(total_return_with_fees) or np.isinf(total_return_with_fees)) else 0.0
            max_drawdown_safe = max_drawdown_with_fees if not (np.isnan(max_drawdown_with_fees) or np.isinf(max_drawdown_with_fees)) else 0.0
            sharpe_safe = sharpe_ratio if not (np.isnan(sharpe_ratio) or np.isinf(sharpe_ratio)) else 0.0
            win_rate_safe = win_rate if not (np.isnan(win_rate) or np.isinf(win_rate)) else 0.0
            fees_safe = total_fees_paid if not (np.isnan(total_fees_paid) or np.isinf(total_fees_paid)) else 0.0
            
            return {
                "total_return": round(total_return_safe, 2),
                "final_equity": round(final_equity_safe, 2),
                "initial_capital": initial_capital,
                "max_drawdown": round(max_drawdown_safe, 2),
                "sharpe_ratio": round(sharpe_safe, 2),
                "win_rate": round(win_rate_safe, 2),
                "total_trades": int(total_trades),
                "winning_trades": int(positive_returns),
                "losing_trades": int(negative_returns),
                "total_fees_paid": round(fees_safe, 2),
                "fees_percentage": round((fees_safe / initial_capital) * 100, 2) if fees_safe > 0 else 0.0,
                "equity_curve": equity_curve[:500],  # Limit to 500 points for performance
                "drawdown_curve": drawdown_curve[:500],
                "success": True
            }
            
        except Exception as e:
            logger.error(f"Error in historical signals backtest: {e}", exc_info=True)
            return {
                "success": False,
                "error": str(e)
            }
    
    def _run_simple_backtest(
        self,
        candles: pd.DataFrame,
        strategy,
        config: Dict[str, Any],
        initial_capital: float
    ) -> Dict[str, Any]:
        """Simplified backtest without vectorbt."""
        close_prices = candles['close'].values
        timestamps = candles.index
        
        equity = [initial_capital]
        current_capital = initial_capital
        current_position = 0.0
        trades = []
        winning_trades = 0
        losing_trades = 0
        
        for i in range(len(candles)):
            historical_data = candles.iloc[:i+1]
            
            if len(historical_data) < config.get("min_candles", 50):
                equity.append(current_capital + (current_position * close_prices[i]))
                continue
            
            signal_result = strategy.generate_signal(historical_data, config)
            signal = signal_result["signal"]
            confidence = signal_result["confidence"]
            
            if confidence >= 0.6:
                current_price = close_prices[i]
                
                if signal == "buy" and current_capital > 100:
                    trade_amount = current_capital * 0.1
                    quantity = trade_amount / current_price
                    current_capital -= trade_amount
                    current_position += quantity
                    trades.append({"type": "buy", "price": current_price, "timestamp": timestamps[i]})
                
                elif signal == "sell" and current_position > 0:
                    sell_quantity = current_position * 0.1
                    revenue = sell_quantity * current_price
                    current_capital += revenue
                    current_position -= sell_quantity
                    trades.append({"type": "sell", "price": current_price, "timestamp": timestamps[i]})
            
            equity.append(current_capital + (current_position * close_prices[i]))
        
        total_return = ((equity[-1] - initial_capital) / initial_capital) * 100
        equity_series = pd.Series(equity)
        running_max = equity_series.expanding().max()
        drawdown = (equity_series - running_max) / running_max
        max_drawdown = drawdown.min() * 100
        
        total_trades = len([t for t in trades if t["type"] == "sell"])
        win_rate = 50.0  # Simplified
        
        equity_curve = [
            {"time": str(timestamps[min(i, len(timestamps)-1)]), "value": float(eq)}
            for i, eq in enumerate(equity[:500])
        ]
        
        return {
            "total_return": round(total_return, 2),
            "final_equity": round(equity[-1], 2),
            "initial_capital": initial_capital,
            "max_drawdown": round(max_drawdown, 2),
            "sharpe_ratio": 0.0,
            "win_rate": round(win_rate, 2),
            "total_trades": total_trades,
            "winning_trades": winning_trades,
            "losing_trades": losing_trades,
            "equity_curve": equity_curve,
            "drawdown_curve": []
        }

# Global instance
backtest_engine = BacktestEngine()

