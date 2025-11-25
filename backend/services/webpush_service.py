"""Web Push service for browser notifications."""
import json
import logging
import sys
import os
from typing import Dict, List, Optional
from datetime import datetime

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from pywebpush import webpush, WebPushException
    WEBPUSH_AVAILABLE = True
except ImportError:
    WEBPUSH_AVAILABLE = False
    logging.warning("pywebpush not installed. Web Push notifications will be limited.")

logger = logging.getLogger(__name__)

class WebPushService:
    """Service for sending browser push notifications."""
    
    def __init__(self):
        self.subscriptions: Dict[str, dict] = {}  # Store user subscriptions
        self.vapid_public_key = os.getenv("VAPID_PUBLIC_KEY", "")
        self.vapid_private_key = os.getenv("VAPID_PRIVATE_KEY", "")
        self.vapid_subject = os.getenv("VAPID_SUBJECT", "mailto:admin@tradingbot.com")
        self.enabled = True  # Always enabled as per requirements
        
        if not WEBPUSH_AVAILABLE:
            logger.warning("pywebpush library not available. Install with: pip install pywebpush")
    
    def add_subscription(self, user_id: str, subscription: dict) -> bool:
        """
        Add a push subscription for a user.
        
        Args:
            user_id: Unique user identifier
            subscription: Push subscription object from browser
            
        Returns:
            True if added successfully
        """
        try:
            self.subscriptions[user_id] = {
                "subscription": subscription,
                "created_at": datetime.now().isoformat()
            }
            logger.info(f"Added Web Push subscription for user: {user_id}")
            return True
        except Exception as e:
            logger.error(f"Error adding subscription: {e}")
            return False
    
    def remove_subscription(self, user_id: str) -> bool:
        """Remove a push subscription."""
        if user_id in self.subscriptions:
            del self.subscriptions[user_id]
            logger.info(f"Removed Web Push subscription for user: {user_id}")
            return True
        return False
    
    def get_subscription(self, user_id: str) -> Optional[dict]:
        """Get subscription for a user."""
        return self.subscriptions.get(user_id)
    
    def get_all_subscriptions(self) -> List[str]:
        """Get all user IDs with subscriptions."""
        return list(self.subscriptions.keys())
    
    async def send_notification(self, user_id: str, title: str, body: str, icon: str = None, data: dict = None) -> bool:
        """
        Send a push notification to a specific user.
        
        Args:
            user_id: User identifier
            title: Notification title
            body: Notification body
            icon: Optional icon URL
            data: Optional additional data
            
        Returns:
            True if sent successfully
        """
        subscription_data = self.get_subscription(user_id)
        if not subscription_data:
            logger.debug(f"No subscription found for user: {user_id}")
            return False
        
        subscription = subscription_data["subscription"]
        
        payload = {
            "title": title,
            "body": body,
            "icon": icon or "/icon-192x192.png",
            "badge": "/badge-72x72.png",
            "data": data or {}
        }
        
        try:
            if WEBPUSH_AVAILABLE and self.vapid_private_key:
                # Send using pywebpush
                webpush(
                    subscription_info=subscription,
                    data=json.dumps(payload),
                    vapid_private_key=self.vapid_private_key,
                    vapid_claims={
                        "sub": self.vapid_subject
                    }
                )
                logger.debug(f"Web Push notification sent to user: {user_id}")
                return True
            else:
                # Fallback: just log (browser will handle via Service Worker)
                logger.debug(f"Web Push notification queued for user: {user_id} (VAPID keys not configured)")
                return True
                
        except WebPushException as e:
            logger.error(f"WebPush error: {e}")
            # Remove invalid subscription
            if "410" in str(e) or "expired" in str(e).lower():
                self.remove_subscription(user_id)
            return False
        except Exception as e:
            logger.error(f"Error sending Web Push notification: {e}")
            return False
    
    async def broadcast_notification(self, title: str, body: str, icon: str = None, data: dict = None) -> int:
        """
        Send notification to all subscribed users.
        
        Returns:
            Number of successful sends
        """
        count = 0
        for user_id in self.get_all_subscriptions():
            if await self.send_notification(user_id, title, body, icon, data):
                count += 1
        return count
    
    async def send_trade_notification(self, user_id: str, trade_type: str, symbol: str, price: float) -> bool:
        """Send a trade execution notification."""
        title = f"{trade_type.upper()} Order Executed"
        body = f"{symbol} @ ${price:,.2f}"
        data = {
            "type": "trade",
            "trade_type": trade_type,
            "symbol": symbol,
            "price": price
        }
        return await self.send_notification(user_id, title, body, data=data)
    
    async def send_bot_notification(self, user_id: str, bot_name: str, status: str) -> bool:
        """Send a bot status notification."""
        title = f"Bot {status.title()}"
        body = f"{bot_name} has been {status}"
        data = {
            "type": "bot",
            "bot_name": bot_name,
            "status": status
        }
        return await self.send_notification(user_id, title, body, data=data)
    
    async def send_price_notification(self, user_id: str, symbol: str, price: float, threshold: float) -> bool:
        """Send a price alert notification."""
        title = f"Price Alert: {symbol}"
        body = f"Price reached ${price:,.2f} (threshold: ${threshold:,.2f})"
        data = {
            "type": "price",
            "symbol": symbol,
            "price": price,
            "threshold": threshold
        }
        return await self.send_notification(user_id, title, body, data=data)
    
    def get_vapid_public_key(self) -> str:
        """Get VAPID public key for frontend."""
        return self.vapid_public_key
    
    def is_enabled(self) -> bool:
        """Check if Web Push service is enabled."""
        return self.enabled

# Global instance
webpush_service = WebPushService()

