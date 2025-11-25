"""Alerts routes for managing notifications."""
from fastapi import APIRouter, HTTPException, Body, Query
from typing import Dict, Any, Optional
import logging
import sys
import os

# Add backend directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.alerts_manager import alerts_manager, AlertType
from services.webpush_service import webpush_service
from services.telegram_service import telegram_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["alerts"])

@router.get("/alerts/status")
async def get_alerts_status():
    """Get status of all alert channels."""
    return alerts_manager.get_status()

@router.get("/alerts/history")
async def get_alert_history(limit: int = Query(100, ge=1, le=1000)):
    """Get alert history."""
    return {
        "alerts": alerts_manager.get_alert_history(limit),
        "total": len(alerts_manager.alert_history)
    }

@router.post("/alerts/test")
async def test_alert(
    channel: str = Body(..., description="Channel: 'telegram', 'webpush', or 'all'"),
    user_id: str = Body("default", description="User ID for Web Push")
):
    """Send a test alert."""
    title = "Test Alert"
    message = "This is a test notification from the trading bot."
    
    result = {}
    
    if channel in ["telegram", "all"]:
        if telegram_service.is_enabled():
            result["telegram"] = await telegram_service.send_message(f"<b>{title}</b>\n\n{message}")
        else:
            result["telegram"] = False
            result["telegram_error"] = "Telegram is not enabled"
    
    if channel in ["webpush", "all"]:
        result["webpush"] = await webpush_service.send_notification(user_id, title, message)
    
    return {
        "success": True,
        "result": result
    }

@router.post("/alerts/webpush/subscribe")
async def subscribe_webpush(
    user_id: str = Body(..., description="User identifier"),
    subscription: Dict[str, Any] = Body(..., description="Push subscription object from browser")
):
    """Subscribe to Web Push notifications."""
    success = webpush_service.add_subscription(user_id, subscription)
    if success:
        return {
            "success": True,
            "message": "Subscription added successfully"
        }
    else:
        raise HTTPException(status_code=400, detail="Failed to add subscription")

@router.delete("/alerts/webpush/subscribe")
async def unsubscribe_webpush(
    user_id: str = Query(..., description="User identifier")
):
    """Unsubscribe from Web Push notifications."""
    success = webpush_service.remove_subscription(user_id)
    if success:
        return {
            "success": True,
            "message": "Subscription removed successfully"
        }
    else:
        raise HTTPException(status_code=404, detail="Subscription not found")

@router.get("/alerts/webpush/vapid-key")
async def get_vapid_key():
    """Get VAPID public key for Web Push."""
    key = webpush_service.get_vapid_public_key()
    if not key:
        return {
            "vapid_public_key": None,
            "message": "VAPID keys not configured. Set VAPID_PUBLIC_KEY and VAPID_PRIVATE_KEY in .env"
        }
    return {
        "vapid_public_key": key
    }

@router.post("/alerts/send")
async def send_custom_alert(
    alert_type: str = Body(..., description="Alert type"),
    title: str = Body(..., description="Alert title"),
    message: str = Body(..., description="Alert message"),
    data: Optional[Dict[str, Any]] = Body(None, description="Additional data"),
    user_id: str = Body("default", description="User ID for Web Push")
):
    """Send a custom alert."""
    try:
        alert_type_enum = AlertType(alert_type)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid alert type. Must be one of: {[e.value for e in AlertType]}")
    
    result = await alerts_manager.send_alert(
        alert_type_enum,
        title,
        message,
        data,
        user_id
    )
    
    return {
        "success": True,
        "result": result
    }

