"""FastAPI application entry point for ToneMirror backend."""

from contextlib import asynccontextmanager
from collections.abc import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.router import api_router
from app.config import settings
from app.database.session import init_db
from app.logging_config import get_logger, setup_logging
from app.schemas.common import ErrorDetail, ErrorResponse
from app.services.rule_service import rule_service

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application startup and shutdown lifecycle."""
    setup_logging()
    logger.info("Starting ToneMirror API (mode=%s, env=%s)", settings.APP_MODE, settings.APP_ENV)

    # Initialize database
    await init_db()
    logger.info("Database initialized")

    # Load rule files
    rule_service.load_rules()
    logger.info("Rule engine loaded")

    yield

    logger.info("Shutting down ToneMirror API")


app = FastAPI(
    title="语镜 ToneMirror API",
    description="Chinese text pragmatics risk analysis service",
    version="0.1.0",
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

# Include API routes
app.include_router(api_router)


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Catch all unhandled exceptions and return a structured error response."""
    logger.error("Unhandled exception: %s", exc, exc_info=True)
    error_response = ErrorResponse(
        error=ErrorDetail(
            code="INTERNAL_ERROR",
            message="An unexpected error occurred. Please try again.",
            request_id=None,
        )
    )
    return JSONResponse(
        status_code=500,
        content=error_response.model_dump(),
    )


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
    """Handle value errors (validation, parsing, etc.)."""
    logger.warning("Value error: %s", exc)
    error_response = ErrorResponse(
        error=ErrorDetail(
            code="VALIDATION_ERROR",
            message=str(exc),
            request_id=None,
        )
    )
    return JSONResponse(
        status_code=422,
        content=error_response.model_dump(),
    )
