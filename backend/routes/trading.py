"""Trading routes for order placement and management."""
from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
import logging
import sys
import os

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import OrderCreate, OrderResponse, TradeResponse, OrderStatus, OrderSide
from services.paper_trading import paper_trading_engine
from services.binance_client import binance_client
from services.price_service import get_price

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["trading"])

@router.post("/order/place", response_model=OrderResponse)
async def place_order(order: OrderCreate):
    """
    Place a new order.
    
    Args:
        order: Order creation details
        
    Returns:
        OrderResponse with order details
    """
    try:
        # Get current market price
        price_data = await get_price(order.symbol)
        if not price_data.get("success"):
            raise HTTPException(status_code=400, detail=f"Failed to get price for {order.symbol}")
        
        current_price = float(price_data["data"]["price"])
        
        # Validate LIMIT order has price
        if order.type.value == "LIMIT" and not order.price:
            raise HTTPException(status_code=400, detail="LIMIT orders require a price")
        
        # Place order based on mode
        if binance_client.mode == "papersim":
            # Paper trading
            result = paper_trading_engine.place_order(
                symbol=order.symbol,
                side=order.side,
                order_type=order.type,
                quantity=order.quantity,
                price=order.price,
                stop_price=order.stop_price,
                current_market_price=current_price
            )
        else:
            # Real trading (testnet or live) - would use Binance API
            raise HTTPException(status_code=501, detail="Real trading not yet implemented. Use papersim mode.")
        
        logger.info(f"Order placed: {result.order_id} - {result.side} {result.quantity} {result.symbol}")
        
        # Send trade alert if order was executed
        if result.status.value == "FILLED":
            try:
                from services.alerts_manager import alerts_manager
                await alerts_manager.send_trade_alert(
                    trade_type=result.side.value,
                    symbol=result.symbol,
                    price=result.average_price or current_price,
                    quantity=result.filled_quantity,
                    order_id=result.order_id
                )
            except Exception as e:
                logger.error(f"Error sending trade alert: {e}")
        
        return result
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error placing order: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to place order: {str(e)}")

@router.get("/orders", response_model=List[OrderResponse])
async def get_orders(
    symbol: Optional[str] = Query(None, description="Filter by symbol"),
    status: Optional[OrderStatus] = Query(None, description="Filter by status")
):
    """
    Get list of orders.
    
    Args:
        symbol: Optional symbol filter
        status: Optional status filter
        
    Returns:
        List of orders
    """
    try:
        if binance_client.mode == "papersim":
            orders = paper_trading_engine.get_orders(symbol=symbol, status=status)
        else:
            # Real trading - would fetch from Binance
            raise HTTPException(status_code=501, detail="Real trading not yet implemented. Use papersim mode.")
        
        return orders
    except Exception as e:
        logger.error(f"Error fetching orders: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch orders: {str(e)}")

@router.get("/trades", response_model=List[TradeResponse])
async def get_trades(
    symbol: Optional[str] = Query(None, description="Filter by symbol")
):
    """
    Get list of executed trades.
    
    Args:
        symbol: Optional symbol filter
        
    Returns:
        List of trades
    """
    try:
        if binance_client.mode == "papersim":
            trades = paper_trading_engine.get_trades(symbol=symbol)
        else:
            # Real trading - would fetch from Binance
            raise HTTPException(status_code=501, detail="Real trading not yet implemented. Use papersim mode.")
        
        return trades
    except Exception as e:
        logger.error(f"Error fetching trades: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to fetch trades: {str(e)}")

@router.post("/order/cancel")
async def cancel_order(order_id: str = Query(..., description="Order ID to cancel")):
    """
    Cancel an order.
    
    Args:
        order_id: Order ID to cancel
        
    Returns:
        Success status
    """
    try:
        if binance_client.mode == "papersim":
            success = paper_trading_engine.cancel_order(order_id)
            if not success:
                raise HTTPException(status_code=404, detail="Order not found or cannot be cancelled")
        else:
            raise HTTPException(status_code=501, detail="Real trading not yet implemented. Use papersim mode.")
        
        return {"success": True, "message": f"Order {order_id} cancelled"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error cancelling order: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to cancel order: {str(e)}")

