"""Analysis service: orchestrates rule engine + mock/LLM/hybrid backend.

This is the main entry point for analysis requests. It:
1. Runs the rule engine to detect candidate risk terms
2. Dispatches to mock, LLM, or hybrid analysis
3. Merges rule hits with LLM results (hybrid mode)
4. Calculates the final risk score from all sources
"""

from __future__ import annotations

import uuid
import time

from app.config import settings
from app.exceptions import LLMError
from app.logging_config import get_logger
from app.schemas.analyze import (
    AnalysisRequest, AnalysisResult, AudienceReaction, EmotionResult,
    RiskItem, TendencyResult,
)
from app.schemas.common import Relationship, Scene
from app.services import fallback_service
from app.services.rule_service import RuleHit, rule_service

logger = get_logger(__name__)

# Mapping from rule_type to recommended tool identifiers
_RULE_TYPE_TOOLS: dict[str, list[str]] = {
    "identity_attribution": ["identity_neutralize", "scope_limiter"],
    "group_generalization": ["scope_limiter", "replace_identity_with_behavior"],
    "personality_attack": ["preserve_strength_remove_insult", "behavior_focus"],
    "unsupported_intent_inference": ["separate_fact_and_inference", "subjective_expression"],
    "insult": ["preserve_strength_remove_insult"],
    "absolute": ["reduce_absolutism", "degree_softener"],
    "inference": ["separate_fact_and_inference"],
    "identity": [],
}


def _rule_type_label(rule_type: str) -> str:
    """Return the Chinese label for a rule type."""
    labels = {
        "identity_attribution": "身份归因",
        "group_generalization": "群体归因",
        "unsupported_intent_inference": "意图推断",
        "personality_attack": "人格攻击",
        "identity": "身份标签",
        "insult": "侮辱性用语",
        "absolute": "绝对化表述",
        "inference": "推断性表述",
    }
    return labels.get(rule_type, rule_type)


def _rule_type_tools(rule_type: str) -> list[str]:
    """Return the recommended tool list for a given rule type."""
    return _RULE_TYPE_TOOLS.get(rule_type, ["subjective_expression"])


def _rule_hits_to_dicts(hits: list[RuleHit]) -> list[dict]:
    """Convert rule hits to dicts for the LLM prompt."""
    return [
        {
            "word": h.word,
            "start": h.start,
            "end": h.end,
            "rule_type": h.rule_type,
            "severity": h.severity,
            "confidence": h.confidence,
            "category": h.category,
        }
        for h in hits
    ]


def _rule_only_fallback(reason: str) -> AnalysisResult:
    """Create an honest local-rule result without Mock semantic claims."""
    return AnalysisResult(
        analysis_id=str(uuid.uuid4()), source_mode="fallback",
        risk_level="low", risk_score=0, confidence=0.0,
        summary="真实模型不可用；本次仅执行本地规则检测，不包含完整语义分析。",
        core_intent="未分析", core_facts=[], user_position="未分析",
        emotion=EmotionResult(primary="未分析", intensity=1, tone="未分析"),
        tendencies=TendencyResult(
            fact_inference=0, behavior_personality=0, individual_group=0,
            cooperation_conflict=0, specific_abstract=0,
            solution_venting=0, open_judgment=0,
        ),
        risk_items=[], audience_reactions=[], conflict_path=[],
        recommended_tools=[], warnings=[reason],
    )


def _merge_rule_hits_into_result(
    result: AnalysisResult, rule_hits: list[RuleHit]
) -> tuple[AnalysisResult, list[RuleHit]]:
    """Add rule-detected risk items to the analysis result if not already present.

    For items that overlap with existing LLM-identified items, mark the
    existing item's source as "both".

    Returns:
        A tuple of (updated result, list of extra/non-duplicate rule hits).
    """
    existing_spans = {ri.span for ri in result.risk_items}
    updated_items = list(result.risk_items)
    extra_items: list[RiskItem] = []
    extra_hits: list[RuleHit] = []
    item_counter = len(result.risk_items)

    # Mark existing items that overlap with rule hits
    for i, item in enumerate(updated_items):
        for hit in rule_hits:
            if hit.word == item.span or hit.word in item.span:
                updated_items[i] = item.model_copy(update={"source": "both"})
                break

    # Add non-overlapping rule hits
    for hit in rule_hits:
        if hit.word in existing_spans:
            continue
        if any(hit.word in sp for sp in existing_spans):
            continue

        item_counter += 1
        extra_items.append(
            RiskItem(
                id=f"rule-{item_counter}",
                type=hit.rule_type,
                label=_rule_type_label(hit.rule_type),
                span=hit.word,
                start=hit.start,
                end=hit.end,
                severity=hit.severity,
                confidence=hit.confidence,
                explanation=f"规则引擎检测到{_rule_type_label(hit.rule_type)}类型风险词: 「{hit.word}」",
                possible_effect="可能引起误解或不适。",
                recommended_tools=_rule_type_tools(hit.rule_type),
                source="rule",
            )
        )
        extra_hits.append(hit)

    all_items = updated_items + extra_items
    result = result.model_copy(update={"risk_items": all_items})
    return result, extra_hits


