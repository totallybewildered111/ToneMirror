"""Feedback API endpoint."""

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import FeedbackRecord
from app.database.session import get_db
from app.logging_config import generate_request_id, get_logger
from pydantic import BaseModel, Field

logger = get_logger(__name__)
router = APIRouter()


class FeedbackRequest(BaseModel):
    """User feedback on an analysis result."""

    analysis_id: str
    semantic_score: int = Field(ge=1, le=5)
    naturalness_score: int = Field(ge=1, le=5)
    risk_score: int = Field(ge=1, le=5)
    over_sanitization_score: int = Field(ge=1, le=5)
    comment: str | None = None


@router.post("/feedback")
async def submit_feedback(
    request: FeedbackRequest,
    http_request: Request,
    db: AsyncSession = Depends(get_db),
) -> dict[str, str]:
    """Submit user feedback for a given analysis result."""
    request_id = getattr(http_request.state, "request_id", None) or generate_request_id()
    logger.info(
        "Feedback submitted",
        extra={
            "request_id": request_id,
            "analysis_id": request.analysis_id,
        },
    )

    try:
        record = FeedbackRecord(
            analysis_id=request.analysis_id,
            semantic_score=request.semantic_score,
            naturalness_score=request.naturalness_score,
            risk_score=request.risk_score,
            over_sanitization_score=request.over_sanitization_score,
            comment=request.comment,
        )
        db.add(record)
        await db.commit()
    except Exception as db_err:
        logger.error(
            "Failed to persist feedback record: %s",
            db_err,
            extra={"request_id": request_id},
        )
        raise HTTPException(
            status_code=500,
            detail="反馈保存失败，请稍后重试",
        )

    return {"message": "反馈已提交"}
