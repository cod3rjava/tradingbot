"""Balance fetching service."""
from typing import Dict, Any
import sys
import os

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.binance_client import binance_client
from services.paper_trading import paper_trading_engine
import logging

logger = logging.getLogger(__name__)

async def get_balance() -> Dict[str, Any]:
    """
    Fetch account balance.
    
    Returns:
        Dict with balance information
    """
    try:
        if binance_client.mode == "papersim":
            # Use paper trading balance
            balance_dict = paper_trading_engine.get_balance()
            balances = [
                {
                    "asset": asset,
                    "free": str(amount),
                    "locked": "0.00"
                }
                for asset, amount in balance_dict.items()
                if amount > 0
            ]
            result = {
                "mode": "papersim",
                "balances": balances,
                "total_equity": "N/A"
            }
        else:
            result = binance_client.get_account_balance()
        
        return {
            "success": True,
            "data": result
        }
    except Exception as e:
        logger.error(f"Error fetching balance: {e}")
        return {
            "success": False,
            "error": str(e)
        }

