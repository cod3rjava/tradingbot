"""Backtesting routes."""
from fastapi import APIRouter, HTTPException, Body
from typing import Dict, Any, Optional
import logging
import sys
import os

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from backtesting.backtest_engine import backtest_engine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["backtesting"])

@router.post("/backtest/run")
async def run_backtest(
    strategy_id: str = Body(..., description="Strategy ID to test"),
    symbol: str = Body(..., description="Trading pair symbol"),
    config: Dict[str, Any] = Body(..., description="Strategy configuration"),
    interval: str = Body("1h", description="Candle interval"),
    start_date: Optional[str] = Body(None, description="Start date (ISO format)"),
    end_date: Optional[str] = Body(None, description="End date (ISO format)"),
    initial_capital: float = Body(10000.0, description="Starting capital"),
    use_stored_data: Optional[bool] = Body(True, description="Use stored historical data if available"),
    dataset_id: Optional[str] = Body(None, description="Specific dataset to use (format: SYMBOL_INTERVAL)")
):
    """
    Run a backtest on historical data.
    
    The backtest will fetch real historical data from Binance if MODE=testnet or MODE=live.
    If MODE=papersim, it will use mock data.
    """
    """
    Run a backtest on historical data.
    
    Args:
        strategy_id: Strategy ID to test
        symbol: Trading pair symbol
        config: Strategy configuration
        interval: Candle interval
        start_date: Optional start date
        end_date: Optional end date
        initial_capital: Starting capital
        
    Returns:
        Backtest results with performance metrics
    """
    try:
        result = await backtest_engine.run_backtest(
            strategy_id=strategy_id,
            symbol=symbol,
            config=config,
            interval=interval,
            start_date=start_date,
            end_date=end_date,
            initial_capital=initial_capital,
            use_stored_data=use_stored_data,
            dataset_id=dataset_id
        )
        
        if not result.get("success"):
            raise HTTPException(status_code=400, detail=result.get("error", "Backtest failed"))
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error running backtest: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to run backtest: {str(e)}")

