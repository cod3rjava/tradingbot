"""Configuration management for the trading bot."""
import os
from dotenv import load_dotenv
from typing import Literal

load_dotenv()

class Config:
    """Application configuration."""
    
    # Binance API Configuration
    BINANCE_API_KEY: str = os.getenv("BINANCE_API_KEY", "")
    BINANCE_SECRET_KEY: str = os.getenv("BINANCE_SECRET_KEY", "")
    
    # Trading Mode: papersim, testnet, live
    MODE: Literal["papersim", "testnet", "live"] = os.getenv("MODE", "papersim")
    
    # Binance Testnet URLs
    BINANCE_SPOT_TESTNET_URL: str = os.getenv(
        "BINANCE_SPOT_TESTNET_URL", 
        "https://testnet.binance.vision"
    )
    BINANCE_FUTURES_TESTNET_URL: str = os.getenv(
        "BINANCE_FUTURES_TESTNET_URL",
        "https://testnet.binancefuture.com"
    )
    
    # Server Configuration
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))
    
    # Frontend URL
    FRONTEND_URL: str = os.getenv("FRONTEND_URL", "http://localhost:3000")
    
    # Telegram Bot Configuration
    TELEGRAM_BOT_TOKEN: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    TELEGRAM_CHAT_ID: str = os.getenv("TELEGRAM_CHAT_ID", "")
    TELEGRAM_ENABLED: bool = os.getenv("TELEGRAM_ENABLED", "false").lower() == "true"
    
    # Web Push Configuration (VAPID keys for browser notifications)
    VAPID_PUBLIC_KEY: str = os.getenv("VAPID_PUBLIC_KEY", "")
    VAPID_PRIVATE_KEY: str = os.getenv("VAPID_PRIVATE_KEY", "")
    VAPID_SUBJECT: str = os.getenv("VAPID_SUBJECT", "mailto:admin@tradingbot.com")

config = Config()

