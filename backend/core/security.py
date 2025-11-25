"""Security utilities and middleware."""
from fastapi import Request, status
from fastapi.responses import JSONResponse
import time
import logging
from typing import Dict
from collections import defaultdict

logger = logging.getLogger(__name__)

# Simple in-memory rate limiter (use Redis in production)
_rate_limit_store: Dict[str, list] = defaultdict(list)

def rate_limit(max_requests: int = 100, window_seconds: int = 60):
    """
    Simple rate limiting decorator.
    
    Args:
        max_requests: Maximum requests allowed
        window_seconds: Time window in seconds
    """
    def decorator(func):
        async def wrapper(request: Request, *args, **kwargs):
            client_ip = request.client.host if request.client else "unknown"
            current_time = time.time()
            
            # Clean old entries
            _rate_limit_store[client_ip] = [
                timestamp for timestamp in _rate_limit_store[client_ip]
                if current_time - timestamp < window_seconds
            ]
            
            # Check rate limit
            if len(_rate_limit_store[client_ip]) >= max_requests:
                logger.warning(f"Rate limit exceeded for {client_ip}")
                return JSONResponse(
                    status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                    content={
                        "success": False,
                        "error": "Rate limit exceeded. Please try again later."
                    }
                )
            
            # Add current request
            _rate_limit_store[client_ip].append(current_time)
            
            return await func(request, *args, **kwargs)
        return wrapper
    return decorator

async def security_headers_middleware(request: Request, call_next):
    """Add security headers to responses."""
    response = await call_next(request)
    
    # Security headers
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    
    # Remove server header (if it exists)
    if "server" in response.headers:
        del response.headers["server"]
    
    return response

def validate_api_key(api_key: str) -> bool:
    """Validate API key format (basic validation)."""
    if not api_key:
        return False
    if len(api_key) < 20:  # Basic length check
        return False
    return True

def sanitize_input(text: str, max_length: int = 1000) -> str:
    """Sanitize user input."""
    if not text:
        return ""
    # Remove null bytes and limit length
    sanitized = text.replace("\x00", "").strip()
    if len(sanitized) > max_length:
        sanitized = sanitized[:max_length]
    return sanitized

