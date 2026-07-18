"""LLM analysis service: orchestrates LLM calls for text analysis.

Responsibilities:
    - Build analysis prompts (with rule results for hybrid mode)
    - Call LLM and validate response against Pydantic schema
    - Validate and repair risk-item span positions
    - Calculate backend risk score (never trust LLM's score)
    - Handle JSON repair on validation failure
"""

from __future__ import annotations

import json
import time
import uuid

from pydantic import BaseModel, ValidationError

from app.config import settings
from app.exceptions import (
    LLMResponseFormatError,
    LLMValidationError,
    LLMError,
)
from app.logging_config import get_logger
from app.prompts.analysis_prompt import build_analysis_prompt, get_analysis_json_schema
from app.prompts.review_prompt import build_json_repair_prompt
from app.schemas.analyze import AnalysisResult, RiskItem
from app.utils.json_utils import extract_json_from_text, LLMJSONError

logger = get_logger(__name__)


# ---------------------------------------------------------------------------
# Span validation and repair
# ---------------------------------------------------------------------------

def validate_and_repair_span(
    text: str,
    span: str,
    start: int,
    end: int,
) -> tuple[int, int] | None:
    """Validate that text[start:end] == span, and attempt repair if not.

    Repair rules:
    1. Check text[start:end] == span → OK.
    2. If mismatch, search for exact match of span in text.
    3. If exactly one match → use it.
    4. If multiple matches → use the one closest to (start, end).
    5. If no match → return None (risk item should be removed or
       converted to a global risk without position).
    6. All results must satisfy start < end.

    Returns:
        (new_start, new_end) if valid/repairable, None if unrepairable.
    """
    # Basic sanity
    if not span:
        return None
    if start < 0 or end < 0 or start >= end:
        start, end = 0, 0

    # Check direct match
    if start < len(text) and end <= len(text) and text[start:end] == span:
        return (start, end)

    # Search for exact match
    matches: list[tuple[int, int]] = []
    idx = 0
    while True:
        pos = text.find(span, idx)
        if pos == -1:
            break
        matches.append((pos, pos + len(span)))
        idx = pos + 1

    if not matches:
        # Try fuzzy: strip whitespace from both sides
        stripped_span = span.strip()
        if stripped_span and stripped_span != span:
            return validate_and_repair_span(text, stripped_span, start, end)
        return None

    if len(matches) == 1:
        return matches[0]

    # Multiple matches: pick the closest one to model's position
    def distance(m: tuple[int, int]) -> int:
        return abs(m[0] - start) + abs(m[1] - end)

    matches.sort(key=distance)
    return matches[0]


def _repair_risk_items(text: str, risk_items: list[RiskItem]) -> list[RiskItem]:
    """Validate and repair all risk item spans. Remove unrepairable ones."""
    repaired: list[RiskItem] = []
    for item in risk_items:
        result = validate_and_repair_span(text, item.span, item.start, item.end)
        if result is None:
            logger.warning(
                "Risk item span not found in text, removing: type=%s, span=%r",
                item.type,
                item.span[:30] if item.span else "",
            )
            continue
        new_start, new_end = result
        repaired.append(item.model_copy(update={
            "start": new_start,
            "end": new_end,
            "span": text[new_start:new_end],
        }))
    return repaired


# ---------------------------------------------------------------------------
# Risk score calculation
# ---------------------------------------------------------------------------

SEVERITY_WEIGHTS = {1: 4, 2: 8, 3: 14, 4: 22, 5: 32}

SCENE_MULTIPLIERS = {
    "private_chat": 0.9,
    "workplace": 1.15,
    "public_post": 1.25,
    "customer_service": 1.15,
    "complaint": 1.05,
    "academic": 1.0,
    "general": 1.0,
}

RELATIONSHIP_MULTIPLIERS = {
    "close": 0.9,
    "equal": 1.0,
    "power_higher": 1.15,
    "power_lower": 1.05,
    "unfamiliar": 1.1,
    "unknown": 1.0,
}

# Special risk types that can elevate minimum risk level
_HIGH_IMPACT_TYPES = {"dehumanization", "threat_implication", "group_generalization"}


def calculate_risk_score(
    risk_items: list[RiskItem],
    scene: str,
    relationship: str,
) -> tuple[int, str]:
    """Calculate the overall risk score from risk items.

    The LLM's risk_score is only a hint; we recalculate here using:
    - Sum of severity_weight * confidence for each item
    - Scene multiplier
    - Relationship multiplier
    - Clamped to 0-100
    - Mapped to level: 0-24=low, 25-49=moderate, 50-74=high, 75+=critical

    Special corrections: certain risk types can elevate the minimum level.

    Returns (score, level).
    """
    if not risk_items:
        return 0, "low"

    # Sum contributions
    total = 0.0
    for item in risk_items:
        weight = SEVERITY_WEIGHTS.get(item.severity, 8)
        total += weight * item.confidence

    # Apply multipliers
    scene_m = SCENE_MULTIPLIERS.get(scene, 1.0)
    rel_m = RELATIONSHIP_MULTIPLIERS.get(relationship, 1.0)
    score = total * scene_m * rel_m

    # Clamp
    score = max(0, min(100, round(score)))

    # Map to level
    if score <= 24:
        level = "low"
    elif score <= 49:
        level = "moderate"
    elif score <= 74:
        level = "high"
    else:
        level = "critical"

    # Special corrections: high-impact types elevate minimum level
    has_high_impact = any(item.type in _HIGH_IMPACT_TYPES and item.severity >= 4 for item in risk_items)
    if has_high_impact:
        if level == "low":
            level = "moderate"
            score = max(score, 25)
        elif level == "moderate":
            level = "high"
            score = max(score, 50)

    return score, level


