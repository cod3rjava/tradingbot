"""Pydantic models for bot management."""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, Literal
from datetime import datetime
from enum import Enum

class BotStatus(str, Enum):
    """Bot status."""
    STOPPED = "STOPPED"
    RUNNING = "RUNNING"
    PAUSED = "PAUSED"
    ERROR = "ERROR"

class BotCreate(BaseModel):
    """Model for creating a new bot."""
    name: str = Field(..., description="Bot name")
    strategy_id: str = Field(..., description="Strategy ID to use")
    symbol: str = Field(..., description="Trading pair symbol")
    config: Dict[str, Any] = Field(..., description="Strategy configuration")
    interval: str = Field("1h", description="Candle interval")
    enabled: bool = Field(True, description="Start bot immediately")

class BotResponse(BaseModel):
    """Model for bot response."""
    bot_id: str
    name: str
    strategy_id: str
    strategy_name: str
    symbol: str
    status: BotStatus
    config: Dict[str, Any]
    interval: str
    created_at: datetime
    updated_at: datetime
    pnl: float = 0.0
    total_trades: int = 0
    win_rate: float = 0.0

