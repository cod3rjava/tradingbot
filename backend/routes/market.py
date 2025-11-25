"""Market data routes."""
from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect, Body
from typing import Optional, Dict, Any
import asyncio
import json
import logging
import sys
import os

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.price_service import get_price
from services.balance_service import get_balance
from services.binance_client import binance_client

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["market"])

@router.get("/candles")
async def get_candles_endpoint(
    symbol: str = Query(..., description="Trading pair symbol (e.g., BTCUSDT)"),
    interval: str = Query("1h", description="Candle interval (1m, 5m, 15m, 1h, 4h, 1d, etc.)"),
    limit: int = Query(100, description="Number of candles to fetch (max 1000 per request)"),
    page: int = Query(1, description="Page number (starts from 1)"),
    page_size: int = Query(20, description="Number of candles per page"),
    start_date: Optional[str] = Query(None, description="Start date (ISO format: YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS)"),
    end_date: Optional[str] = Query(None, description="End date (ISO format: YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS)")
):
    """
    Get historical candle data from Binance with pagination.
    Returns the actual API endpoint and curl command for verification.
    
    Note: Binance Testnet has limited historical data (typically 18-30 days).
    For more historical data, use Binance Live API (MODE=live) or specify date ranges.
    """
    from services.binance_client import binance_client
    from services.candle_service import get_candles
    import pandas as pd
    from datetime import datetime
    
    try:
        # Convert date strings to timestamps if provided
        start_time = None
        end_time = None
        
        if start_date:
            try:
                start_time = int(pd.to_datetime(start_date).timestamp() * 1000)
            except Exception as e:
                return {
                    "success": False,
                    "error": f"Invalid start_date format: {e}. Use ISO format (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS)"
                }
        
        if end_date:
            try:
                end_time = int(pd.to_datetime(end_date).timestamp() * 1000)
            except Exception as e:
                return {
                    "success": False,
                    "error": f"Invalid end_date format: {e}. Use ISO format (YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS)"
                }
        
        # Fetch candles
        limit = min(limit, 1000)  # Binance max is 1000 per request
        all_candles = await get_candles(symbol, interval, limit, start_time, end_time)
        
        # Pagination
        total_candles = len(all_candles)
        total_pages = (total_candles + page_size - 1) // page_size
        page = max(1, min(page, total_pages))  # Ensure page is valid
        
        start_idx = (page - 1) * page_size
        end_idx = start_idx + page_size
        paginated_candles = all_candles.iloc[start_idx:end_idx]
        
        # Convert to list of dicts
        candles_list = []
        for _, row in paginated_candles.iterrows():
            candles_list.append({
                "time": str(row["time"]),
                "open": float(row["open"]),
                "high": float(row["high"]),
                "low": float(row["low"]),
                "close": float(row["close"]),
                "volume": float(row["volume"])
            })
        
        # Determine actual API endpoint being used
        # Get the actual base URL from the Binance client if available
        if binance_client.mode == "testnet":
            # Binance Testnet uses testnet.binance.vision
            base_url = "https://testnet.binance.vision/api/v3/klines"
            api_type = "Binance Testnet API"
        elif binance_client.mode == "live":
            base_url = "https://api.binance.com/api/v3/klines"
            api_type = "Binance Live API"
        else:
            base_url = "N/A (Mock Data)"
            api_type = "Mock Data (Paper Trading)"
        
        # Build the actual API URL with all parameters
        if binance_client.mode != "papersim":
            params = [f"symbol={symbol.upper()}", f"interval={interval}", f"limit={limit}"]
            if start_time:
                params.append(f"startTime={start_time}")
            if end_time:
                params.append(f"endTime={end_time}")
            api_url = f"{base_url}?{'&'.join(params)}"
            # Full curl command - ready to copy and paste
            curl_command = f'curl -X GET "{api_url}"'
        else:
            api_url = "N/A (Mock Data)"
            curl_command = "N/A (Mock Data)"
        
        return {
            "success": True,
            "data_source": api_type,
            "api_info": {
                "endpoint": api_url,
                "curl_command": curl_command,
                "method": "GET",
                "parameters": {
                    "symbol": symbol.upper(),
                    "interval": interval,
                    "limit": limit
                }
            },
            "pagination": {
                "current_page": page,
                "page_size": page_size,
                "total_candles": total_candles,
                "total_pages": total_pages,
                "has_next": page < total_pages,
                "has_prev": page > 1
            },
            "candles": candles_list,
            "period": {
                "start": str(all_candles.iloc[0]["time"]) if len(all_candles) > 0 else None,
                "end": str(all_candles.iloc[-1]["time"]) if len(all_candles) > 0 else None
            }
        }
    except Exception as e:
        import traceback
        return {
            "success": False,
            "error": str(e),
            "traceback": traceback.format_exc()
        }

