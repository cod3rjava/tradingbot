"""Pydantic models for trading operations."""
from pydantic import BaseModel, Field
from typing import Optional, Literal
from datetime import datetime
from enum import Enum

class OrderSide(str, Enum):
    """Order side (buy or sell)."""
    BUY = "BUY"
    SELL = "SELL"

class OrderType(str, Enum):
    """Order type."""
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    STOP_LIMIT = "STOP_LIMIT"

class OrderStatus(str, Enum):
    """Order status."""
    PENDING = "PENDING"
    OPEN = "OPEN"
    FILLED = "FILLED"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"

class OrderCreate(BaseModel):
    """Model for creating a new order."""
    symbol: str = Field(..., description="Trading pair symbol (e.g., BTCUSDT)")
    side: OrderSide = Field(..., description="Order side: BUY or SELL")
    type: OrderType = Field(..., description="Order type: MARKET, LIMIT, etc.")
    quantity: float = Field(..., gt=0, description="Order quantity")
    price: Optional[float] = Field(None, gt=0, description="Limit price (required for LIMIT orders)")
    stop_price: Optional[float] = Field(None, gt=0, description="Stop price (for STOP orders)")

class OrderResponse(BaseModel):
    """Model for order response."""
    order_id: str
    symbol: str
    side: OrderSide
    type: OrderType
    quantity: float
    price: Optional[float]
    stop_price: Optional[float]
    status: OrderStatus
    filled_quantity: float = 0.0
    average_price: Optional[float] = None
    created_at: datetime
    updated_at: datetime

class TradeResponse(BaseModel):
    """Model for trade response."""
    trade_id: str
    order_id: str
    symbol: str
    side: OrderSide
    quantity: float
    price: float
    fee: float = 0.0
    timestamp: datetime

class OrderCancel(BaseModel):
    """Model for canceling an order."""
    order_id: str = Field(..., description="Order ID to cancel")

