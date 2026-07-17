"""Comparison API endpoint."""

from fastapi import APIRouter

from app.logging_config import generate_request_id, get_logger
from app.schemas.compare import CompareRequest, CompareResult
from app.services.comparison_service import compare

logger = get_logger(__name__)
router = APIRouter()


@router.post("/compare", response_model=CompareResult)
async def compare_texts(request: CompareRequest) -> CompareResult:
    """Compare original and rewritten text, returning diff segments."""
    request_id = generate_request_id()
    logger.info(
        "Compare started",
        extra={
            "request_id": request_id,
            "original_length": len(request.original),
            "rewritten_length": len(request.rewritten),
        },
    )

    result = compare(original=request.original, rewritten=request.rewritten)

    logger.info("Compare completed", extra={"request_id": request_id})
    return result
