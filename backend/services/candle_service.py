"""Candle data fetching service."""
from typing import Dict, List, Any, Optional
import pandas as pd
import sys
import os

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.binance_client import binance_client
from services.historical_data_fetcher import load_stored_data, get_stored_data_info
import logging

logger = logging.getLogger(__name__)

async def get_candles(
    symbol: str,
    interval: str = "1h",
    limit: int = 100,
    start_time: Optional[int] = None,
    end_time: Optional[int] = None,
    dataset_id: Optional[str] = None
) -> pd.DataFrame:
    """
    Fetch historical candle data from Binance.
    
    Args:
        symbol: Trading pair symbol (e.g., 'BTCUSDT')
        interval: Time interval (1m, 5m, 15m, 1h, 4h, 1d, etc.)
        limit: Number of candles to fetch (max 1000 per request)
        start_time: Start timestamp in milliseconds (optional)
        end_time: End timestamp in milliseconds (optional)
        
    Returns:
        DataFrame with columns: time, open, high, low, close, volume
    """
    try:
        symbol = symbol.upper().strip()
        limit = min(limit, 1000)  # Binance max is 1000 per request
        
        # First, try to load from stored historical data
        # If dataset_id is provided, use that specific dataset
        if dataset_id:
            from services.historical_data_fetcher import load_stored_data_by_id
            stored_data = load_stored_data_by_id(dataset_id)
            if stored_data is not None:
                logger.info(f"📂 Using specified dataset: {dataset_id}")
            else:
                logger.warning(f"⚠️  Dataset not found: {dataset_id}. Falling back to API.")
                stored_data = None
        else:
            stored_data = load_stored_data(symbol, interval)
        if stored_data is not None:
            total_stored = len(stored_data)
            logger.info(f"📂 Using stored historical data for {symbol} {interval} ({total_stored} candles)")
            logger.info(f"   Stored data period: {stored_data['time'].min()} to {stored_data['time'].max()}")
            
            # Filter by time range if provided
            if start_time or end_time:
                if start_time:
                    start_dt = pd.to_datetime(start_time, unit='ms')
                    stored_data = stored_data[stored_data['time'] >= start_dt]
                    logger.info(f"   Filtered by start_time: {len(stored_data)} candles remaining")
                if end_time:
                    end_dt = pd.to_datetime(end_time, unit='ms')
                    stored_data = stored_data[stored_data['time'] <= end_dt]
                    logger.info(f"   Filtered by end_time: {len(stored_data)} candles remaining")
            
            # For backtesting, use ALL stored data (limit is mainly for API calls)
            # Only apply limit for small requests (like real-time data fetching)
            if limit and limit < 500 and len(stored_data) > limit:
                # Small limit - probably for real-time data, use tail
                stored_data = stored_data.tail(limit).reset_index(drop=True)
                logger.info(f"   Applied limit of {limit}: using last {len(stored_data)} candles")
            else:
                # Large limit or no limit - use all stored data
                logger.info(f"   Using all {len(stored_data)} candles from stored data")
            
            logger.info(f"✅ Returning {len(stored_data)} candles from stored data (period: {stored_data['time'].min()} to {stored_data['time'].max()})")
            return stored_data[['time', 'open', 'high', 'low', 'close', 'volume']]
        
        # No stored data, fetch from API
        logger.info(f"Fetching candles: symbol={symbol}, interval={interval}, limit={limit}, mode={binance_client.mode}")
        if start_time:
            logger.info(f"   Start time: {start_time} ({pd.to_datetime(start_time, unit='ms')})")
        if end_time:
            logger.info(f"   End time: {end_time} ({pd.to_datetime(end_time, unit='ms')})")
        
        if binance_client.mode == "papersim":
            # Generate mock candle data for paper trading
            logger.info("⚠️  USING MOCK DATA (papersim mode) - NOT fetching from Binance")
            return _generate_mock_candles(symbol, interval, limit)
        
        if not binance_client.client:
            logger.warning("Binance client not initialized, falling back to mock data")
            raise ConnectionError("Binance client not initialized")
        
        # Fetch candles from Binance
        logger.info(f"🔵 FETCHING REAL DATA FROM BINANCE API (mode: {binance_client.mode})")
        logger.info(f"   Symbol: {symbol}, Interval: {interval}, Limit: {limit}")
        logger.info(f"   Binance API Endpoint: get_klines()")
        
        # Build parameters for get_klines
        klines_params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        # Add optional time parameters
        if start_time:
            klines_params["startTime"] = start_time
        if end_time:
            klines_params["endTime"] = end_time
        
        klines = binance_client.client.get_klines(**klines_params)
        
        logger.info(f"✅ SUCCESSFULLY FETCHED {len(klines)} REAL CANDLES FROM BINANCE")
        if len(klines) > 0:
            first_candle = klines[0]
            last_candle = klines[-1]
            logger.info(f"   First candle timestamp: {first_candle[0]} (close: {first_candle[4]})")
            logger.info(f"   Last candle timestamp: {last_candle[0]} (close: {last_candle[4]})")
            logger.info(f"   Data source: Binance {'Testnet' if binance_client.mode == 'testnet' else 'Live'} API")
        
        # Convert to DataFrame
        df = pd.DataFrame(klines, columns=[
            'timestamp', 'open', 'high', 'low', 'close', 'volume',
            'close_time', 'quote_volume', 'trades', 'taker_buy_base',
            'taker_buy_quote', 'ignore'
        ])
        
        # Convert to proper types
        df['time'] = pd.to_datetime(df['timestamp'], unit='ms')
        df['open'] = df['open'].astype(float)
        df['high'] = df['high'].astype(float)
        df['low'] = df['low'].astype(float)
        df['close'] = df['close'].astype(float)
        df['volume'] = df['volume'].astype(float)
        
        # Return only needed columns
        result_df = df[['time', 'open', 'high', 'low', 'close', 'volume']]
        logger.info(f"✅ Data processing complete. Returning {len(result_df)} candles from Binance API")
        return result_df
        
    except Exception as e:
        logger.error(f"❌ Error fetching candles from Binance for {symbol}: {e}", exc_info=True)
        logger.warning(f"⚠️  FALLING BACK TO MOCK DATA due to error (this is NOT real Binance data)")
        # Return mock data on error
        return _generate_mock_candles(symbol, interval, limit)

