"""FastAPI application entry point for ToneMirror backend."""

import uuid
from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.api.router import api_router
from app.config import settings
from app.database.session import init_db
from app.exceptions import (
    LLMError,
    LLMRequestError,
    LLMTimeoutError,
    LLMValidationError,
)
from app.logging_config import get_logger, setup_logging
from app.schemas.common import ErrorDetail, ErrorResponse
from app.services.rule_service import rule_service

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application startup and shutdown lifecycle."""
    setup_logging()

    # Validate configuration before anything else
    settings.validate()

    logger.info(
        "Starting ToneMirror API (configured_mode=%s, active_mode=%s, llm=%s, env=%s)",
        settings.APP_MODE,
        settings.active_mode,
        settings.llm_configured,
        settings.APP_ENV,
    )

    if settings.active_mode == "fallback":
        logger.warning(
            "LLM not configured for mode '%s'; running in fallback (mock) mode. "
            "Set LLM_BASE_URL, LLM_API_KEY, LLM_MODEL to enable real analysis.",
            settings.APP_MODE,
        )

    # Initialize database
    await init_db()
    logger.info("Database initialized")

    # Load rule files
    rule_service.load_rules()
    logger.info("Rule engine loaded")

    # Initialize LLM client manager if configured
    if settings.active_mode != "mock":
        try:
            from app.services.llm_client_manager import get_client
            await get_client()
            logger.info("LLM client manager initialized")
        except Exception as exc:
            logger.warning("LLM client initialization deferred: %s", exc)

    yield

    # Shutdown: close LLM client
    try:
        from app.services.llm_client_manager import close_client
        await close_client()
    except Exception:
        pass

    logger.info("Shutting down ToneMirror API")


app = FastAPI(
    title="语镜 ToneMirror API",
    description="Chinese text pragmatics risk analysis service",
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_ORIGIN],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class RequestIDMiddleware(BaseHTTPMiddleware):
    """Generate a unique request ID per request and attach it to response headers."""

    async def dispatch(self, request: Request, call_next):
        request_id = str(uuid.uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response


app.add_middleware(RequestIDMiddleware)

from app.middleware.admin_security import AdminSecurityMiddleware

app.add_middleware(AdminSecurityMiddleware)

# Include API routes
app.include_router(api_router)


def _get_request_id(request: Request) -> str | None:
    """Extract the request_id from request state if available."""
    return getattr(request.state, "request_id", None)


# ---------------------------------------------------------------------------
# Global exception handlers (new hierarchy)
# ---------------------------------------------------------------------------


@app.exception_handler(LLMTimeoutError)
async def llm_timeout_handler(request: Request, exc: LLMTimeoutError) -> JSONResponse:
    """Handle LLM timeout errors → 504."""
    request_id = _get_request_id(request)
    logger.warning("LLM timeout: %s", exc, extra={"request_id": request_id})
    error_response = ErrorResponse(
        error=ErrorDetail(
            code="LLM_TIMEOUT",
            message="语言模型请求超时，请稍后重试或切换为演示模式。",
            request_id=request_id,
        )
    )
    return JSONResponse(status_code=504, content=error_response.model_dump())


@app.exception_handler(LLMRequestError)
async def llm_request_handler(request: Request, exc: LLMRequestError) -> JSONResponse:
    """Handle LLM HTTP errors → 502."""
    request_id = _get_request_id(request)
    logger.warning("LLM request error (HTTP %s): %s", exc.status_code, exc, extra={"request_id": request_id})
    error_response = ErrorResponse(
        error=ErrorDetail(
            code="LLM_REQUEST_ERROR",
            message=f"语言模型服务异常（{exc.status_code or 'unknown'}），请稍后重试。",
            request_id=request_id,
        )
    )
    return JSONResponse(status_code=502, content=error_response.model_dump())


@app.exception_handler(LLMValidationError)
async def llm_validation_handler(request: Request, exc: LLMValidationError) -> JSONResponse:
    """Handle LLM response validation failures → 502."""
    request_id = _get_request_id(request)
    logger.warning("LLM validation error: %s", exc, extra={"request_id": request_id})
    error_response = ErrorResponse(
        error=ErrorDetail(
            code="LLM_RESPONSE_INVALID",
            message="语言模型返回的结果格式异常，已尝试自动修复但未成功。",
            request_id=request_id,
        )
    )
    return JSONResponse(status_code=502, content=error_response.model_dump())


@app.exception_handler(LLMError)
async def llm_generic_handler(request: Request, exc: LLMError) -> JSONResponse:
    """Handle any other LLM error → 502."""
    request_id = _get_request_id(request)
    logger.warning("LLM error: %s", exc, extra={"request_id": request_id})
    error_response = ErrorResponse(
        error=ErrorDetail(
            code="LLM_ERROR",
            message="语言模型服务暂时不可用，请稍后重试或切换为演示模式。",
            request_id=request_id,
        )
    )
    return JSONResponse(status_code=502, content=error_response.model_dump())


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
    """Handle value errors (validation, parsing, etc.)."""
    request_id = _get_request_id(request)
    logger.warning("Value error: %s", exc, extra={"request_id": request_id})
    error_response = ErrorResponse(
        error=ErrorDetail(
            code="VALIDATION_ERROR",
            message=str(exc),
            request_id=request_id,
        )
    )
    return JSONResponse(status_code=422, content=error_response.model_dump())


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch all unhandled exceptions."""
    request_id = _get_request_id(request)
    logger.error("Unhandled exception: %s", exc, exc_info=True, extra={"request_id": request_id})
    error_response = ErrorResponse(
        error=ErrorDetail(
            code="INTERNAL_ERROR",
            message="服务内部发生未预期错误。请重试；如持续出现，请提供请求 ID 以便定位。",
            request_id=request_id,
        )
    )
    return JSONResponse(status_code=500, content=error_response.model_dump())
