"""Price fetching service."""
from typing import Dict, Any
import sys
import os

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.binance_client import binance_client
import logging

logger = logging.getLogger(__name__)

async def get_price(symbol: str) -> Dict[str, Any]:
    """
    Fetch current price for a trading symbol.
    
    Args:
        symbol: Trading pair symbol (e.g., 'BTCUSDT')
        
    Returns:
        Dict with price information
    """
    try:
        # Normalize symbol (uppercase, no spaces)
        symbol = symbol.upper().strip()
        
        # Use async method if in papersim mode, otherwise sync
        if binance_client.mode == "papersim":
            result = await binance_client.get_symbol_price_async(symbol)
        else:
            result = binance_client.get_symbol_price(symbol)
        
        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        logger.error(f"Error fetching price for {symbol}: {e}")
        return {
            "success": False,
            "error": str(e),
            "symbol": symbol
        }

