"""Analysis service: orchestrates rule engine + mock/LLM backend."""

from app.config import settings
from app.logging_config import get_logger
from app.schemas.analyze import AnalysisRequest, AnalysisResult, RiskItem
from app.schemas.common import Relationship, Scene
from app.services.rule_service import RuleHit, rule_service

logger = get_logger(__name__)

# Scene and relationship weight tables
SCENE_WEIGHTS: dict[str, float] = {
    Scene.public_post.value: 1.3,
    Scene.workplace.value: 1.2,
    Scene.customer_service.value: 1.2,
    Scene.complaint.value: 1.1,
    Scene.private_chat.value: 1.0,
    Scene.academic.value: 1.0,
    Scene.general.value: 1.0,
}

RELATIONSHIP_WEIGHTS: dict[str, float] = {
    Relationship.power_higher.value: 1.2,
    Relationship.power_lower.value: 1.15,
    Relationship.unfamiliar.value: 1.1,
    Relationship.close.value: 1.0,
    Relationship.equal.value: 1.0,
    Relationship.unknown.value: 1.0,
}


def _calculate_risk_score(rule_hits: list[RuleHit], base_score: int, scene: str, relationship: str) -> tuple[int, str]:
    """Combine rule hits with base score and apply weights.

    Returns (clamped_score, risk_level).
    """
    # Weighted sum of rule severities (capped at 50 for rule contribution)
    rule_contribution = 0
    for hit in rule_hits:
        rule_contribution += hit.severity * hit.confidence * 5
    rule_contribution = min(rule_contribution, 50)

    # Combine rule and base scores
    combined = base_score * 0.6 + rule_contribution * 0.4

    # Apply scene and relationship weights
    scene_w = SCENE_WEIGHTS.get(scene, 1.0)
    rel_w = RELATIONSHIP_WEIGHTS.get(relationship, 1.0)
    final = combined * scene_w * rel_w

    # Clamp to 0-100
    final = max(0, min(100, round(final)))

    # Map to risk level
    if final <= 24:
        level = "low"
    elif final <= 49:
        level = "moderate"
    elif final <= 74:
        level = "high"
    else:
        level = "critical"

    return final, level


def _merge_rule_hits_into_result(result: AnalysisResult, rule_hits: list[RuleHit]) -> AnalysisResult:
    """Add rule-detected risk items to the analysis result if not already present."""
    existing_spans = {ri.span for ri in result.risk_items}
    extra_items: list[RiskItem] = []
    item_counter = len(result.risk_items)

    for hit in rule_hits:
        # Skip compound hits whose span is already covered
        if hit.word in existing_spans:
            continue
        # Skip single-word hits that are substrings of existing spans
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
                explanation=f"规则引擎检测到{hit.rule_type}类型风险词: 「{hit.word}」",
                possible_effect="可能引起误解或不适。",
                recommended_tools=["subjective_expression"],
            )
        )

    if extra_items:
        result = result.model_copy(
            update={"risk_items": result.risk_items + extra_items}
        )

    return result


def _rule_type_label(rule_type: str) -> str:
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


async def analyze(request: AnalysisRequest) -> AnalysisResult:
    """Run the full analysis pipeline."""
    # Run rule detection
    rule_hits = rule_service.detect(request.text)

    if settings.APP_MODE == "mock":
        from app.services.mock_service import mock_analyze

        result = mock_analyze(
            text=request.text,
            scene=request.scene.value,
            audience=request.audience.value,
            relationship=request.relationship.value,
        )
    else:
        # LLM mode
        from app.services.llm_service import analyze_with_llm

        result = await analyze_with_llm(
            text=request.text,
            scene=request.scene.value,
            audience=request.audience.value,
            relationship=request.relationship.value,
        )

    # Recalculate risk score with rule hits
    new_score, new_level = _calculate_risk_score(
        rule_hits, result.risk_score, request.scene.value, request.relationship.value
    )
    result = result.model_copy(update={"risk_score": new_score, "risk_level": new_level})

    # Merge rule hits
    result = _merge_rule_hits_into_result(result, rule_hits)

    return result
