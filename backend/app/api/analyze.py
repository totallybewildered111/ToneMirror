"""Analysis API endpoint."""

import hashlib
import time

from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import AnalysisRecord
from app.database.session import get_db
from app.logging_config import generate_request_id, get_logger
from app.schemas.analyze import AnalysisRequest, AnalysisResult
from app.services import analysis_service
from app.services import execution_context

logger = get_logger(__name__)
router = APIRouter()


def _text_hash_prefix(text: str) -> str:
    """Return a short hash prefix for logging (never the full text)."""
    return hashlib.sha256(text.encode()).hexdigest()[:8]


@router.post("/analyze", response_model=AnalysisResult)
async def analyze(
    request: AnalysisRequest,
    http_request: Request,
    db: AsyncSession = Depends(get_db),
) -> AnalysisResult:
    """Run pragmatics risk analysis on the provided text."""
    request_id = getattr(http_request.state, "request_id", None) or generate_request_id()
    start_time = time.monotonic()
    execution_context.begin(request_id)

    logger.info(
        "Analysis started",
        extra={
            "request_id": request_id,
            "text_length": len(request.text),
            "text_hash_prefix": _text_hash_prefix(request.text),
            "scene": request.scene.value,
            "active_mode": request_id,  # placeholder, actual mode logged in result
        },
    )

    result = await analysis_service.analyze(request, request_id=request_id)

    # Persist to database (non-fatal if it fails)
    try:
        record = AnalysisRecord(
            id=result.analysis_id,
            request_id=request_id,
            scene=request.scene.value,
            audience=request.audience.value,
            relationship=request.relationship.value,
            text_length=len(request.text),
            risk_level=result.risk_level,
            risk_score=result.risk_score,
            analysis_json=result.model_dump_json(),
        )
        db.add(record)
        await db.commit()
    except Exception as db_err:
        # A failed flush leaves the session in PendingRollbackError state.  The
        # request must still return its valid analysis because persistence is
        # explicitly non-fatal.
        await db.rollback()
        logger.warning(
            "Failed to persist analysis record: %s",
            db_err,
            extra={"request_id": request_id},
        )

    duration_ms = round((time.monotonic() - start_time) * 1000, 1)
    logger.info(
        "Analysis completed",
        extra={
            "request_id": request_id,
            "duration_ms": duration_ms,
            "source_mode": result.source_mode,
            "risk_score": result.risk_score,
            "risk_items_count": len(result.risk_items),
        },
    )

    return result
