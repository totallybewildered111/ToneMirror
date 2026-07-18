"""Consistency review service: validates rewrite quality after generation.

After each rewrite is generated, this service performs a separate LLM call
to check:
    - Semantic preservation
    - Stance preservation
    - Emotion preservation
    - New facts detection
    - Over-sanitization detection
    - AI-speak detection

If the review finds critical issues (semantic_preservation < 0.75,
stance_preservation < 0.75, new_facts_added == true, or
over_sanitization > 0.65), the rewrite is regenerated ONCE.
"""

from __future__ import annotations

import time

from pydantic import ValidationError

from app.config import settings
from app.exceptions import LLMError, LLMResponseFormatError, LLMValidationError
from app.logging_config import get_logger
from app.prompts.consistency_prompt import build_consistency_prompt
from app.prompts.review_prompt import build_json_repair_prompt
from app.schemas.analyze import AnalysisResult
from app.schemas.rewrite import ConsistencyReviewResult, RewriteResult
from app.utils.json_utils import extract_json_from_text, LLMJSONError

logger = get_logger(__name__)


# Thresholds that trigger regeneration
_REGEN_THRESHOLDS = {
    "semantic_preservation": 0.75,
    "stance_preservation": 0.75,
    "over_sanitization_max": 0.65,
}


async def review_rewrite(
    original_text: str,
    analysis: AnalysisResult,
    rewrite: RewriteResult,
) -> ConsistencyReviewResult:
    """Run a consistency review on a rewrite result.

    Returns a ConsistencyReviewResult with the review scores.
    On failure, returns a heuristic-based fallback review.
    """
    if not settings.LLM_ENABLE_CONSISTENCY_REVIEW:
        logger.info("Consistency review disabled, returning heuristic scores")
        return _heuristic_review(rewrite)

    try:
        review = await _call_consistency_review(
            original_text, analysis, rewrite.mode, rewrite.text,
        )
        return review
    except LLMError as exc:
        logger.warning("Consistency review failed, using heuristic: %s", exc)
        return _heuristic_review(rewrite, review_completed=False)


def needs_regeneration(review: ConsistencyReviewResult) -> bool:
    """Check whether a rewrite needs to be regenerated based on review results."""
    if not review.review_completed:
        return False  # Don't regen if review didn't complete

    if review.semantic_preservation < _REGEN_THRESHOLDS["semantic_preservation"]:
        return True
    if review.stance_preservation < _REGEN_THRESHOLDS["stance_preservation"]:
        return True
    if review.new_facts_added:
        return True
    if review.over_sanitization > _REGEN_THRESHOLDS["over_sanitization_max"]:
        return True
    return False


def apply_review_to_rewrite(
    rewrite: RewriteResult,
    review: ConsistencyReviewResult,
) -> RewriteResult:
    """Update rewrite quality scores with the review results.

    Also adds review findings to warnings.
    """
    new_quality = rewrite.quality.model_copy(update={
        "semantic_preservation": review.semantic_preservation,
        "stance_preservation": review.stance_preservation,
        "emotion_preservation": review.emotion_preservation,
        "risk_reduction": review.risk_reduction,
        "naturalness": review.naturalness,
        "over_sanitization": review.over_sanitization,
    })

    warnings = list(rewrite.warnings)
    if review.problems:
        warnings.extend(review.problems)
    if review.missing_core_information:
        warnings.append(
            f"核心信息可能遗漏: {', '.join(review.missing_core_information)}"
        )
    if review.new_facts_added:
        warnings.append("改写中可能新增了原文不存在的信息")
    if review.over_sanitization > 0.5:
        warnings.append("改写可能存在过度净化，部分表达力度被削弱")

    return rewrite.model_copy(update={
        "quality": new_quality,
        "warnings": warnings,
    })


# ---------------------------------------------------------------------------
# Internal
# ---------------------------------------------------------------------------

async def _call_consistency_review(
    original_text: str,
    analysis: AnalysisResult,
    rewrite_mode: str,
    rewrite_text: str,
) -> ConsistencyReviewResult:
    """Call LLM for consistency review."""
    from app.services.llm_client_manager import get_client
    client = await get_client()

    # Build a compact analysis summary
    analysis_summary = {
        "core_intent": analysis.core_intent,
        "core_facts": analysis.core_facts,
        "emotion": analysis.emotion.model_dump() if hasattr(analysis.emotion, 'model_dump') else analysis.emotion,
        "user_position": analysis.user_position,
        "risk_count": len(analysis.risk_items),
        "risk_types": [ri.type for ri in analysis.risk_items],
    }

    messages = build_consistency_prompt(
        original_text=original_text,
        analysis_summary=analysis_summary,
        rewrite_mode=rewrite_mode,
        rewrite_text=rewrite_text,
    )

    try:
        started = time.monotonic()
        raw_json = await client.generate_json(
            system_prompt=messages[0]["content"],
            user_prompt=messages[1]["content"],
        )
        from app.services import execution_context, llm_diagnostics_service
        execution_context.increment("consistency_review")
        llm_diagnostics_service.record_call(
            request_id=execution_context.request_id(), operation="consistency_review",
            model=client._model, api_style=client._api_style, success=True,
            latency_ms=round((time.monotonic() - started) * 1000),
        )
    except LLMResponseFormatError as exc:
        if not exc.raw_output:
            raise LLMValidationError(
                f"Consistency review returned no final content: {exc}"
            ) from exc
        # Try repair
        import json
        from app.prompts.consistency_prompt import get_consistency_json_schema
        repair_messages = build_json_repair_prompt(
            raw_output=exc.raw_output or "",
            target_schema=get_consistency_json_schema(),
            error_detail=str(exc)[:1000],
        )
        try:
            raw_json = await client.generate_json(
                system_prompt=repair_messages[0]["content"],
                user_prompt=repair_messages[1]["content"],
            )
        except LLMError as second_error:
            raise LLMValidationError(
                f"Consistency review JSON repair failed: {second_error}"
            ) from second_error

    # Validate
    try:
        return ConsistencyReviewResult.model_validate(raw_json)
    except ValidationError as exc:
        raise LLMValidationError(
            f"Consistency review validation failed: {exc}"
        ) from exc


def _heuristic_review(
    rewrite: RewriteResult,
    *,
    review_completed: bool = True,
) -> ConsistencyReviewResult:
    """Generate heuristic review scores when LLM review is unavailable.

    Uses the model's self-reported quality scores as a baseline.
    """
    return ConsistencyReviewResult(
        semantic_preservation=rewrite.quality.semantic_preservation,
        stance_preservation=rewrite.quality.stance_preservation,
        emotion_preservation=rewrite.quality.emotion_preservation,
        risk_reduction=rewrite.quality.risk_reduction,
        naturalness=rewrite.quality.naturalness,
        over_sanitization=rewrite.quality.over_sanitization,
        new_facts_added=False,
        missing_core_information=[],
        added_information=[],
        problems=["一致性审核未能完成，使用模型自评分数"],
        review_completed=review_completed,
    )
