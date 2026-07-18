"""Admin API security middleware.

Provides:
- Local-only access restriction (127.0.0.1, ::1, localhost)
- Optional admin token via X-Admin-Token header
- Content-Type validation for write operations
"""

from __future__ import annotations

import ipaddress

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse

from app.config import settings
from app.logging_config import get_logger

logger = get_logger(__name__)

# Local addresses that are always allowed
_LOCAL_ADDRESSES = {"127.0.0.1", "::1", "localhost"}

# Private IP ranges
_PRIVATE_NETWORKS = [
    ipaddress.ip_network("127.0.0.0/8"),
    ipaddress.ip_network("10.0.0.0/8"),
    ipaddress.ip_network("172.16.0.0/12"),
    ipaddress.ip_network("192.168.0.0/16"),
    ipaddress.ip_network("::1/128"),
    ipaddress.ip_network("fc00::/7"),
    ipaddress.ip_network("fe80::/10"),
]


def _get_client_ip(request: Request) -> str:
    """Extract client IP from request."""
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


def _is_local_address(ip: str) -> bool:
    """Check if an IP address is local."""
    if ip in _LOCAL_ADDRESSES:
        return True
    try:
        addr = ipaddress.ip_address(ip)
        return any(addr in net for net in _PRIVATE_NETWORKS)
    except ValueError:
        return False


class AdminSecurityMiddleware(BaseHTTPMiddleware):
    """Security middleware for /api/admin/* endpoints."""

    async def dispatch(self, request: Request, call_next):
        # Only apply to admin endpoints
        path = request.url.path
        if not path.startswith("/api/admin/"):
            return await call_next(request)

        client_ip = _get_client_ip(request)

        # 1. Local-only access check
        if settings.LLM_ADMIN_LOCAL_ONLY:
            if not _is_local_address(client_ip):
                logger.warning(
                    "Admin API access denied from non-local IP: %s", client_ip
                )
                return JSONResponse(
                    status_code=403,
                    content={
                        "error": {
                            "code": "ADMIN_ACCESS_DENIED",
                            "message": "管理接口仅限本地访问。",
                        }
                    },
                )

        # 2. Admin token check (if configured)
        if settings.LLM_ADMIN_TOKEN:
            token = request.headers.get("X-Admin-Token", "")
            if token != settings.LLM_ADMIN_TOKEN:
                logger.warning(
                    "Admin API access denied: invalid token from %s", client_ip
                )
                return JSONResponse(
                    status_code=401,
                    content={
                        "error": {
                            "code": "ADMIN_TOKEN_REQUIRED",
                            "message": "请提供有效的管理令牌 (X-Admin-Token)。",
                        }
                    },
                )

        # 3. Content-Type check for write operations
        if request.method in ("POST", "PUT", "PATCH"):
            content_type = request.headers.get("Content-Type", "")
            if "application/json" not in content_type:
                return JSONResponse(
                    status_code=415,
                    content={
                        "error": {
                            "code": "INVALID_CONTENT_TYPE",
                            "message": "写操作必须使用 application/json。",
                        }
                    },
                )

        return await call_next(request)