def _generate_mock_candles(symbol: str, interval: str, limit: int) -> pd.DataFrame:
    """Generate mock candle data for paper trading using real current prices."""
    import numpy as np
    from datetime import datetime, timedelta
    import aiohttp
    import asyncio
    
    # Try to get real current price from Binance public API (no keys needed)
    base_price = 50000.0  # Default fallback
    
    # Symbol-specific base prices (approximate current prices)
    symbol_base_prices = {
        'BTCUSDT': 50000.0,
        'ETHUSDT': 3000.0,
        'BNBUSDT': 300.0,
        'ADAUSDT': 0.5,
        'SOLUSDT': 100.0,
        'XRPUSDT': 0.6,
        'DOGEUSDT': 0.08,
        'DOTUSDT': 7.0,
        'MATICUSDT': 0.8,
        'LINKUSDT': 15.0,
    }
    
    # Get base price from symbol or default
    base_price = symbol_base_prices.get(symbol.upper(), 50000.0)
    
    # Try to fetch real current price from Binance public API (no keys needed)
    try:
        import aiohttp
        import asyncio
        
        async def fetch_price():
            try:
                async with aiohttp.ClientSession() as session:
                    url = f"https://api.binance.com/api/v3/ticker/price?symbol={symbol.upper()}"
                    async with session.get(url, timeout=aiohttp.ClientTimeout(total=2)) as response:
                        if response.status == 200:
                            data = await response.json()
                            return float(data['price'])
            except Exception:
                return None
        
        # Run async function synchronously
        try:
            # Check if there's already a running event loop
            try:
                loop = asyncio.get_running_loop()
                # If we're in an async context, we can't use asyncio.run()
                # Just use default price
                logger.debug(f"In async context, using default price for {symbol}")
            except RuntimeError:
                # No running loop, safe to use asyncio.run()
                real_price = asyncio.run(fetch_price())
                if real_price:
                    base_price = real_price
                    logger.info(f"Using real current price for {symbol}: ${base_price:,.2f}")
        except Exception as e:
            logger.debug(f"Could not fetch real price for {symbol}, using default: {e}")
    except Exception as e:
        logger.debug(f"Error setting up price fetch: {e}")
    
    # Calculate time intervals
    interval_map = {
        "1m": timedelta(minutes=1),
        "5m": timedelta(minutes=5),
        "15m": timedelta(minutes=15),
        "1h": timedelta(hours=1),
        "4h": timedelta(hours=4),
        "1d": timedelta(days=1),
    }
    delta = interval_map.get(interval, timedelta(hours=1))
    
    # Generate candles
    candles = []
    current_time = datetime.now() - (delta * limit)
    current_price = base_price
    
    for i in range(limit):
        # Random walk for price
        change = np.random.normal(0, base_price * 0.01)  # 1% volatility
        current_price = max(base_price * 0.5, current_price + change)
        
        # Generate OHLC
        open_price = current_price
        high_price = open_price * (1 + abs(np.random.normal(0, 0.005)))
        low_price = open_price * (1 - abs(np.random.normal(0, 0.005)))
        close_price = open_price + np.random.normal(0, open_price * 0.002)
        volume = np.random.uniform(100, 1000)
        
        candles.append({
            'time': current_time,
            'open': open_price,
            'high': high_price,
            'low': low_price,
            'close': close_price,
            'volume': volume
        })
        
        current_time += delta
        current_price = close_price
    
    return pd.DataFrame(candles)

