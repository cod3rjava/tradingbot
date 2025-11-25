"""Service to fetch and store historical data from Binance Live API."""
import pandas as pd
import os
import json
from typing import Optional, Dict, Any
from datetime import datetime, timedelta
import logging
import sys

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from binance.client import Client
from core.config import config

logger = logging.getLogger(__name__)

# Directory to store historical data
HISTORICAL_DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "historical_data")

def ensure_data_dir():
    """Ensure the historical data directory exists."""
    os.makedirs(HISTORICAL_DATA_DIR, exist_ok=True)
    return HISTORICAL_DATA_DIR

def get_data_file_path(symbol: str, interval: str, start_date: str, end_date: str) -> str:
    """Get the file path for stored historical data with date range in filename."""
    ensure_data_dir()
    # Create a unique identifier from date range
    start_str = start_date.replace(':', '').replace('-', '').replace(' ', '_')[:15]
    end_str = end_date.replace(':', '').replace('-', '').replace(' ', '_')[:15] if end_date else 'now'
    filename = f"{symbol.upper()}_{interval}_{start_str}_{end_str}.csv"
    return os.path.join(HISTORICAL_DATA_DIR, filename)

def get_metadata_file_path(symbol: str, interval: str, start_date: str, end_date: str) -> str:
    """Get the file path for metadata with date range in filename."""
    ensure_data_dir()
    start_str = start_date.replace(':', '').replace('-', '').replace(' ', '_')[:15]
    end_str = end_date.replace(':', '').replace('-', '').replace(' ', '_')[:15] if end_date else 'now'
    filename = f"{symbol.upper()}_{interval}_{start_str}_{end_str}_metadata.json"
    return os.path.join(HISTORICAL_DATA_DIR, filename)

def check_duplicate_dataset(symbol: str, interval: str, start_date: str, end_date: str) -> Optional[Dict[str, Any]]:
    """Check if a dataset with the same parameters already exists."""
    metadata_file = get_metadata_file_path(symbol, interval, start_date, end_date or 'now')
    if os.path.exists(metadata_file):
        try:
            with open(metadata_file, 'r') as f:
                return json.load(f)
        except:
            pass
    return None