@router.get("/verify-data-source")
async def verify_data_source():
    """
    Verify that data is being fetched from Binance.
    Returns information about the data source and a sample of fetched data.
    """
    from services.binance_client import binance_client
    from services.candle_service import get_candles
    
    try:
        # Fetch a small sample
        candles = await get_candles("BTCUSDT", "1h", 5)
        
        verification_info = {
            "mode": binance_client.mode,
            "client_initialized": binance_client.client is not None,
            "data_source": "Binance Testnet API" if binance_client.mode == "testnet" else \
                          "Binance Live API" if binance_client.mode == "live" else \
                          "Mock Data (Paper Trading)",
            "candles_fetched": len(candles),
            "sample_data": []
        }
        
        if len(candles) > 0:
            for i in range(min(3, len(candles))):
                row = candles.iloc[i]
                verification_info["sample_data"].append({
                    "time": str(row["time"]),
                    "open": float(row["open"]),
                    "high": float(row["high"]),
                    "low": float(row["low"]),
                    "close": float(row["close"]),
                    "volume": float(row["volume"])
                })
        
        return {
            "success": True,
            "verification": verification_info,
            "message": f"✅ Data is being fetched from {verification_info['data_source']}" if binance_client.mode != "papersim" else "⚠️ Using mock data (papersim mode)"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "message": "❌ Error fetching data"
        }

@router.post("/historical-data/fetch")
async def fetch_historical_data(
    symbol: str = Body(..., description="Trading pair symbol (e.g., BTCUSDT)"),
    interval: str = Body(..., description="Candle interval (1m, 5m, 15m, 1h, 4h, 1d, etc.)"),
    start_date: str = Body(..., description="Start date (ISO format: YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS)"),
    end_date: Optional[str] = Body(None, description="End date (ISO format, optional, defaults to now)"),
    api_key: Optional[str] = Body(None, description="Binance API key (optional, uses config if not provided)"),
    api_secret: Optional[str] = Body(None, description="Binance API secret (optional, uses config if not provided)")
):
    """
    Fetch historical data from Binance Live API and store it locally.
    This data will be used for backtesting instead of fetching from API each time.
    
    Note: This requires Binance Live API keys. The data is stored locally and used
    for backtesting, so no live trading happens during backtests.
    """
    from services.historical_data_fetcher import fetch_historical_data_from_live
    
    try:
        result = fetch_historical_data_from_live(
            symbol=symbol,
            interval=interval,
            start_date=start_date,
            end_date=end_date,
            api_key=api_key,
            api_secret=api_secret
        )
        return result
    except Exception as e:
        logger.error(f"Error fetching historical data: {e}", exc_info=True)
        return {
            "success": False,
            "error": str(e)
        }

@router.get("/historical-data/list")
async def list_historical_datasets():
    """List all stored historical datasets."""
    from services.historical_data_fetcher import list_stored_datasets
    
    try:
        datasets = list_stored_datasets()
        return {
            "success": True,
            "datasets": datasets,
            "count": len(datasets)
        }
    except Exception as e:
        logger.error(f"Error listing datasets: {e}", exc_info=True)
        return {
            "success": False,
            "error": str(e)
        }

