from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.middleware.base import BaseHTTPMiddleware
import uvicorn
import logging
import sys
import os

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.config import config
from core.error_handler import (
    http_exception_handler,
    validation_exception_handler,
    general_exception_handler
)
from core.security import security_headers_middleware
from routes.market import router as market_router
from routes.trading import router as trading_router
from routes.strategies import router as strategies_router
from routes.bots import router as bots_router
from routes.backtesting import router as backtesting_router
from routes.alerts import router as alerts_router

# Configure logging
log_level = logging.DEBUG if os.getenv("DEBUG", "false").lower() == "true" else logging.INFO
logging.basicConfig(
    level=log_level,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[
        logging.StreamHandler(),
    ]
)

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Trading Bot API",
    version="1.0.0",
    description="Production-grade trading bot platform with automated strategies and backtesting",
    docs_url="/docs" if os.getenv("ENABLE_DOCS", "true").lower() == "true" else None,
    redoc_url="/redoc" if os.getenv("ENABLE_DOCS", "true").lower() == "true" else None
)

# Add exception handlers
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(Exception, general_exception_handler)

# CORS middleware
allowed_origins = [
    config.FRONTEND_URL,
    "http://localhost:3000",
    "http://localhost:5173",
    "http://localhost:80",
    "http://localhost"
]
# Add custom origins from env if provided
if os.getenv("CORS_ORIGINS"):
    allowed_origins.extend(os.getenv("CORS_ORIGINS").split(","))

# Security headers middleware
app.add_middleware(BaseHTTPMiddleware, dispatch=security_headers_middleware)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["*"],
)

# Include routers
app.include_router(market_router)
app.include_router(trading_router)
app.include_router(strategies_router)
app.include_router(bots_router)
app.include_router(backtesting_router)
app.include_router(alerts_router)

@app.get("/")
async def root():
    return {
        "message": "Trading Bot API is running",
        "mode": config.MODE,
        "version": "1.0.0"
    }

@app.get("/health")
async def health():
    from services.binance_client import binance_client
    return {
        "status": "healthy",
        "mode": config.MODE,
        "binance_connected": binance_client.is_connected()
    }

@app.on_event("startup")
async def startup_event():
    logger.info("=" * 60)
    logger.info("🚀 Trading Bot API Starting...")
    logger.info(f"Mode: {config.MODE}")
    logger.info(f"Version: 1.0.0")
    logger.info("=" * 60)
    
    # Initialize services
    from services.binance_client import binance_client
    if binance_client.is_connected():
        logger.info("✅ Binance client initialized successfully")
    else:
        logger.warning("⚠️  Binance client not connected (papersim mode or connection issue)")
    
    # Check alert services
    from services.telegram_service import telegram_service
    from services.webpush_service import webpush_service
    
    if telegram_service.is_enabled():
        logger.info("✅ Telegram alerts enabled")
    else:
        logger.info("ℹ️  Telegram alerts disabled")
    
    if webpush_service.is_enabled():
        logger.info("✅ Web Push alerts enabled")
    
    logger.info("=" * 60)
    logger.info("✅ Trading Bot API ready!")
    logger.info("=" * 60)

if __name__ == "__main__":
    uvicorn.run("main:app", host=config.API_HOST, port=config.API_PORT, reload=True)

