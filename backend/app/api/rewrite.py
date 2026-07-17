"""Rewrite and transform API endpoints."""

from fastapi import APIRouter

from app.logging_config import generate_request_id, get_logger
from app.schemas.rewrite import (
    RewriteAllResult,
    RewriteRequest,
    TransformRequest,
    TransformResult,
)
from app.services import rewrite_service
from app.services.mock_service import mock_transform

logger = get_logger(__name__)
router = APIRouter()


@router.post("/rewrite", response_model=RewriteAllResult)
async def rewrite(request: RewriteRequest) -> RewriteAllResult:
    """Generate rewrites for all three modes at once."""
    request_id = generate_request_id()
    logger.info(
        "Rewrite started",
        extra={"request_id": request_id, "text_length": len(request.text)},
    )

    result = await rewrite_service.rewrite_all(
        text=request.text,
        analysis=request.analysis_result,
    )

    logger.info("Rewrite completed", extra={"request_id": request_id})
    return result


@router.post("/transform", response_model=TransformResult)
async def transform(request: TransformRequest) -> TransformResult:
    """Apply a specific transformation tool to a text span."""
    request_id = generate_request_id()
    logger.info(
        "Transform started",
        extra={
            "request_id": request_id,
            "tool": request.tool,
            "text_length": len(request.text),
        },
    )

    # For now, always use mock transform (LLM transform can be added later)
    result = mock_transform(
        text=request.text,
        tool=request.tool,
        span=request.span,
        start=request.start,
        end=request.end,
    )

    logger.info("Transform completed", extra={"request_id": request_id})
    return result
