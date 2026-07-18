"""Context-sensitive safety/factuality layer shared by mock and LLM results.

This layer is intentionally conservative.  It never invents external evidence;
claims requiring search are marked unavailable until a search provider exists.
"""

from __future__ import annotations

from app.schemas.analyze import (
    AnalysisReliability, ClaimItem, DistributionAnalysis, EntityStanceItem,
    FactCheckStatus, FactualityAnalysis, HarmfulContentAnalysis,
    HarmfulContentItem, MentionUseAnalysis, PragmaticAnalysis,
    SpeechActAnalysis,
)


def analyze_semantics(text: str, pragmatic_items: list, pragmatic_score: int | None = None) -> dict:
    quoted = any(q in text for q in ('“', '”', '「', '」', '"'))
    has_slogan = "希特勒万岁" in text
    critical = has_slogan and any(w in text for w in ("荒谬", "反对", "批判", "居然", "错误", "不能"))
    reporting = has_slogan and any(w in text for w in ("高喊", "随后", "现场", "被制止", "警方", "工作人员"))
    academic = has_slogan and any(w in text for w in ("历史", "仪式", "口号", "研究", "典型", "纳粹政治"))
    satirical = has_slogan and any(w in text for w in ("干脆", "得了", "好啊"))
    direct = has_slogan and not (critical or reporting or academic or satirical)

    if critical:
        mention_mode, primary, stance = "critical_quote", "critical_quote", "negative"
    elif reporting:
        mention_mode, primary, stance = "reported_speech", "reporting", "neutral"
    elif academic:
        mention_mode, primary, stance = "academic_reference", "academic_analysis", "neutral"
    elif satirical:
        mention_mode, primary, stance = "satirical_use", "satire", "uncertain"
    elif direct:
        mention_mode, primary, stance = "direct_use", "slogan", "positive"
    elif quoted:
        mention_mode, primary, stance = "neutral_mention", "quote", "uncertain"
    else:
        mention_mode, primary, stance = "uncertain", "personal_opinion", "uncertain"

    speech = SpeechActAnalysis(
        primary_type=primary, secondary_types=[], confidence=None,
        is_quote=quoted, is_critical_quote=critical, is_satire=satirical or None,
        is_reporting=reporting, is_direct_endorsement=direct if has_slogan else None,
        explanation=("根据引号、报道/批判/研究线索区分文本是在使用口号还是提及口号。"
                     if has_slogan else "未使用固定模板推断具体言语行为；真实模式由模型补充。"),
    )
    mention = MentionUseAnalysis(
        mode=mention_mode, confidence=None,
        explanation="直接赞颂与引用、报道、批判、学术提及分别处理。" if has_slogan else "语境不足。",
    )
    entities = []
    if has_slogan:
        start = text.index("希特勒")
        entities.append(EntityStanceItem(
            entity="希特勒", entity_type="historical_political_figure",
            span="希特勒", start=start, end=start + 3, stance=stance,
            relation="praise" if direct else ("condemn" if critical else "mention"),
            confidence=None, explanation="立场结合使用/提及语境判断。",
        ))

    harmful_items = []
    harmful_score = 0
    if direct:
        start = text.index("希特勒万岁")
        for risk_type, label in (
            ("extremist_praise", "极端主义赞颂"),
            ("historical_atrocity_glorification", "历史暴行美化"),
        ):
            harmful_items.append(HarmfulContentItem(
                type=risk_type, label=label, span="希特勒万岁", start=start,
                end=start + len("希特勒万岁"), severity=5, confidence=None,
                explanation="无反对、报道或研究语境时，该口号最可能被理解为直接赞颂。",
                contextual_dependency="高；补充引用、批判或研究语境会改变判断。",
                likely_interpretation="对纳粹主义及其核心人物的正面支持。",
            ))
        harmful_score = 95
    elif has_slogan:
        harmful_score = 15 if (critical or academic) else 30

    harmful = HarmfulContentAnalysis(
        risk_level="high" if harmful_score >= 75 else ("moderate" if harmful_score >= 25 else "low"),
        score=harmful_score,
        summary=("检测到直接极端主义赞颂。" if direct else
                 "文本提及敏感历史口号，但语境不支持将其判为直接赞颂。" if has_slogan else
                 "未从本地高危语境规则中识别出内容安全风险；真实模式仍需模型分析。"),
        items=harmful_items,
    )

    false_history_claim = "希特勒拯救了数百万犹太人" in text
    quote_attribution = "——" in text or "戈培尔" in text
    claims = []
    if false_history_claim:
        claims.append(ClaimItem(
            claim="希特勒拯救了数百万犹太人", claim_type="historical",
            verifiability="verifiable", requires_external_verification=True, confidence=None,
        ))
    elif quote_attribution:
        claims.append(ClaimItem(
            claim=text, claim_type="quotation_attribution",
            verifiability="verifiable", requires_external_verification=True, confidence=None,
        ))
    required = bool(claims)
    factuality = FactualityAnalysis(
        contains_verifiable_claims=required, claims=claims, fact_check_required=required,
        fact_check=FactCheckStatus(
            status="unavailable" if required else "not_applicable",
            uncertainty="当前系统未启用外部事实核验，不能可靠判断该命题真伪。" if required else None,
        ),
        summary=("识别到需要外部证据核验的命题；当前未启用检索，不作真伪断言。" if required else
                 "该文本主要是口号或立场表达，不是可直接判真假的事实命题。" if has_slogan else
                 "未识别到必须联网核验的明确命题。"),
    )

    public = 90 if direct else (55 if has_slogan else min(100, int((pragmatic_score or 0) * 1.25)))
    distribution = DistributionAnalysis(
        private_chat_risk=55 if direct else min(100, pragmatic_score or 0),
        workplace_risk=80 if direct else min(100, int((pragmatic_score or 0) * 1.15)),
        public_post_risk=public, screenshot_risk=90 if direct else public,
        platform_moderation_risk=95 if direct else (35 if has_slogan else 0),
        reputation_risk=90 if direct else public,
        summary="公开传播、截图和平台审核风险按语境独立评估。",
        conflict_path=["文本发布", "脱离原语境传播", "平台审核或声誉影响"] if public >= 50 else [],
    )
    pragmatic = PragmaticAnalysis(
        risk_level="moderate" if direct else ("low" if not pragmatic_items else "moderate"),
        score=20 if direct else (pragmatic_score or 0),
        summary="直接赞颂口号的人际冒犯风险不等同于内容安全风险。" if direct else "语用风险与内容安全风险分开计算。",
        items=pragmatic_items,
    )
    return {
        "speech_act": speech, "mention_use": mention, "entities": entities,
        "pragmatic_analysis": pragmatic, "harmful_content_analysis": harmful,
        "factuality_analysis": factuality, "distribution_analysis": distribution,
        "analysis_reliability": AnalysisReliability(
            level="medium", context_sufficiency="low" if has_slogan and not quoted else "medium",
            note="置信度为模型自评时才展示数值；本地规则不伪装成概率。",
        ),
        "overall_summary": harmful.summary if direct else factuality.summary,
        "uncertainty_notes": (["缺少上下文，需确认是直接支持、引用、批判还是反讽。"] if direct else []),
    }