async def analyze(request: AnalysisRequest, request_id: str | None = None) -> AnalysisResult:
    """Run the full analysis pipeline.

    Steps:
    1. Run rule detection
    2. Get LLM/mock/hybrid result
    3. Merge rule hits (deduplicating against LLM/mock items)
    4. Calculate final score
    5. Return the result

    Handles LLM failures by falling back to mock.
    """
    started = time.monotonic()
    from app.services.effective_config_service import effective_config_provider
    from app.services import execution_context
    effective = await effective_config_provider.get()
    request_id = request_id or str(uuid.uuid4())
    if execution_context.request_id() != request_id:
        execution_context.begin(request_id)

    # 1. Run rule detection
    rule_hits = rule_service.detect(request.text)
    rule_dicts = _rule_hits_to_dicts(rule_hits) if rule_hits else None

    use_llm = fallback_service.should_use_llm()
    source_mode = fallback_service.get_source_mode()

    # 2. Get analysis result
    if not use_llm:
        if effective.configured_mode == "mock":
            from app.services.mock_service import mock_analyze
            result = mock_analyze(
                text=request.text, scene=request.scene.value,
                audience=request.audience.value, relationship=request.relationship.value,
            )
            result = result.model_copy(update={"source_mode": "mock"})
        else:
            result = _rule_only_fallback(
                effective.unavailable_reason or "真实模型配置不完整；仅执行本地规则检测。"
            )
    else:
        # LLM or hybrid mode
        try:
            from app.services.llm_analysis_service import analyze_with_llm
            result = await analyze_with_llm(
                text=request.text,
                scene=request.scene.value,
                audience=request.audience.value,
                relationship=request.relationship.value,
                preserve_emotion=request.preserve_emotion,
                preserve_style=request.preserve_style,
                rule_results=rule_dicts if fallback_service._resolve_active_mode() == "hybrid" else None,
                source_mode=source_mode,
            )
        except LLMError as exc:
            logger.warning("LLM analysis failed, falling back: %s", exc)
            if effective.fallback_enabled:
                from app.services import llm_diagnostics_service
                llm_diagnostics_service.record_call(
                    request_id=request_id, operation="analysis", model=effective.model,
                    api_style=effective.api_style, success=False,
                    latency_ms=round((time.monotonic() - started) * 1000),
                    error_type=type(exc).__name__, fallback_used=True,
                )
                result = _rule_only_fallback(
                    f"真实模型分析失败（{type(exc).__name__}: {exc}）；仅执行本地规则检测。"
                )
            else:
                raise

    base_score = result.risk_score

    # 3. Merge rule hits (for non-hybrid modes, hybrid already includes them)
    if fallback_service._resolve_active_mode() != "hybrid" or not use_llm:
        result, extra_rule_hits = _merge_rule_hits_into_result(result, rule_hits)
    else:
        # In hybrid mode, LLM already processed rule candidates
        # But still merge any rule hits LLM didn't pick up
        result, extra_rule_hits = _merge_rule_hits_into_result(result, rule_hits)

    # 4. Calculate final score
    from app.services.llm_analysis_service import calculate_risk_score
    new_score, new_level = calculate_risk_score(
        result.risk_items,
        request.scene.value,
        request.relationship.value,
    )
    result = result.model_copy(update={
        "risk_score": new_score,
        "risk_level": new_level,
    })

    from app.services.semantic_layer_service import analyze_semantics
    semantic = analyze_semantics(request.text, result.risk_items, new_score)
    fallback_reason = None
    if result.source_mode == "fallback":
        fallback_reason = result.warnings[-1] if result.warnings else effective.unavailable_reason
    execution = {
        "request_id": request_id,
        "configured_mode": effective.configured_mode,
        "active_mode": "fallback" if result.source_mode == "fallback" else effective.active_mode,
        "source_mode": result.source_mode,
        "model": effective.model or None,
        "fallback_used": result.source_mode == "fallback",
        "fallback_reason": fallback_reason,
        "llm_calls": execution_context.counts(),
        "duration_ms": round((time.monotonic() - started) * 1000),
    }
    semantic["execution"] = execution
    if result.source_mode == "mock":
        semantic["analysis_reliability"] = {
            "level": "demo", "context_sufficiency": "unknown",
            "note": "演示数据：以下结果用于界面展示，不代表真实文本分析。",
        }
    elif result.source_mode == "fallback":
        semantic["analysis_reliability"] = {
            "level": "low", "context_sufficiency": "unknown",
            "note": "真实模型调用失败；结果仅来自本地规则，不是演示数据，也不是完整语义分析。",
        }
    harmful_score = semantic["harmful_content_analysis"].score or 0
    if harmful_score >= 75:
        semantic["risk_level"] = "high"
        semantic["risk_score"] = max(new_score, harmful_score)
    payload = result.model_dump()
    payload.update(semantic)
    result = AnalysisResult.model_validate(payload)

    return result
