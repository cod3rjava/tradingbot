"""Bot management routes."""
from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect, Body
from typing import List, Optional
import logging
import asyncio
import sys
import os

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.bot_models import BotCreate, BotResponse, BotStatus
from services.bot_engine import bot_engine

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["bots"])

@router.post("/bots/create", response_model=BotResponse)
async def create_bot(bot: BotCreate):
    """
    Create a new trading bot.
    
    Args:
        bot: Bot creation details
        
    Returns:
        BotResponse with bot details
    """
    try:
        result = bot_engine.create_bot(
            name=bot.name,
            strategy_id=bot.strategy_id,
            symbol=bot.symbol,
            config=bot.config,
            interval=bot.interval
        )
        
        # Start bot if enabled
        if bot.enabled:
            await bot_engine.start_bot(result.bot_id)
            result.status = BotStatus.RUNNING
        
        return result
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error creating bot: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to create bot: {str(e)}")

@router.get("/bots", response_model=List[BotResponse])
async def list_bots():
    """
    List all bots.
    
    Returns:
        List of bots
    """
    try:
        return bot_engine.list_bots()
    except Exception as e:
        logger.error(f"Error listing bots: {e}")
        raise HTTPException(status_code=500, detail=f"Failed to list bots: {str(e)}")

@router.get("/bots/{bot_id}", response_model=BotResponse)
async def get_bot(bot_id: str):
    """
    Get bot by ID.
    
    Args:
        bot_id: Bot ID
        
    Returns:
        Bot details
    """
    bot = bot_engine.get_bot(bot_id)
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    return bot

@router.post("/bots/{bot_id}/start")
async def start_bot(bot_id: str):
    """
    Start a bot.
    
    Args:
        bot_id: Bot ID
        
    Returns:
        Success status
    """
    success = await bot_engine.start_bot(bot_id)
    if not success:
        raise HTTPException(status_code=400, detail="Bot not found or already running")
    return {"success": True, "message": f"Bot {bot_id} started"}

@router.post("/bots/{bot_id}/stop")
async def stop_bot(bot_id: str):
    """
    Stop a bot.
    
    Args:
        bot_id: Bot ID
        
    Returns:
        Success status
    """
    success = await bot_engine.stop_bot(bot_id)
    if not success:
        raise HTTPException(status_code=400, detail="Bot not found or not running")
    return {"success": True, "message": f"Bot {bot_id} stopped"}

@router.get("/bots/{bot_id}/status", response_model=BotResponse)
async def get_bot_status(bot_id: str):
    """
    Get bot status.
    
    Args:
        bot_id: Bot ID
        
    Returns:
        Bot status
    """
    bot = bot_engine.get_bot(bot_id)
    if not bot:
        raise HTTPException(status_code=404, detail="Bot not found")
    return bot

@router.get("/bots/{bot_id}/logs")
async def get_bot_logs(bot_id: str, limit: int = Query(100, ge=1, le=1000)):
    """
    Get bot logs.
    
    Args:
        bot_id: Bot ID
        limit: Maximum number of logs to return
        
    Returns:
        List of log entries
    """
    if bot_id not in bot_engine.bots:
        raise HTTPException(status_code=404, detail="Bot not found")
    
    logs = bot_engine.get_logs(bot_id, limit)
    return {"logs": logs, "count": len(logs)}

@router.websocket("/bots/logs/{bot_id}")
async def bot_logs_stream(websocket: WebSocket, bot_id: str):
    """
    WebSocket endpoint for live bot logs.
    
    Args:
        websocket: WebSocket connection
        bot_id: Bot ID
    """
    await websocket.accept()
    
    if bot_id not in bot_engine.bots:
        await websocket.send_json({"type": "error", "message": "Bot not found"})
        await websocket.close()
        return
    
    logger.info(f"WebSocket connection established for bot {bot_id} logs")
    
    try:
        # Send initial logs
        logs = bot_engine.get_logs(bot_id, 50)
        await websocket.send_json({
            "type": "initial_logs",
            "logs": logs
        })
        
        # Stream new logs
        last_log_count = len(bot_engine.bot_logs.get(bot_id, []))
        
        while True:
            # Check if WebSocket is still connected
            if websocket.client_state.name != 'CONNECTED':
                break
            
            current_logs = bot_engine.bot_logs.get(bot_id, [])
            current_count = len(current_logs)
            
            # Send new logs
            if current_count > last_log_count:
                new_logs = current_logs[last_log_count:]
                for log_entry in new_logs:
                    try:
                        await websocket.send_json({
                            "type": "log",
                            "data": log_entry
                        })
                    except Exception as e:
                        logger.warning(f"Failed to send log: {e}")
                        break
                last_log_count = current_count
            
            await asyncio.sleep(1)  # Check every second
            
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for bot {bot_id}")
    except Exception as e:
        logger.error(f"WebSocket error for bot {bot_id}: {e}")
        try:
            await websocket.send_json({
                "type": "error",
                "message": str(e)
            })
        except:
            pass

@router.delete("/bots/{bot_id}")
async def delete_bot(bot_id: str):
    """
    Delete a bot.
    
    Args:
        bot_id: Bot ID
        
    Returns:
        Success status
    """
    if bot_id not in bot_engine.bots:
        raise HTTPException(status_code=404, detail="Bot not found")
    
    # Stop bot if running
    if bot_engine.bots[bot_id]["status"] == BotStatus.RUNNING:
        await bot_engine.stop_bot(bot_id)
    
    # Remove bot
    del bot_engine.bots[bot_id]
    if bot_id in bot_engine.bot_logs:
        del bot_engine.bot_logs[bot_id]
    if bot_id in bot_engine.bot_pnl:
        del bot_engine.bot_pnl[bot_id]
    
    return {"success": True, "message": f"Bot {bot_id} deleted"}