def fetch_historical_data_from_live(
    symbol: str,
    interval: str,
    start_date: str,
    end_date: Optional[str] = None,
    api_key: Optional[str] = None,
    api_secret: Optional[str] = None
) -> Dict[str, Any]:
    """
    Fetch historical data from Binance Live API and store it locally.
    
    Args:
        symbol: Trading pair symbol (e.g., 'BTCUSDT')
        interval: Time interval (1m, 5m, 15m, 1h, 4h, 1d, etc.)
        start_date: Start date (ISO format: YYYY-MM-DD or YYYY-MM-DDTHH:MM:SS)
        end_date: End date (ISO format, optional, defaults to now)
        api_key: Binance API key (optional, uses config if not provided)
        api_secret: Binance API secret (optional, uses config if not provided)
        
    Returns:
        Dict with fetch results and statistics
    """
    try:
        # Use provided keys or config keys
        api_key = api_key or config.BINANCE_API_KEY
        api_secret = api_secret or config.BINANCE_SECRET_KEY
        
        if not api_key or not api_secret:
            raise ValueError("Binance API key and secret are required to fetch historical data from live API")
        
        # Initialize Binance client with LIVE API (not testnet)
        logger.info(f"🔵 Connecting to Binance LIVE API to fetch historical data")
        client = Client(api_key=api_key, api_secret=api_secret, testnet=False)
        
        # Convert dates to timestamps
        start_time = int(pd.to_datetime(start_date).timestamp() * 1000)
        end_time = int(pd.to_datetime(end_date).timestamp() * 1000) if end_date else int(datetime.now().timestamp() * 1000)
        
        # Check if this exact dataset already exists
        existing_metadata = check_duplicate_dataset(symbol, interval, start_date, end_date or 'now')
        if existing_metadata:
            error_msg = f"Dataset already exists: {symbol} {interval} from {start_date} to {end_date or 'now'}"
            logger.warning(f"⚠️  {error_msg}")
            return {
                'success': False,
                'error': error_msg,
                'existing_dataset': existing_metadata
            }
        
        logger.info(f"📥 Fetching historical data: {symbol} {interval} from {start_date} to {end_date or 'now'}")
        
        # Build base API URL (Binance Live API)
        base_url = "https://api.binance.com/api/v3/klines"
        
        # Fetch data in chunks (Binance limit is 1000 candles per request)
        all_candles = []
        current_start = start_time
        chunk_count = 0
        max_candles = 1000
        api_urls_used = []  # Store all API URLs used
        
        while current_start < end_time:
            chunk_count += 1
            logger.info(f"   Fetching chunk {chunk_count} (starting from {pd.to_datetime(current_start, unit='ms')})")
            
            # Calculate end time for this chunk (1000 candles worth)
            # Estimate time per candle based on interval
            interval_minutes = {
                '1m': 1, '5m': 5, '15m': 15, '30m': 30,
                '1h': 60, '4h': 240, '1d': 1440
            }
            minutes_per_candle = interval_minutes.get(interval, 60)
            chunk_duration_ms = max_candles * minutes_per_candle * 60 * 1000
            chunk_end = min(current_start + chunk_duration_ms, end_time)
            
            # Build the API URL for this chunk
            api_url = f"{base_url}?symbol={symbol.upper()}&interval={interval}&limit={max_candles}&startTime={current_start}&endTime={chunk_end}"
            api_urls_used.append(api_url)
            logger.info(f"   API URL: {api_url}")
            
            # Fetch chunk
            klines = client.get_klines(
                symbol=symbol.upper(),
                interval=interval,
                startTime=current_start,
                endTime=chunk_end,
                limit=max_candles
            )
            
            if not klines:
                break
            
            all_candles.extend(klines)
            logger.info(f"   Fetched {len(klines)} candles in chunk {chunk_count} (total: {len(all_candles)})")
            
            # Move to next chunk
            if len(klines) < max_candles:
                break  # Last chunk
            current_start = klines[-1][0] + 1  # Start from next candle after last one
        
        if not all_candles:
            raise ValueError("No data fetched from Binance")
        
        # Convert to DataFrame
        df = pd.DataFrame(all_candles, columns=[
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
        
        # Sort by time
        df = df.sort_values('time').reset_index(drop=True)
        
        # Get file path with date range in filename (no merging, separate files)
        data_file = get_data_file_path(symbol, interval, start_date, end_date or 'now')
        
        # Check if file already exists (shouldn't happen due to duplicate check, but double-check)
        if os.path.exists(data_file):
            error_msg = f"File already exists: {data_file}. Dataset may already be downloaded."
            logger.warning(f"⚠️  {error_msg}")
            return {
                'success': False,
                'error': error_msg
            }
        
        # Save to CSV (separate file, no merging)
        df[['time', 'open', 'high', 'low', 'close', 'volume']].to_csv(
            data_file, index=False
        )
        logger.info(f"💾 Saved {len(df)} candles to separate file: {data_file}")
        
        # Save metadata with unique identifier
        metadata = {
            'symbol': symbol.upper(),
            'interval': interval,
            'start_date': str(df['time'].min()),
            'end_date': str(df['time'].max()),
            'requested_start': start_date,
            'requested_end': end_date or 'now',
            'total_candles': len(df),
            'fetched_at': datetime.now().isoformat(),
            'source': 'Binance Live API',
            'file_path': data_file,
            'dataset_id': f"{symbol.upper()}_{interval}_{start_date.replace(':', '').replace('-', '').replace(' ', '_')[:15]}_{(end_date or 'now').replace(':', '').replace('-', '').replace(' ', '_')[:15]}"
        }
        
        metadata_file = get_metadata_file_path(symbol, interval, start_date, end_date or 'now')
        with open(metadata_file, 'w') as f:
            json.dump(metadata, f, indent=2)
        
        logger.info(f"✅ Successfully fetched and stored {len(df)} candles")
        
        # Build a representative API URL (first chunk, or single URL if only one chunk)
        # This is the URL that would fetch the same data range
        representative_url = api_urls_used[0] if api_urls_used else None
        
        # If multiple chunks, build a URL that represents the full range
        # Note: Binance has a 1000 candle limit, so for large ranges, multiple requests are needed
        if len(api_urls_used) > 1:
            # Show first and last URLs, plus a note about chunking
            full_range_url = f"{base_url}?symbol={symbol.upper()}&interval={interval}&startTime={start_time}&endTime={end_time}&limit=1000"
            api_info = {
                'base_url': base_url,
                'full_range_url': full_range_url,
                'note': f'Data fetched in {len(api_urls_used)} chunks (Binance limit: 1000 candles per request)',
                'all_urls': api_urls_used,
                'first_chunk_url': api_urls_used[0],
                'last_chunk_url': api_urls_used[-1] if len(api_urls_used) > 1 else None
            }
        else:
            # Single request
            api_info = {
                'base_url': base_url,
                'api_url': representative_url,
                'note': 'Single API request (within 1000 candle limit)'
            }
        
        return {
            'success': True,
            'total_candles': len(df),
            'start_date': str(df['time'].min()),
            'end_date': str(df['time'].max()),
            'file_path': data_file,
            'metadata': metadata,
            'api_info': api_info
        }
        
    except Exception as e:
        logger.error(f"❌ Error fetching historical data: {e}", exc_info=True)
        return {
            'success': False,
            'error': str(e)
        }

def load_stored_data(symbol: str, interval: str) -> Optional[pd.DataFrame]:
    """
    Load the most recent stored historical data for symbol/interval.
    (Kept for backward compatibility, but prefers explicit dataset selection)
    
    Args:
        symbol: Trading pair symbol
        interval: Time interval
        
    Returns:
        DataFrame with historical data or None if not found
    """
    # First, try to find datasets with new format (date-based filenames)
    datasets = list_stored_datasets()
    matching = [d for d in datasets if d['symbol'] == symbol.upper() and d['interval'] == interval]
    
    if matching:
        # Sort by fetched_at and get the most recent
        matching.sort(key=lambda x: x.get('fetched_at', ''), reverse=True)
        most_recent = matching[0]
        
        # Load using dataset_id
        dataset_id = most_recent.get('dataset_id')
        if dataset_id:
            return load_stored_data_by_id(dataset_id)
    
    # Fallback: try old format file (for backward compatibility with existing merged files)
    # Check if old format file exists
    ensure_data_dir()
    old_filename = f"{symbol.upper()}_{interval}.csv"
    old_file = os.path.join(HISTORICAL_DATA_DIR, old_filename)
    if os.path.exists(old_file):
        try:
            df = pd.read_csv(old_file)
            df['time'] = pd.to_datetime(df['time'])
            logger.info(f"📂 Loaded {len(df)} candles from old format file: {old_file}")
            return df
        except Exception as e:
            logger.error(f"Error loading stored data: {e}")
    
    return None

def load_stored_data_by_id(dataset_id: str) -> Optional[pd.DataFrame]:
    """
    Load stored historical data by dataset ID.
    
    Args:
        dataset_id: Dataset identifier (format: SYMBOL_INTERVAL_START_END or SYMBOL_INTERVAL_old)
        
    Returns:
        DataFrame with historical data or None if not found
    """
    # Handle old format
    if dataset_id.endswith('_old'):
        parts = dataset_id.replace('_old', '').split('_')
        if len(parts) == 2:
            symbol, interval = parts
            old_file = os.path.join(HISTORICAL_DATA_DIR, f"{symbol.upper()}_{interval}.csv")
            if os.path.exists(old_file):
                try:
                    df = pd.read_csv(old_file)
                    df['time'] = pd.to_datetime(df['time'])
                    logger.info(f"📂 Loaded {len(df)} candles from old format dataset: {dataset_id}")
                    return df
                except Exception as e:
                    logger.error(f"Error loading old format dataset {dataset_id}: {e}")
        return None
    
    # Find metadata file matching this dataset_id (new format)
    ensure_data_dir()
    for filename in os.listdir(HISTORICAL_DATA_DIR):
        if filename.endswith('_metadata.json'):
            try:
                with open(os.path.join(HISTORICAL_DATA_DIR, filename), 'r') as f:
                    metadata = json.load(f)
                    if metadata.get('dataset_id') == dataset_id:
                        # Load the corresponding CSV file
                        csv_file = metadata.get('file_path')
                        if csv_file and os.path.exists(csv_file):
                            df = pd.read_csv(csv_file)
                            df['time'] = pd.to_datetime(df['time'])
                            logger.info(f"📂 Loaded {len(df)} candles from dataset: {dataset_id}")
                            return df
                        # If file_path not in metadata, try to construct it from dataset_id
                        elif not csv_file:
                            # Try to find CSV file matching the pattern
                            csv_pattern = filename.replace('_metadata.json', '.csv')
                            csv_file = os.path.join(HISTORICAL_DATA_DIR, csv_pattern)
                            if os.path.exists(csv_file):
                                df = pd.read_csv(csv_file)
                                df['time'] = pd.to_datetime(df['time'])
                                logger.info(f"📂 Loaded {len(df)} candles from dataset: {dataset_id}")
                                return df
            except Exception as e:
                logger.error(f"Error loading dataset {dataset_id}: {e}")
                continue
    return None

def get_stored_data_info(symbol: str, interval: str) -> Optional[Dict[str, Any]]:
    """Get information about the most recent stored historical data."""
    datasets = list_stored_datasets()
    matching = [d for d in datasets if d['symbol'] == symbol.upper() and d['interval'] == interval]
    
    if not matching:
        return None
    
    # Return the most recent
    matching.sort(key=lambda x: x.get('fetched_at', ''), reverse=True)
    return matching[0]

def get_stored_data_info_by_id(dataset_id: str) -> Optional[Dict[str, Any]]:
    """Get information about stored historical data by dataset ID."""
    ensure_data_dir()
    for filename in os.listdir(HISTORICAL_DATA_DIR):
        if filename.endswith('_metadata.json'):
            try:
                with open(os.path.join(HISTORICAL_DATA_DIR, filename), 'r') as f:
                    metadata = json.load(f)
                    if metadata.get('dataset_id') == dataset_id:
                        return metadata
            except:
                continue
    return None

def list_stored_datasets() -> list:
    """List all stored historical datasets (both new format with dates and old format)."""
    ensure_data_dir()
    datasets = []
    processed_ids = set()  # Track processed dataset_ids to avoid duplicates
    
    # Process new format files (with date ranges in filename)
    for filename in os.listdir(HISTORICAL_DATA_DIR):
        if filename.endswith('_metadata.json'):
            try:
                with open(os.path.join(HISTORICAL_DATA_DIR, filename), 'r') as f:
                    metadata = json.load(f)
                    # Ensure dataset_id exists
                    if 'dataset_id' not in metadata:
                        # Generate dataset_id from filename
                        base_name = filename.replace('_metadata.json', '')
                        parts = base_name.split('_')
                        if len(parts) >= 4:
                            # New format with dates: SYMBOL_INTERVAL_START_END
                            symbol = parts[0]
                            interval = parts[1]
                            start_str = '_'.join(parts[2:-1])
                            end_str = parts[-1]
                            metadata['dataset_id'] = f"{symbol}_{interval}_{start_str}_{end_str}"
                        elif len(parts) == 2:
                            # Old format: SYMBOL_INTERVAL
                            symbol = parts[0]
                            interval = parts[1]
                            metadata['dataset_id'] = f"{symbol}_{interval}_old"
                    
                    dataset_id = metadata.get('dataset_id')
                    if dataset_id and dataset_id not in processed_ids:
                        datasets.append(metadata)
                        processed_ids.add(dataset_id)
            except Exception as e:
                logger.error(f"Error reading metadata file {filename}: {e}")
                continue
    
    # Also check for old format CSV files without metadata (backward compatibility)
    for filename in os.listdir(HISTORICAL_DATA_DIR):
        if filename.endswith('.csv') and '_metadata.json' not in filename:
            # Check if it's old format (SYMBOL_INTERVAL.csv)
            parts = filename.replace('.csv', '').split('_')
            if len(parts) == 2:
                symbol, interval = parts
                dataset_id = f"{symbol.upper()}_{interval}_old"
                # Check if already processed
                if dataset_id not in processed_ids:
                    csv_file = os.path.join(HISTORICAL_DATA_DIR, filename)
                    try:
                        df = pd.read_csv(csv_file)
                        df['time'] = pd.to_datetime(df['time'])
                        datasets.append({
                            'symbol': symbol.upper(),
                            'interval': interval,
                            'start_date': str(df['time'].min()),
                            'end_date': str(df['time'].max()),
                            'total_candles': len(df),
                            'fetched_at': datetime.fromtimestamp(os.path.getmtime(csv_file)).isoformat(),
                            'source': 'Binance Live API (old format)',
                            'file_path': csv_file,
                            'dataset_id': dataset_id
                        })
                        processed_ids.add(dataset_id)
                    except Exception as e:
                        logger.error(f"Error reading old format CSV {filename}: {e}")
    
    # Sort by fetched_at (most recent first)
    datasets.sort(key=lambda x: x.get('fetched_at', ''), reverse=True)
    return datasets

