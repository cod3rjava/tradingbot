"""Telegram Bot service for sending alerts."""
import aiohttp
import logging
import sys
import os

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.config import config

logger = logging.getLogger(__name__)

class TelegramService:
    """Service for sending alerts via Telegram Bot API."""
    
    def __init__(self):
        self.bot_token = config.TELEGRAM_BOT_TOKEN
        self.chat_id = config.TELEGRAM_CHAT_ID
        self.enabled = config.TELEGRAM_ENABLED and bool(self.bot_token) and bool(self.chat_id)
        self.base_url = f"https://api.telegram.org/bot{self.bot_token}"
        
        if self.enabled:
            logger.info("Telegram alerts enabled")
        else:
            logger.info("Telegram alerts disabled (set TELEGRAM_ENABLED=true and provide TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID)")
    
    async def send_message(self, message: str, parse_mode: str = "HTML") -> bool:
        """
        Send a message via Telegram.
        
        Args:
            message: Message text to send
            parse_mode: HTML or Markdown formatting
            
        Returns:
            True if sent successfully, False otherwise
        """
        if not self.enabled:
            logger.debug("Telegram disabled, skipping message")
            return False
        
        try:
            url = f"{self.base_url}/sendMessage"
            payload = {
                "chat_id": self.chat_id,
                "text": message,
                "parse_mode": parse_mode
            }
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, timeout=aiohttp.ClientTimeout(total=5)) as response:
                    if response.status == 200:
                        logger.debug("Telegram message sent successfully")
                        return True
                    else:
                        error_text = await response.text()
                        logger.error(f"Telegram API error: {response.status} - {error_text}")
                        return False
                        
        except Exception as e:
            logger.error(f"Error sending Telegram message: {e}")
            return False
    
    async def send_trade_alert(self, trade_type: str, symbol: str, price: float, quantity: float, order_id: str = None) -> bool:
        """Send a trade execution alert."""
        emoji = "🟢" if trade_type.upper() == "BUY" else "🔴"
        message = f"""
{emoji} <b>Trade Executed</b>

<b>Type:</b> {trade_type.upper()}
<b>Symbol:</b> {symbol}
<b>Price:</b> ${price:,.2f}
<b>Quantity:</b> {quantity:.6f}
"""
        if order_id:
            message += f"<b>Order ID:</b> <code>{order_id}</code>"
        
        return await self.send_message(message)
    
    async def send_bot_alert(self, bot_name: str, status: str, message: str = "") -> bool:
        """Send a bot status alert."""
        emoji = "✅" if status == "started" else "⏹️" if status == "stopped" else "⚠️"
        alert_message = f"""
{emoji} <b>Bot Status Update</b>

<b>Bot:</b> {bot_name}
<b>Status:</b> {status.upper()}
"""
        if message:
            alert_message += f"\n<b>Message:</b> {message}"
        
        return await self.send_message(alert_message)
    
    async def send_price_alert(self, symbol: str, price: float, threshold: float, direction: str = "above") -> bool:
        """Send a price threshold alert."""
        emoji = "📈" if direction == "above" else "📉"
        message = f"""
{emoji} <b>Price Alert</b>

<b>Symbol:</b> {symbol}
<b>Current Price:</b> ${price:,.2f}
<b>Threshold:</b> ${threshold:,.2f}
<b>Status:</b> Price is {direction} threshold
"""
        return await self.send_message(message)
    
    async def send_error_alert(self, error_type: str, message: str) -> bool:
        """Send an error alert."""
        alert_message = f"""
⚠️ <b>Error Alert</b>

<b>Type:</b> {error_type}
<b>Message:</b> {message}
"""
        return await self.send_message(alert_message)
    
    async def send_daily_summary(self, summary_data: dict) -> bool:
        """Send a daily trading summary."""
        message = f"""
📊 <b>Daily Trading Summary</b>

<b>Total Trades:</b> {summary_data.get('total_trades', 0)}
<b>Winning Trades:</b> {summary_data.get('winning_trades', 0)}
<b>Losing Trades:</b> {summary_data.get('losing_trades', 0)}
<b>Total PnL:</b> ${summary_data.get('total_pnl', 0):,.2f}
<b>Win Rate:</b> {summary_data.get('win_rate', 0):.1f}%
"""
        return await self.send_message(message)
    
    def is_enabled(self) -> bool:
        """Check if Telegram service is enabled."""
        return self.enabled

# Global instance
telegram_service = TelegramService()

