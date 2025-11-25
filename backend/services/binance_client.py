"""Binance client service with support for papersim, testnet, and live trading."""
from binance.client import Client
from binance.exceptions import BinanceAPIException
from typing import Optional, Dict, Any
import logging
import sys
import os
import aiohttp
import asyncio

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.config import config

logger = logging.getLogger(__name__)

class BinanceClient:
    """Binance client wrapper supporting multiple trading modes."""
    
    def __init__(self):
        self.client: Optional[Client] = None
        self.mode = config.MODE
        logger.info(f"BinanceClient initializing with MODE={self.mode}")
        self._initialize_client()
    
    def _initialize_client(self):
        """Initialize Binance client based on trading mode."""
        try:
            if self.mode == "papersim":
                # Paper trading - no real client, will use mock data
                logger.info("Initialized in PAPERSIM mode (mock data)")
                self.client = None
                
            elif self.mode == "testnet":
                # Binance Testnet
                api_key = config.BINANCE_API_KEY or "test_key"
                api_secret = config.BINANCE_SECRET_KEY or "test_secret"
                
                self.client = Client(
                    api_key=api_key,
                    api_secret=api_secret,
                    testnet=True  # Use Binance testnet
                )
                logger.info("✅ Initialized in TESTNET mode - Will fetch real historical data from Binance")
                # Test connection
                try:
                    # Try to get server time to verify connection
                    server_time = self.client.get_server_time()
                    logger.info(f"✅ Binance Testnet connection verified. Server time: {server_time}")
                except Exception as e:
                    logger.warning(f"⚠️  Could not verify Binance Testnet connection: {e}")
                
            elif self.mode == "live":
                # Live trading - requires real API keys
                if not config.BINANCE_API_KEY or not config.BINANCE_SECRET_KEY:
                    raise ValueError("Live trading requires BINANCE_API_KEY and BINANCE_SECRET_KEY")
                
                self.client = Client(
                    api_key=config.BINANCE_API_KEY,
                    api_secret=config.BINANCE_SECRET_KEY,
                    testnet=False
                )
                logger.warning("Initialized in LIVE mode - Real trading enabled!")
                
            else:
                raise ValueError(f"Invalid MODE: {self.mode}. Must be 'papersim', 'testnet', or 'live'")
                
        except Exception as e:
            logger.error(f"Failed to initialize Binance client: {e}")
            self.client = None
    
    async def get_symbol_price_async(self, symbol: str) -> Dict[str, Any]:
        """
        Get current price for a symbol (async version for papersim).
        
        Args:
            symbol: Trading pair symbol (e.g., 'BTCUSDT')
            
        Returns:
            Dict with price information
        """
        if self.mode == "papersim":
            # In papersim mode, fetch real prices from Binance public API
            # This doesn't require API keys and gives realistic data
            try:
                async with aiohttp.ClientSession() as session:
                    url = f"https://api.binance.com/api/v3/ticker/price?symbol={symbol}"
                    async with session.get(url) as response:
                        if response.status == 200:
                            data = await response.json()
                            return {
                                "symbol": symbol,
                                "price": data["price"],
                                "mode": "papersim"
                            }
                        else:
                            # Fallback to mock if API fails
                            logger.warning(f"Failed to fetch real price, using mock for {symbol}")
                            return {
                                "symbol": symbol,
                                "price": "50000.00",
                                "mode": "papersim"
                            }
            except Exception as e:
                logger.error(f"Error fetching price from public API: {e}")
                # Fallback to mock price
                return {
                    "symbol": symbol,
                    "price": "50000.00",
                    "mode": "papersim"
                }
        
        if not self.client:
            raise ConnectionError("Binance client not initialized")
        
        try:
            ticker = self.client.get_symbol_ticker(symbol=symbol)
            return {
                "symbol": symbol,
                "price": ticker["price"],
                "mode": self.mode
            }
        except BinanceAPIException as e:
            logger.error(f"Binance API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error fetching price: {e}")
            raise
    
    def get_symbol_price(self, symbol: str) -> Dict[str, Any]:
        """
        Get current price for a symbol (sync wrapper).
        
        Args:
            symbol: Trading pair symbol (e.g., 'BTCUSDT')
            
        Returns:
            Dict with price information
        """
        if self.mode == "papersim":
            # Run async method in sync context
            try:
                loop = asyncio.get_event_loop()
            except RuntimeError:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
            return loop.run_until_complete(self.get_symbol_price_async(symbol))
        
        if not self.client:
            raise ConnectionError("Binance client not initialized")
        
        try:
            ticker = self.client.get_symbol_ticker(symbol=symbol)
            return {
                "symbol": symbol,
                "price": ticker["price"],
                "mode": self.mode
            }
        except BinanceAPIException as e:
            logger.error(f"Binance API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error fetching price: {e}")
            raise
    
    def get_account_balance(self) -> Dict[str, Any]:
        """
        Get account balance.
        
        Returns:
            Dict with balance information
        """
        if self.mode == "papersim":
            # Mock balance for paper trading
            return {
                "mode": "papersim",
                "balances": [
                    {"asset": "USDT", "free": "10000.00", "locked": "0.00"},
                    {"asset": "BTC", "free": "0.5", "locked": "0.00"}
                ],
                "total_equity": "35000.00"
            }
        
        if not self.client:
            raise ConnectionError("Binance client not initialized")
        
        try:
            account = self.client.get_account()
            balances = [
                {
                    "asset": balance["asset"],
                    "free": balance["free"],
                    "locked": balance["locked"]
                }
                for balance in account["balances"]
                if float(balance["free"]) > 0 or float(balance["locked"]) > 0
            ]
            
            return {
                "mode": self.mode,
                "balances": balances,
                "total_equity": "N/A"  # Would need to calculate from all assets
            }
        except BinanceAPIException as e:
            logger.error(f"Binance API error: {e}")
            raise
        except Exception as e:
            logger.error(f"Error fetching balance: {e}")
            raise
    
    def is_connected(self) -> bool:
        """Check if client is connected."""
        if self.mode == "papersim":
            return True  # Always available in paper mode
        return self.client is not None

# Global instance
binance_client = BinanceClient()

