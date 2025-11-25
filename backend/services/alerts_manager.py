"""Unified alerts manager for all notification channels."""
import logging
import sys
import os
from typing import Dict, List, Optional, Any
from enum import Enum

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.telegram_service import telegram_service
from services.webpush_service import webpush_service

logger = logging.getLogger(__name__)

class AlertType(str, Enum):
    """Types of alerts."""
    TRADE_EXECUTED = "trade_executed"
    BOT_STARTED = "bot_started"
    BOT_STOPPED = "bot_stopped"
    PRICE_ALERT = "price_alert"
    STRATEGY_SIGNAL = "strategy_signal"
    ERROR = "error"
    DAILY_SUMMARY = "daily_summary"

class AlertsManager:
    """Unified manager for sending alerts across all channels."""
    
    def __init__(self):
        self.telegram = telegram_service
        self.webpush = webpush_service
        self.alert_history: List[Dict[str, Any]] = []
        self.max_history = 1000  # Keep last 1000 alerts
    
    async def send_alert(
        self,
        alert_type: AlertType,
        title: str,
        message: str,
        data: Optional[Dict[str, Any]] = None,
        user_id: str = "default"
    ) -> Dict[str, bool]:
        """
        Send an alert through all enabled channels.
        
        Args:
            alert_type: Type of alert
            title: Alert title
            message: Alert message
            data: Additional data for the alert
            user_id: User identifier for Web Push
            
        Returns:
            Dict with channel send status
        """
        result = {
            "telegram": False,
            "webpush": False
        }
        
        # Prepare alert data
        alert_data = {
            "type": alert_type.value,
            "title": title,
            "message": message,
            "data": data or {},
            "timestamp": os.popen('date').read().strip() if os.name != 'nt' else None
        }
        
        # Send via Telegram (if enabled)
        if self.telegram.is_enabled():
            try:
                telegram_message = f"<b>{title}</b>\n\n{message}"
                result["telegram"] = await self.telegram.send_message(telegram_message)
            except Exception as e:
                logger.error(f"Error sending Telegram alert: {e}")
        
        # Send via Web Push (always enabled)
        try:
            result["webpush"] = await self.webpush.send_notification(
                user_id=user_id,
                title=title,
                body=message,
                data=alert_data.get("data", {})
            )
        except Exception as e:
            logger.error(f"Error sending Web Push alert: {e}")
        
        # Store in history
        self.alert_history.append(alert_data)
        if len(self.alert_history) > self.max_history:
            self.alert_history.pop(0)
        
        logger.info(f"Alert sent: {alert_type.value} - Telegram: {result['telegram']}, WebPush: {result['webpush']}")
        
        return result
    
    async def send_trade_alert(
        self,
        trade_type: str,
        symbol: str,
        price: float,
        quantity: float,
        order_id: Optional[str] = None,
        user_id: str = "default"
    ) -> Dict[str, bool]:
        """Send a trade execution alert."""
        title = f"{trade_type.upper()} Order Executed"
        message = f"{symbol} @ ${price:,.2f}\nQuantity: {quantity:.6f}"
        if order_id:
            message += f"\nOrder ID: {order_id}"
        
        data = {
            "trade_type": trade_type,
            "symbol": symbol,
            "price": price,
            "quantity": quantity,
            "order_id": order_id
        }
        
        result = await self.send_alert(
            AlertType.TRADE_EXECUTED,
            title,
            message,
            data,
            user_id
        )
        
        # Also send via Telegram-specific method if enabled
        if self.telegram.is_enabled():
            await self.telegram.send_trade_alert(trade_type, symbol, price, quantity, order_id)
        
        # Also send via WebPush-specific method
        await self.webpush.send_trade_notification(user_id, trade_type, symbol, price)
        
        return result
    
    async def send_bot_alert(
        self,
        bot_name: str,
        status: str,
        message: Optional[str] = None,
        user_id: str = "default"
    ) -> Dict[str, bool]:
        """Send a bot status alert."""
        title = f"Bot {status.title()}"
        body = f"{bot_name} has been {status}"
        if message:
            body += f"\n{message}"
        
        data = {
            "bot_name": bot_name,
            "status": status,
            "message": message
        }
        
        alert_type = AlertType.BOT_STARTED if status == "started" else AlertType.BOT_STOPPED
        
        result = await self.send_alert(
            alert_type,
            title,
            body,
            data,
            user_id
        )
        
        # Also send via Telegram-specific method if enabled
        if self.telegram.is_enabled():
            await self.telegram.send_bot_alert(bot_name, status, message)
        
        # Also send via WebPush-specific method
        await self.webpush.send_bot_notification(user_id, bot_name, status)
        
        return result
    
    async def send_price_alert(
        self,
        symbol: str,
        price: float,
        threshold: float,
        direction: str = "above",
        user_id: str = "default"
    ) -> Dict[str, bool]:
        """Send a price threshold alert."""
        title = f"Price Alert: {symbol}"
        message = f"Price reached ${price:,.2f} ({direction} threshold: ${threshold:,.2f})"
        
        data = {
            "symbol": symbol,
            "price": price,
            "threshold": threshold,
            "direction": direction
        }
        
        result = await self.send_alert(
            AlertType.PRICE_ALERT,
            title,
            message,
            data,
            user_id
        )
        
        # Also send via Telegram-specific method if enabled
        if self.telegram.is_enabled():
            await self.telegram.send_price_alert(symbol, price, threshold, direction)
        
        # Also send via WebPush-specific method
        await self.webpush.send_price_notification(user_id, symbol, price, threshold)
        
        return result
    
    async def send_error_alert(
        self,
        error_type: str,
        error_message: str,
        user_id: str = "default"
    ) -> Dict[str, bool]:
        """Send an error alert."""
        title = f"Error: {error_type}"
        message = error_message
        
        data = {
            "error_type": error_type,
            "error_message": error_message
        }
        
        result = await self.send_alert(
            AlertType.ERROR,
            title,
            message,
            data,
            user_id
        )
        
        # Also send via Telegram-specific method if enabled
        if self.telegram.is_enabled():
            await self.telegram.send_error_alert(error_type, error_message)
        
        return result
    
    async def send_daily_summary(
        self,
        summary_data: Dict[str, Any],
        user_id: str = "default"
    ) -> Dict[str, bool]:
        """Send a daily trading summary."""
        title = "Daily Trading Summary"
        message = f"""
Total Trades: {summary_data.get('total_trades', 0)}
Winning Trades: {summary_data.get('winning_trades', 0)}
Losing Trades: {summary_data.get('losing_trades', 0)}
Total PnL: ${summary_data.get('total_pnl', 0):,.2f}
Win Rate: {summary_data.get('win_rate', 0):.1f}%
"""
        
        result = await self.send_alert(
            AlertType.DAILY_SUMMARY,
            title,
            message.strip(),
            summary_data,
            user_id
        )
        
        # Also send via Telegram-specific method if enabled
        if self.telegram.is_enabled():
            await self.telegram.send_daily_summary(summary_data)
        
        return result
    
    def get_alert_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get recent alert history."""
        return self.alert_history[-limit:]
    
    def get_status(self) -> Dict[str, Any]:
        """Get status of all alert channels."""
        return {
            "telegram": {
                "enabled": self.telegram.is_enabled(),
                "configured": bool(self.telegram.bot_token and self.telegram.chat_id)
            },
            "webpush": {
                "enabled": self.webpush.is_enabled(),
                "subscriptions": len(self.webpush.get_all_subscriptions()),
                "vapid_configured": bool(self.webpush.vapid_public_key)
            }
        }

# Global instance
alerts_manager = AlertsManager()

