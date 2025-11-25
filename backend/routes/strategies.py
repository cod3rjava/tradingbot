"""Strategy routes for testing and listing strategies."""
from fastapi import APIRouter, HTTPException, Query, Body
from typing import Dict, List, Any, Optional
import logging
import sys
import os

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.candle_service import get_candles

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["strategies"])

# Strategy registry - lazy initialization to avoid circular imports
STRATEGIES = {}
_strategies_loaded = False

def _load_strategies():
    """Lazy load strategies to avoid circular import issues."""
    global STRATEGIES, _strategies_loaded
    
    if _strategies_loaded:
        return STRATEGIES
    
    try:
        from strategies.sma_crossover import SMACrossoverStrategy
        from strategies.rsi_mean_reversion import RSIMeanReversionStrategy
        from strategies.grid_trading import GridTradingStrategy
        from strategies.breakout_strategy import BreakoutStrategy
        from strategies.atr_trend import ATRTrendStrategy
        
        STRATEGIES["sma_crossover"] = SMACrossoverStrategy()
        STRATEGIES["rsi_mean_reversion"] = RSIMeanReversionStrategy()
        STRATEGIES["grid_trading"] = GridTradingStrategy()
        STRATEGIES["breakout"] = BreakoutStrategy()
        STRATEGIES["atr_trend"] = ATRTrendStrategy()
        
        _strategies_loaded = True
        logger.info(f"Loaded {len(STRATEGIES)} strategies successfully")
    except Exception as e:
        logger.error(f"Error loading strategies: {e}", exc_info=True)
        _strategies_loaded = True  # Mark as loaded even on error to prevent retry loops
    
    return STRATEGIES

@router.get("/strategies/list")
async def list_strategies():
    """
    List all available strategies.
    
    Returns:
        List of strategy information
    """
    import asyncio
    logger.info("=== list_strategies endpoint called ===")
    
    # Add a small delay to ensure async context is working
    await asyncio.sleep(0.01)
    
    try:
        # Lazy load strategies if not already loaded
        strategies_dict = _load_strategies()
        logger.info(f"STRATEGIES dict has {len(strategies_dict)} items: {list(strategies_dict.keys())}")
        
        # Build strategies list with error handling for each
        strategies = []
        for key, strategy in strategies_dict.items():
            try:
                logger.info(f"Processing strategy: {key}")
                
                # Get strategy attributes safely
                name = getattr(strategy, 'name', 'Unknown')
                description = getattr(strategy, 'description', 'No description')
                
                # Get default config with timeout protection
                try:
                    default_config = strategy.get_default_config()
                    logger.info(f"Got default_config for {key}")
                except Exception as config_error:
                    logger.error(f"Error getting default_config for {key}: {config_error}")
                    default_config = {}
                
                strategies.append({
                    "id": key,
                    "name": name,
                    "description": description,
                    "default_config": default_config
                })
                logger.info(f"Successfully processed strategy: {key}")
            except Exception as e:
                logger.error(f"Error processing strategy {key}: {e}", exc_info=True)
                # Add a basic entry even if processing fails
                strategies.append({
                    "id": key,
                    "name": f"Strategy {key}",
                    "description": "Error loading strategy",
                    "default_config": {}
                })
                continue
        
        logger.info(f"Returning {len(strategies)} strategies")
        result = {"strategies": strategies}
        logger.info("=== Returning result ===")
        return result
    except Exception as e:
        logger.error(f"Error in list_strategies: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to list strategies: {str(e)}")

@router.post("/strategies/test")
async def test_strategy(
    strategy_id: str = Body(..., description="Strategy ID"),
    symbol: str = Body(..., description="Trading pair symbol"),
    config: Dict[str, Any] = Body(..., description="Strategy configuration"),
    interval: str = Body("1h", description="Candle interval"),
    limit: int = Body(100, description="Number of candles")
):
    """
    Test a strategy with given configuration.
    
    Args:
        strategy_id: ID of the strategy to test
        symbol: Trading pair symbol
        config: Strategy configuration
        interval: Candle interval (1m, 5m, 1h, etc.)
        limit: Number of candles to fetch
        
    Returns:
        Strategy test results with signal
    """
    try:
        # Lazy load strategies
        strategies_dict = _load_strategies()
        
        # Get strategy
        if strategy_id not in strategies_dict:
            raise HTTPException(status_code=404, detail=f"Strategy '{strategy_id}' not found")
        
        strategy = strategies_dict[strategy_id]
        
        # Validate config
        if not strategy.validate_config(config):
            raise HTTPException(status_code=400, detail="Invalid strategy configuration")
        
        # Fetch candles
        candles = await get_candles(symbol, interval, limit)
        
        if len(candles) == 0:
            raise HTTPException(status_code=400, detail="No candle data available")
        
        # Generate signal
        result = strategy.generate_signal(candles, config)
        
        return {
            "success": True,
            "strategy": strategy.name,
            "symbol": symbol,
            "signal": result,
            "candle_count": len(candles),
            "last_price": float(candles['close'].iloc[-1])
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error testing strategy: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to test strategy: {str(e)}")

