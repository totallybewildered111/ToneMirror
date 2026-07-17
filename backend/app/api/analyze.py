"""Analysis API endpoint."""

import json
import time

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import AnalysisRecord
from app.database.session import get_db
from app.logging_config import generate_request_id, get_logger
from app.schemas.analyze import AnalysisRequest, AnalysisResult
from app.services import analysis_service
from app.utils.privacy_utils import sanitize_text_for_log

logger = get_logger(__name__)
router = APIRouter()


@router.post("/analyze", response_model=AnalysisResult)
async def analyze(request: AnalysisRequest, db: AsyncSession = Depends(get_db)) -> AnalysisResult:
    """Run pragmatics risk analysis on the provided text."""
    request_id = generate_request_id()
    start_time = time.monotonic()

    logger.info(
        "Analysis started",
        extra={
            "request_id": request_id,
            "text_length": len(request.text),
            "scene": request.scene.value,
        },
    )

    result = await analysis_service.analyze(request)

    # Persist to database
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

    duration_ms = round((time.monotonic() - start_time) * 1000, 1)
    logger.info(
        "Analysis completed",
        extra={
            "request_id": request_id,
            "text_length": len(request.text),
            "scene": request.scene.value,
            "duration_ms": duration_ms,
        },
    )

    return result
