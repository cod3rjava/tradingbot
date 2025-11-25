"""Paper trading engine - simulates trading without real money."""
import uuid
from datetime import datetime
from typing import Dict, List, Optional
import sys
import os

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.models import OrderResponse, TradeResponse, OrderStatus, OrderSide, OrderType
from core.config import config
import logging

logger = logging.getLogger(__name__)

class PaperTradingEngine:
    """Paper trading engine that simulates order execution."""
    
    def __init__(self):
        self.orders: Dict[str, OrderResponse] = {}
        self.trades: List[TradeResponse] = []
        self.balance: Dict[str, float] = {
            "USDT": 10000.0,  # Starting balance
            "BTC": 0.0,
        }
    
    def place_order(
        self,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
        current_market_price: float = 50000.0
    ) -> OrderResponse:
        """
        Place a paper trading order.
        
        Args:
            symbol: Trading pair (e.g., BTCUSDT)
            side: BUY or SELL
            order_type: MARKET, LIMIT, etc.
            quantity: Order quantity
            price: Limit price (for LIMIT orders)
            stop_price: Stop price (for STOP orders)
            current_market_price: Current market price for execution
            
        Returns:
            OrderResponse with order details
        """
        order_id = str(uuid.uuid4())
        now = datetime.now()
        
        # Validate order
        base_asset = symbol.replace("USDT", "").replace("BTC", "")
        quote_asset = "USDT" if "USDT" in symbol else "BTC"
        
        if side == OrderSide.BUY:
            # Check if we have enough USDT
            required_usdt = quantity * (price if price else current_market_price)
            if self.balance.get("USDT", 0) < required_usdt:
                raise ValueError(f"Insufficient balance. Required: {required_usdt} USDT")
        else:  # SELL
            # Check if we have enough base asset
            if self.balance.get(base_asset, 0) < quantity:
                raise ValueError(f"Insufficient balance. Required: {quantity} {base_asset}")
        
        # Create order
        order = OrderResponse(
            order_id=order_id,
            symbol=symbol,
            side=side,
            type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
            status=OrderStatus.PENDING,
            filled_quantity=0.0,
            average_price=None,
            created_at=now,
            updated_at=now,
        )
        
        # Execute order immediately for MARKET orders (paper trading)
        if order_type == OrderType.MARKET:
            order = self._execute_market_order(order, current_market_price)
        elif order_type == OrderType.LIMIT:
            # For LIMIT orders, check if price is favorable
            if side == OrderSide.BUY and price and price >= current_market_price:
                order = self._execute_limit_order(order, current_market_price)
            elif side == OrderSide.SELL and price and price <= current_market_price:
                order = self._execute_limit_order(order, current_market_price)
            else:
                order.status = OrderStatus.OPEN
        else:
            order.status = OrderStatus.OPEN
        
        self.orders[order_id] = order
        return order
    
    def _execute_market_order(self, order: OrderResponse, market_price: float) -> OrderResponse:
        """Execute a market order immediately."""
        order.status = OrderStatus.FILLED
        order.filled_quantity = order.quantity
        order.average_price = market_price
        order.updated_at = datetime.now()
        
        # Update balance
        base_asset = order.symbol.replace("USDT", "").replace("BTC", "")
        
        if order.side == OrderSide.BUY:
            cost = order.quantity * market_price
            self.balance["USDT"] -= cost
            self.balance[base_asset] = self.balance.get(base_asset, 0) + order.quantity
        else:  # SELL
            revenue = order.quantity * market_price
            self.balance[base_asset] = self.balance.get(base_asset, 0) - order.quantity
            self.balance["USDT"] = self.balance.get("USDT", 0) + revenue
        
        # Create trade record
        trade = TradeResponse(
            trade_id=str(uuid.uuid4()),
            order_id=order.order_id,
            symbol=order.symbol,
            side=order.side,
            quantity=order.quantity,
            price=market_price,
            fee=0.0,  # No fees in paper trading
            timestamp=datetime.now(),
        )
        self.trades.append(trade)
        
        logger.info(f"Executed market order {order.order_id}: {order.side} {order.quantity} {order.symbol} @ {market_price}")
        
        # Send trade alert (fire and forget - non-blocking)
        try:
            import asyncio
            from services.alerts_manager import alerts_manager
            
            # Try to get running event loop
            try:
                loop = asyncio.get_running_loop()
                # If loop is running, create task (fire and forget)
                asyncio.create_task(alerts_manager.send_trade_alert(
                    trade_type=order.side.value,
                    symbol=order.symbol,
                    price=market_price,
                    quantity=order.quantity,
                    order_id=order.order_id
                ))
            except RuntimeError:
                # No running loop, alerts will be sent from async context (route handler)
                pass
        except Exception as e:
            logger.debug(f"Could not queue trade alert (will be sent from route): {e}")
        
        return order
    
    def _execute_limit_order(self, order: OrderResponse, market_price: float) -> OrderResponse:
        """Execute a limit order if price is favorable."""
        execution_price = order.price if order.price else market_price
        return self._execute_market_order(order, execution_price)
    
    def get_orders(self, symbol: Optional[str] = None, status: Optional[OrderStatus] = None) -> List[OrderResponse]:
        """Get orders, optionally filtered by symbol and status."""
        orders = list(self.orders.values())
        
        if symbol:
            orders = [o for o in orders if o.symbol == symbol]
        
        if status:
            orders = [o for o in orders if o.status == status]
        
        return sorted(orders, key=lambda x: x.created_at, reverse=True)
    
    def get_trades(self, symbol: Optional[str] = None) -> List[TradeResponse]:
        """Get trades, optionally filtered by symbol."""
        trades = self.trades.copy()
        
        if symbol:
            trades = [t for t in trades if t.symbol == symbol]
        
        return sorted(trades, key=lambda x: x.timestamp, reverse=True)
    
    def cancel_order(self, order_id: str) -> bool:
        """Cancel an order."""
        if order_id not in self.orders:
            return False
        
        order = self.orders[order_id]
        if order.status in [OrderStatus.FILLED, OrderStatus.CANCELLED]:
            return False
        
        order.status = OrderStatus.CANCELLED
        order.updated_at = datetime.now()
        return True
    
    def get_balance(self) -> Dict[str, float]:
        """Get current paper trading balance."""
        return self.balance.copy()

# Global instance
paper_trading_engine = PaperTradingEngine()

