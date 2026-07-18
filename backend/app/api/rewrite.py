"""Rewrite and transform API endpoints."""

from fastapi import APIRouter, Request

from app.logging_config import generate_request_id, get_logger
from app.schemas.rewrite import (
    RewriteAllResult,
    RewriteRequest,
    TransformRequest,
    TransformResult,
)
from app.services import fallback_service, rewrite_service
from app.services.mock_service import mock_transform

logger = get_logger(__name__)
router = APIRouter()


@router.post("/rewrite", response_model=RewriteAllResult)
async def rewrite(request: RewriteRequest, http_request: Request) -> RewriteAllResult:
    """Generate rewrites for all three modes at once."""
    request_id = getattr(http_request.state, "request_id", None) or generate_request_id()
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
async def transform(request: TransformRequest, http_request: Request) -> TransformResult:
    """Apply a specific transformation tool to a text span."""
    request_id = getattr(http_request.state, "request_id", None) or generate_request_id()
    logger.info(
        "Transform started",
        extra={
            "request_id": request_id,
            "tool": request.tool,
            "text_length": len(request.text),
        },
    )

    if fallback_service.should_use_llm():
        try:
            from app.services.llm_rewrite_service import transform_with_llm

            raw = await transform_with_llm(
                text=request.text,
                tool=request.tool,
                span=request.span,
                start=request.start,
                end=request.end,
            )
            result = TransformResult.model_validate(raw)
        except Exception as exc:
            logger.warning("LLM transform failed, falling back to mock: %s", exc)
            result = mock_transform(
                text=request.text,
                tool=request.tool,
                span=request.span,
                start=request.start,
                end=request.end,
            )
    else:
        result = mock_transform(
            text=request.text,
            tool=request.tool,
            span=request.span,
            start=request.start,
            end=request.end,
        )

    logger.info("Transform completed", extra={"request_id": request_id})
    return result