@router.get("/historical-data/info")
async def get_historical_data_info(
    symbol: str = Query(..., description="Trading pair symbol"),
    interval: str = Query(..., description="Candle interval"),
    dataset_id: Optional[str] = Query(None, description="Specific dataset ID")
):
    """Get information about stored historical data."""
    from services.historical_data_fetcher import get_stored_data_info, get_stored_data_info_by_id, load_stored_data_by_id, load_stored_data
    
    try:
        if dataset_id:
            info = get_stored_data_info_by_id(dataset_id)
            if info:
                data = load_stored_data_by_id(dataset_id)
                if data is not None:
                    info['actual_candles'] = len(data)
        else:
            info = get_stored_data_info(symbol, interval)
            if info:
                data = load_stored_data(symbol, interval)
                if data is not None:
                    info['actual_candles'] = len(data)
        
        if info:
            return {
                "success": True,
                "info": info
            }
        else:
            return {
                "success": False,
                "message": "No stored data found"
            }
    except Exception as e:
        logger.error(f"Error getting data info: {e}", exc_info=True)
        return {
            "success": False,
            "error": str(e)
        }

@router.get("/price")
async def price_endpoint(symbol: str = Query(..., description="Trading pair symbol (e.g., BTCUSDT)")):
    """
    Get current price for a trading symbol.
    
    Args:
        symbol: Trading pair symbol (e.g., BTCUSDT)
        
    Returns:
        Price information
    """
    result = await get_price(symbol)
    return result

@router.get("/balance")
async def balance_endpoint():
    """
    Get account balance.
    
    Returns:
        Account balance information
    """
    result = await get_balance()
    return result

@router.websocket("/stream")
async def price_stream(websocket: WebSocket):
    """
    WebSocket endpoint for live price streaming.
    
    Query params:
        symbol: Trading pair symbol (default: BTCUSDT)
    """
    await websocket.accept()
    
    # Get symbol from query parameters
    symbol = websocket.query_params.get("symbol", "BTCUSDT")
    logger.info(f"WebSocket connection established for {symbol}")
    
    try:
        while True:
            try:
                # Check if WebSocket is still connected
                if websocket.client_state.name != 'CONNECTED':
                    logger.info(f"WebSocket disconnected for {symbol}, exiting loop")
                    break
                
                # Fetch current price
                price_data = await get_price(symbol)
                
                # Check connection again before sending
                if websocket.client_state.name != 'CONNECTED':
                    logger.info(f"WebSocket disconnected during price fetch for {symbol}")
                    break
                
                if price_data.get("success"):
                    # Send price update
                    try:
                        await websocket.send_json({
                            "type": "price_update",
                            "symbol": symbol,
                            "data": price_data["data"],
                            "timestamp": asyncio.get_event_loop().time()
                        })
                    except Exception as send_error:
                        # Check if it's a connection closed error
                        error_str = str(send_error).lower()
                        if "close" in error_str or "closed" in error_str or "send" in error_str:
                            logger.info(f"WebSocket closed while sending for {symbol}, exiting loop")
                            break
                        logger.warning(f"Failed to send price update for {symbol}: {send_error}")
                        break
                else:
                    # Log error but don't send to avoid connection issues
                    logger.warning(f"Price fetch failed for {symbol}: {price_data.get('error')}")
                
                # Wait 1 second before next update
                await asyncio.sleep(1)
            except Exception as e:
                # Check if it's a connection closed error
                error_str = str(e).lower()
                if "close" in error_str or "closed" in error_str or "send" in error_str:
                    logger.info(f"WebSocket connection issue for {symbol}: {e}, exiting loop")
                    break
                logger.error(f"Error in WebSocket loop for {symbol}: {e}")
                # Wait before retrying
                await asyncio.sleep(1)
            
    except WebSocketDisconnect:
        logger.info(f"WebSocket disconnected for {symbol}")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        try:
            await websocket.send_json({
                "type": "error",
                "message": str(e)
            })
        except:
            pass