# ---------------------------------------------------------------------------
# Main analysis call
# ---------------------------------------------------------------------------

async def analyze_with_llm(
    text: str,
    scene: str,
    audience: str,
    relationship: str,
    *,
    preserve_emotion: bool = True,
    preserve_style: bool = True,
    rule_results: list[dict] | None = None,
    source_mode: str = "llm",
) -> AnalysisResult:
    """Run text analysis via LLM.

    Steps:
    1. Build prompt (with rule results if hybrid mode)
    2. Call LLM for JSON response
    3. Parse and validate with Pydantic
    4. On failure: attempt JSON repair prompt
    5. Validate and repair span positions
    6. Recalculate risk score
    7. Return validated result

    Raises:
        LLMValidationError: If LLM output cannot be parsed/validated.
    """
    from app.services.llm_client_manager import get_client
    client = await get_client()

    messages = build_analysis_prompt(
        text, scene, audience, relationship,
        preserve_emotion=preserve_emotion,
        preserve_style=preserve_style,
        rule_results=rule_results,
    )

    # Attempt to get validated JSON
    raw_json = await _call_with_json_repair(client, messages)

    # Validate against Pydantic
    result = _validate_analysis_result(raw_json, source_mode)

    # Repair span positions
    result = result.model_copy(update={
        "risk_items": _repair_risk_items(text, result.risk_items),
    })

    # Recalculate score
    new_score, new_level = calculate_risk_score(
        result.risk_items, scene, relationship,
    )
    result = result.model_copy(update={
        "risk_score": new_score,
        "risk_level": new_level,
    })

    return result


async def _call_with_json_repair(
    client,
    messages: list[dict[str, str]],
) -> dict:
    """Call LLM expecting JSON, with one repair attempt on failure."""
    from app.services.llm_client import LLMClient

    # First attempt
    from app.services import execution_context, llm_diagnostics_service
    start = time.monotonic()
    first_error: LLMResponseFormatError | None = None
    try:
        value = await client.generate_json(
            system_prompt=messages[0]["content"],
            user_prompt=messages[1]["content"],
        )
        execution_context.increment("analysis")
        llm_diagnostics_service.record_call(
            request_id=execution_context.request_id(), operation="analysis",
            model=client._model, api_style=client._api_style, success=True,
            latency_ms=round((time.monotonic() - start) * 1000),
        )
        return value
    except LLMResponseFormatError as exc:
        first_error = exc
        if not settings.LLM_ENABLE_JSON_REPAIR:
            raise LLMValidationError(
                f"LLM JSON parse failed and repair is disabled: {first_error}"
            ) from first_error

        logger.warning("Analysis JSON parse failed: %s", first_error)

    # An empty final answer contains no analysis to repair.  Retrying it and
    # asking a repair prompt to invent missing fields previously produced a
    # 150-second false-success result with empty intent/position fields.
    if first_error is not None and not first_error.raw_output:
        raise LLMValidationError(
            f"Analysis model returned no final content: {first_error}"
        ) from first_error

    if first_error is None:
        raise LLMValidationError("Analysis JSON repair reached without a parse error")

    logger.warning("Attempting analysis JSON repair")

    # Repair attempt
    schema_str = get_analysis_json_schema()
    repair_messages = build_json_repair_prompt(
        raw_output=first_error.raw_output or "",
        target_schema=schema_str,
        error_detail=str(first_error)[:1000],
    )

    repair_start = time.monotonic()
    try:
        value = await client.generate_json(
            system_prompt=repair_messages[0]["content"],
            user_prompt=repair_messages[1]["content"],
        )
        execution_context.increment("json_repair")
        llm_diagnostics_service.record_call(
            request_id=execution_context.request_id(), operation="json_repair",
            model=client._model, api_style=client._api_style, success=True,
            latency_ms=round((time.monotonic() - repair_start) * 1000),
        )
        return value
    except (LLMResponseFormatError, LLMError) as second_error:
        raise LLMValidationError(
            f"Analysis JSON repair failed: {second_error}",
            raw_output=second_error.raw_output if hasattr(second_error, 'raw_output') else None,
        ) from second_error


def _validate_analysis_result(raw_json: dict, source_mode: str) -> AnalysisResult:
    """Validate raw JSON dict against AnalysisResult schema."""
    # Database identity is owned by the backend.  Models commonly repeat IDs
    # copied from examples, which previously caused primary-key collisions and
    # turned otherwise valid analyses into HTTP 500 responses.
    raw_json["analysis_id"] = f"ana_{uuid.uuid4().hex[:12]}"

    # Execution provenance is owned by the backend.  Never trust a model to
    # report whether the request actually ran as llm or hybrid.
    raw_json["source_mode"] = source_mode

    try:
        return AnalysisResult.model_validate(raw_json)
    except ValidationError as exc:
        raise LLMValidationError(
            f"Analysis result validation failed: {exc}",
        ) from exc
