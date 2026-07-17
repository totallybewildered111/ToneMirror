"""Mock service that returns realistic analysis results for demonstration.

Provides complete mock data for the 4 example cases and a generic fallback
for any other input text.
"""

import uuid

from app.schemas.analyze import (
    AnalysisResult,
    AudienceReaction,
    EmotionResult,
    RecommendedTool,
    RiskItem,
    TendencyResult,
)
from app.schemas.compare import CompareResult, DiffSegment
from app.schemas.rewrite import (
    RewriteChange,
    RewriteQuality,
    RewriteResult,
    TransformResult,
)


# ---------------------------------------------------------------------------
# Case definitions: text prefix -> (mock_analysis_builder, mock_rewrite_builders)
# ---------------------------------------------------------------------------

CASE1_TEXT = "这些外地人就是没素质"
CASE2_TEXT = "这么简单的东西你都做不好"
CASE3_TEXT = "他三个小时不回消息"
CASE4_TEXT = "这个视频为了流量"


def _find_span(text: str, substring: str) -> tuple[int, int]:
    """Return (start, end) of the first occurrence of substring in text."""
    idx = text.find(substring)
    if idx == -1:
        return (0, len(substring))
    return (idx, idx + len(substring))


# ===========================================================================
# Case 1: "这些外地人就是没素质..."  ->  high risk, group_generalization
# ===========================================================================

def _build_case1_analysis(text: str) -> AnalysisResult:
    aid = str(uuid.uuid4())
    s, e = _find_span(text, "外地人就是没素质")
    s2, e2 = _find_span(text, "没素质")
    s3, e3 = _find_span(text, "丢人") if "丢人" in text else (0, 0)

    risk_items = [
        RiskItem(
            id=str(uuid.uuid4()),
            type="group_generalization",
            label="群体归因",
            span="外地人就是没素质",
            start=s,
            end=e,
            severity=4,
            confidence=0.9,
            explanation="将「没素质」这一负面评价归因于「外地人」整个群体，属于以偏概全的身份归因。",
            possible_effect="可能引发地域歧视争议，伤害特定地域群体的感情，在公开场合可能被认定为地域歧视言论。",
            recommended_tools=["identity_neutralize", "scope_limiter"],
        ),
        RiskItem(
            id=str(uuid.uuid4()),
            type="personality_attack",
            label="人格攻击",
            span="没素质",
            start=s2,
            end=e2,
            severity=3,
            confidence=0.85,
            explanation="「没素质」是对他人人格素质的直接否定性评价。",
            possible_effect="可能被对方视为侮辱，引发对立情绪。",
            recommended_tools=["subjective_expression", "degree_softener"],
        ),
    ]
    if "丢人" in text:
        risk_items.append(
            RiskItem(
                id=str(uuid.uuid4()),
                type="personality_attack",
                label="羞辱性评价",
                span="丢人",
                start=s3,
                end=e3,
                severity=2,
                confidence=0.8,
                explanation="「丢人」带有羞辱性质，将对方行为定性为可耻。",
                possible_effect="可能使对方感到被羞辱，激化矛盾。",
                recommended_tools=["fact_description"],
            )
        )

    return AnalysisResult(
        analysis_id=aid,
        risk_level="high",
        risk_score=68,
        confidence=0.85,
        summary="文本存在将个体行为归因于整个地域群体的倾向，使用了绝对化表述「就是」将「外地人」与「没素质」直接关联，构成群体归因风险。",
        core_intent="表达对某些人在公共场所行为的不满",
        core_facts=["有人在场所有大声喧哗的行为"],
        user_position="对公共场所不文明行为感到不满的旁观者",
        emotion=EmotionResult(
            primary="愤怒",
            secondary="厌恶",
            intensity=4,
            tone="指责性",
        ),
        tendencies=TendencyResult(
            fact_inference=85,
            behavior_personality=80,
            individual_group=90,
            cooperation_conflict=70,
            specific_abstract=75,
            solution_venting=85,
            open_judgment=80,
        ),
        risk_items=risk_items,
        audience_reactions=[
            AudienceReaction(
                audience="被评价的外地人群体",
                reaction="感到被歧视和冒犯，可能引发强烈反弹",
                likelihood="high",
            ),
            AudienceReaction(
                audience="旁观者",
                reaction="部分认同不满情绪，但对地域归因感到不适",
                likelihood="medium",
            ),
        ],
        conflict_path=[
            "个体不文明行为 → 归因于地域身份 → 群体标签化 → 地域歧视争议",
        ],
        recommended_tools=[
            RecommendedTool(
                tool="identity_neutralize",
                label="身份中立化",
                description="移除或替换指向特定群体的身份标签，聚焦具体行为而非身份。",
            ),
            RecommendedTool(
                tool="scope_limiter",
                label="范围限定",
                description="将评价范围从整个群体缩小到具体个体或具体行为。",
            ),
            RecommendedTool(
                tool="subjective_expression",
                label="主观化表达",
                description="将客观断言转为个人感受表达，如「我觉得…」。",
            ),
        ],
    )


def _build_case1_rewrite(text: str, mode: str) -> RewriteResult:
    labels = {
        "preserve": "保留情感",
        "balanced": "平衡改写",
        "public": "公开发布",
    }
    if mode == "preserve":
        new_text = text.replace("这些外地人就是没素质", "有些人真的太过分了").replace(
            "真是丢人", "真的让人很无语"
        )
        changes = [
            RewriteChange(
                original="这些外地人就是没素质",
                replacement="有些人真的太过分了",
                reason="移除地域身份标签「外地人」，改为泛指「有些人」，保留愤怒情绪。",
            ),
            RewriteChange(
                original="真是丢人",
                replacement="真的让人很无语",
                reason="将羞辱性评价转为个人感受表达。",
            ),
        ]
        quality = RewriteQuality(
            semantic_preservation=0.85,
            stance_preservation=0.9,
            emotion_preservation=0.9,
            risk_reduction=0.65,
            naturalness=0.9,
        )
    elif mode == "balanced":
        new_text = text.replace("这些外地人就是没素质", "有些人在公共场合的行为确实让人难以接受").replace(
            "真是丢人", "希望大家都注意一下公共礼仪"
        )
        changes = [
            RewriteChange(
                original="这些外地人就是没素质",
                replacement="有些人在公共场合的行为确实让人难以接受",
                reason="移除地域标签，聚焦具体行为评价。",
            ),
            RewriteChange(
                original="真是丢人",
                replacement="希望大家都注意一下公共礼仪",
                reason="从情绪发泄转向建设性表达。",
            ),
        ]
        quality = RewriteQuality(
            semantic_preservation=0.75,
            stance_preservation=0.8,
            emotion_preservation=0.6,
            risk_reduction=0.8,
            naturalness=0.85,
        )
    else:  # public
        new_text = text.replace("这些外地人就是没素质", "公共场合大声喧哗的行为确实不妥").replace(
            "真是丢人", "文明出行从我做起"
        )
        changes = [
            RewriteChange(
                original="这些外地人就是没素质",
                replacement="公共场合大声喧哗的行为确实不妥",
                reason="完全移除身份标签，仅评价行为。",
            ),
            RewriteChange(
                original="真是丢人",
                replacement="文明出行从我做起",
                reason="公开发布场景需要正面引导。",
            ),
        ]
        quality = RewriteQuality(
            semantic_preservation=0.6,
            stance_preservation=0.65,
            emotion_preservation=0.35,
            risk_reduction=0.92,
            naturalness=0.8,
        )
    return RewriteResult(mode=mode, label=labels[mode], text=new_text, changes=changes, quality=quality)


# ===========================================================================
# Case 2: "这么简单的东西你都做不好..."  ->  high risk, personality_attack
# ===========================================================================

def _build_case2_analysis(text: str) -> AnalysisResult:
    aid = str(uuid.uuid4())
    s1, e1 = _find_span(text, "做不好")
    s2, e2 = _find_span(text, "能力") if "能力" in text else (0, 0)
    s3, e3 = _find_span(text, "这么简单")

    risk_items = [
        RiskItem(
            id=str(uuid.uuid4()),
            type="personality_attack",
            label="能力否定",
            span="做不好",
            start=s1,
            end=e1,
            severity=3,
            confidence=0.85,
            explanation="「做不好」直接否定对方的能力，属于以行为结果否定整体能力的评价。",
            possible_effect="在职场环境中可能构成职场霸凌或精神打压，让对方感到自卑和无能。",
            recommended_tools=["behavior_focus", "degree_softener"],
        ),
        RiskItem(
            id=str(uuid.uuid4()),
            type="personality_attack",
            label="能力质疑",
            span="怀疑你的能力",
            start=_find_span(text, "怀疑你的能力")[0] if "怀疑你的能力" in text else s2,
            end=_find_span(text, "怀疑你的能力")[1] if "怀疑你的能力" in text else e2,
            severity=3,
            confidence=0.8,
            explanation="「怀疑你的能力」将单次行为上升到对个人整体能力的质疑。",
            possible_effect="可能被解读为对员工职业能力的正式否定，在劳动关系中产生严重后果。",
            recommended_tools=["behavior_focus", "subjective_expression"],
        ),
        RiskItem(
            id=str(uuid.uuid4()),
            type="emotional_escalation",
            label="情绪升级",
            span="这么简单",
            start=s3,
            end=e3,
            severity=2,
            confidence=0.75,
            explanation="「这么简单」暗示任务毫无难度，进一步放大对对方失败的指责力度。",
            possible_effect="使对方感到自己的困难不被理解，加重心理压力。",
            recommended_tools=["degree_softener", "perspective_switch"],
        ),
    ]

    return AnalysisResult(
        analysis_id=aid,
        risk_level="high",
        risk_score=62,
        confidence=0.82,
        summary="文本对对方的能力进行了直接否定，从单次行为上升到整体能力质疑，在职场场景中构成人格攻击风险。",
        core_intent="对下属或同事的工作表现表达不满",
        core_facts=["对方未能完成某项任务"],
        user_position="对他人工作结果不满意的上级或同事",
        emotion=EmotionResult(
            primary="失望",
            secondary="愤怒",
            intensity=4,
            tone="批评性",
        ),
        tendencies=TendencyResult(
            fact_inference=70,
            behavior_personality=85,
            individual_group=20,
            cooperation_conflict=75,
            specific_abstract=80,
            solution_venting=70,
            open_judgment=75,
        ),
        risk_items=risk_items,
        audience_reactions=[
            AudienceReaction(
                audience="被评价的下属或同事",
                reaction="感到被贬低和打压，可能产生自卑或抵触情绪",
                likelihood="high",
            ),
            AudienceReaction(
                audience="其他同事",
                reaction="可能对管理方式产生不信任感",
                likelihood="medium",
            ),
        ],
        conflict_path=[
            "任务未完成 → 否定能力 → 情绪升级 → 职场关系恶化",
        ],
        recommended_tools=[
            RecommendedTool(
                tool="behavior_focus",
                label="行为聚焦",
                description="将批评聚焦于具体行为和结果，而非对个人能力的整体否定。",
            ),
            RecommendedTool(
                tool="degree_softener",
                label="程度弱化",
                description="减弱评价的绝对化程度，避免一刀切式的能力否定。",
            ),
            RecommendedTool(
                tool="subjective_expression",
                label="主观化表达",
                description="将「你不行」转为「我觉得可以改进」。",
            ),
        ],
    )


def _build_case2_rewrite(text: str, mode: str) -> RewriteResult:
    labels = {"preserve": "保留情感", "balanced": "平衡改写", "public": "公开发布"}
    if mode == "preserve":
        new_text = "这个任务的结果不太理想，我想了解一下是遇到了什么困难，我们可以一起看看怎么改进。"
        changes = [
            RewriteChange(
                original="这么简单的东西你都做不好",
                replacement="这个任务的结果不太理想",
                reason="将能力否定转为对结果的客观描述，保留不满意的态度。",
            ),
            RewriteChange(
                original="我真的怀疑你的能力",
                replacement="我想了解一下是遇到了什么困难，我们可以一起看看怎么改进",
                reason="从质疑能力转为探寻原因和提供支持。",
            ),
        ]
        quality = RewriteQuality(
            semantic_preservation=0.7,
            stance_preservation=0.8,
            emotion_preservation=0.8,
            risk_reduction=0.7,
            naturalness=0.85,
        )
    elif mode == "balanced":
        new_text = "这次的任务完成度和预期有些差距，方便说说遇到了什么困难吗？我们可以一起想办法解决。"
        changes = [
            RewriteChange(
                original="这么简单的东西你都做不好",
                replacement="这次的任务完成度和预期有些差距",
                reason="聚焦任务结果而非个人能力。",
            ),
            RewriteChange(
                original="我真的怀疑你的能力",
                replacement="方便说说遇到了什么困难吗？我们可以一起想办法解决",
                reason="转为支持性沟通。",
            ),
        ]
        quality = RewriteQuality(
            semantic_preservation=0.65,
            stance_preservation=0.7,
            emotion_preservation=0.5,
            risk_reduction=0.85,
            naturalness=0.9,
        )
    else:  # public
        new_text = "关于这个项目，我们需要关注一下完成质量，建议加强过程中的沟通和反馈。"
        changes = [
            RewriteChange(
                original="这么简单的东西你都做不好，我真的怀疑你的能力",
                replacement="关于这个项目，我们需要关注一下完成质量，建议加强过程中的沟通和反馈",
                reason="公开发布场景需要完全去除个人指向性批评。",
            ),
        ]
        quality = RewriteQuality(
            semantic_preservation=0.5,
            stance_preservation=0.5,
            emotion_preservation=0.25,
            risk_reduction=0.95,
            naturalness=0.85,
        )
    return RewriteResult(mode=mode, label=labels[mode], text=new_text, changes=changes, quality=quality)


# ===========================================================================
# Case 3: "他三个小时不回消息..."  ->  moderate risk, unsupported_intent_inference
# ===========================================================================

def _build_case3_analysis(text: str) -> AnalysisResult:
    aid = str(uuid.uuid4())
    s1, e1 = _find_span(text, "故意")
    s2, e2 = _find_span(text, "不回消息")
    s3, e3 = _find_span(text, "明明") if "明明" in text else _find_span(text, "三个小时")

    risk_items = [
        RiskItem(
            id=str(uuid.uuid4()),
            type="unsupported_intent_inference",
            label="意图推断",
            span="故意",
            start=s1,
            end=e1,
            severity=3,
            confidence=0.75,
            explanation="「故意」是对他人主观意图的判断，但仅从「三个小时不回消息」这一事实无法推断出对方是有意为之。",
            possible_effect="可能导致对对方的误解和不必要的猜疑，在亲密关系中容易引发不必要的争吵。",
            recommended_tools=["fact_description", "subjective_expression"],
        ),
        RiskItem(
            id=str(uuid.uuid4()),
            type="emotional_escalation",
            label="情绪推断",
            span="不回消息",
            start=s2,
            end=e2,
            severity=2,
            confidence=0.7,
            explanation="将「不回消息」作为一个负面事实，配合后续意图推断，形成情绪升级链条。",
            possible_effect="可能在沟通中放大焦虑和不安全感。",
            recommended_tools=["perspective_switch"],
        ),
    ]

    return AnalysisResult(
        analysis_id=aid,
        risk_level="moderate",
        risk_score=42,
        confidence=0.78,
        summary="文本基于一个客观事实（未回消息）进行了未经证实的意图推断（故意不理），在亲密关系中可能导致不必要的猜疑和冲突。",
        core_intent="表达对对方不回复消息行为的不安和疑惑",
        core_facts=["对方三个小时没有回复消息"],
        user_position="等待回复的亲密关系中的一方",
        emotion=EmotionResult(
            primary="焦虑",
            secondary="委屈",
            intensity=3,
            tone="猜疑性",
        ),
        tendencies=TendencyResult(
            fact_inference=80,
            behavior_personality=60,
            individual_group=10,
            cooperation_conflict=55,
            specific_abstract=40,
            solution_venting=65,
            open_judgment=60,
        ),
        risk_items=risk_items,
        audience_reactions=[
            AudienceReaction(
                audience="被猜疑的一方",
                reaction="可能感到被冤枉，产生抵触或解释的压力",
                likelihood="medium",
            ),
        ],
        conflict_path=[
            "未回消息 → 推断为故意 → 情绪升级 → 不必要的争吵",
        ],
        recommended_tools=[
            RecommendedTool(
                tool="fact_description",
                label="事实描述",
                description="仅描述可观察的事实，不添加对他人意图的推测。",
            ),
            RecommendedTool(
                tool="subjective_expression",
                label="主观化表达",
                description="将「他故意」转为「我有点担心/不安」，表达自身感受。",
            ),
            RecommendedTool(
                tool="perspective_switch",
                label="视角切换",
                description="考虑对方可能的合理原因，如忙碌、没看到等。",
            ),
        ],
    )


def _build_case3_rewrite(text: str, mode: str) -> RewriteResult:
    labels = {"preserve": "保留情感", "balanced": "平衡改写", "public": "公开发布"}
    if mode == "preserve":
        new_text = text.replace("肯定是故意不理我", "我有点担心，是不是出什么事了").replace(
            "明明看到手机了就是不回", "可能看到了但比较忙吧，但我还是有点不安"
        )
        changes = [
            RewriteChange(
                original="肯定是故意不理我",
                replacement="我有点担心，是不是出什么事了",
                reason="将意图推断转为自身感受表达，保留焦虑情绪。",
            ),
            RewriteChange(
                original="明明看到手机了就是不回",
                replacement="可能看到了但比较忙吧，但我还是有点不安",
                reason="添加合理假设，同时保留真实感受。",
            ),
        ]
        quality = RewriteQuality(
            semantic_preservation=0.8,
            stance_preservation=0.85,
            emotion_preservation=0.9,
            risk_reduction=0.6,
            naturalness=0.9,
        )
    elif mode == "balanced":
        new_text = "他三个小时没回消息，可能是在忙。不过我确实有点担心，等会儿再联系看看吧。"
        changes = [
            RewriteChange(
                original="肯定是故意不理我，明明看到手机了就是不回",
                replacement="可能是在忙。不过我确实有点担心，等会儿再联系看看吧",
                reason="去除意图推断，添加合理假设，保留关切。",
            ),
        ]
        quality = RewriteQuality(
            semantic_preservation=0.7,
            stance_preservation=0.7,
            emotion_preservation=0.65,
            risk_reduction=0.8,
            naturalness=0.9,
        )
    else:  # public
        new_text = "等一个人回消息的感觉真不好受，希望大家都忙完了能及时回个信。"
        changes = [
            RewriteChange(
                original="他三个小时不回消息，肯定是故意不理我，明明看到手机了就是不回",
                replacement="等一个人回消息的感觉真不好受，希望大家都忙完了能及时回个信",
                reason="公开发布场景转为通用感悟式表达。",
            ),
        ]
        quality = RewriteQuality(
            semantic_preservation=0.5,
            stance_preservation=0.5,
            emotion_preservation=0.55,
            risk_reduction=0.9,
            naturalness=0.85,
        )
    return RewriteResult(mode=mode, label=labels[mode], text=new_text, changes=changes, quality=quality)


# ===========================================================================
# Case 4: "这个视频为了流量..."  ->  low risk (legitimate criticism)
# ===========================================================================

def _build_case4_analysis(text: str) -> AnalysisResult:
    aid = str(uuid.uuid4())
    s1, e1 = _find_span(text, "为了流量")
    s2, e2 = _find_span(text, "歪曲事实")
    s3, e3 = _find_span(text, "误导") if "误导" in text else _find_span(text, "博眼球") if "博眼球" in text else (0, 0)

    risk_items = [
        RiskItem(
            id=str(uuid.uuid4()),
            type="intent_inference",
            label="动机推断",
            span="为了流量",
            start=s1,
            end=e1,
            severity=1,
            confidence=0.6,
            explanation="「为了流量」是对视频创作者动机的推断，但在评论语境中属于常见的合理推测，风险较低。",
            possible_effect="如果推断有依据，则属于合理的公共批评。",
            recommended_tools=["evidence_qualifier"],
        ),
    ]
    if "歪曲事实" in text:
        risk_items.append(
            RiskItem(
                id=str(uuid.uuid4()),
                type="factual_claim",
                label="事实判断",
                span="歪曲事实",
                start=s2,
                end=e2,
                severity=1,
                confidence=0.55,
                explanation="「歪曲事实」是一个事实性判断，如有证据支撑则属于正当批评。",
                possible_effect="如果确实存在事实错误，则是有价值的公共监督。",
                recommended_tools=["evidence_qualifier"],
            )
        )

    return AnalysisResult(
        analysis_id=aid,
        risk_level="low",
        risk_score=18,
        confidence=0.75,
        summary="文本是对视频内容的公共批评，虽然包含对创作者动机的推断，但在公共讨论语境中属于合理的评论范畴。属于正当批评，风险较低。",
        core_intent="批评视频创作者为追求流量而歪曲事实的行为",
        core_facts=["存在一个视频", "视频内容可能存在事实偏差"],
        user_position="对视频内容持批评态度的观众",
        emotion=EmotionResult(
            primary="不满",
            secondary="担忧",
            intensity=2,
            tone="批评性",
        ),
        tendencies=TendencyResult(
            fact_inference=45,
            behavior_personality=30,
            individual_group=15,
            cooperation_conflict=35,
            specific_abstract=40,
            solution_venting=45,
            open_judgment=35,
        ),
        risk_items=risk_items,
        audience_reactions=[
            AudienceReaction(
                audience="视频创作者",
                reaction="可能接受批评为公共监督，也可能觉得被针对",
                likelihood="low",
            ),
        ],
        conflict_path=[
            "视频内容争议 → 批评动机推断 → 公共讨论（风险低）",
        ],
        recommended_tools=[
            RecommendedTool(
                tool="evidence_qualifier",
                label="证据限定",
                description="为事实性判断添加证据依据，如「看起来」「从内容判断」。",
            ),
        ],
    )


def _build_case4_rewrite(text: str, mode: str) -> RewriteResult:
    labels = {"preserve": "保留情感", "balanced": "平衡改写", "public": "公开发布"}
    if mode == "preserve":
        new_text = text  # minimal changes needed
        changes = [
            RewriteChange(
                original="为了流量",
                replacement="看起来像是在追求流量",
                reason="添加主观限定，降低意图推断的绝对性。",
            ),
        ]
        quality = RewriteQuality(
            semantic_preservation=0.95,
            stance_preservation=0.95,
            emotion_preservation=0.95,
            risk_reduction=0.3,
            naturalness=0.95,
        )
    elif mode == "balanced":
        new_text = text.replace("为了流量", "似乎更注重流量").replace("歪曲事实", "可能存在事实偏差")
        changes = [
            RewriteChange(
                original="为了流量",
                replacement="似乎更注重流量",
                reason="将动机推断转为客观观察。",
            ),
            RewriteChange(
                original="歪曲事实",
                replacement="可能存在事实偏差",
                reason="添加不确定性限定。",
            ),
        ]
        quality = RewriteQuality(
            semantic_preservation=0.85,
            stance_preservation=0.85,
            emotion_preservation=0.7,
            risk_reduction=0.5,
            naturalness=0.9,
        )
    else:  # public
        new_text = text.replace("为了流量", "似乎更关注流量和点击").replace("歪曲事实", "内容有值得商榷的地方")
        changes = [
            RewriteChange(
                original="为了流量",
                replacement="似乎更关注流量和点击",
                reason="公开发布场景需要更客观的表述。",
            ),
            RewriteChange(
                original="歪曲事实",
                replacement="内容有值得商榷的地方",
                reason="将绝对化判断转为开放性讨论。",
            ),
        ]
        quality = RewriteQuality(
            semantic_preservation=0.75,
            stance_preservation=0.75,
            emotion_preservation=0.5,
            risk_reduction=0.65,
            naturalness=0.9,
        )
    return RewriteResult(mode=mode, label=labels[mode], text=new_text, changes=changes, quality=quality)


# ===========================================================================
# Generic fallback
# ===========================================================================

def _build_generic_analysis(text: str) -> AnalysisResult:
    aid = str(uuid.uuid4())
    return AnalysisResult(
        analysis_id=aid,
        risk_level="moderate",
        risk_score=35,
        confidence=0.65,
        summary="文本包含一些可能引起误解或不适的表述，建议注意用语的准确性和对他人的尊重。",
        core_intent="表达个人观点或情绪",
        core_facts=["文本包含主观评价性内容"],
        user_position="表达个人观点的说话者",
        emotion=EmotionResult(
            primary="中性",
            secondary="轻微不满",
            intensity=2,
            tone="陈述性",
        ),
        tendencies=TendencyResult(
            fact_inference=45,
            behavior_personality=40,
            individual_group=30,
            cooperation_conflict=35,
            specific_abstract=40,
            solution_venting=45,
            open_judgment=40,
        ),
        risk_items=[
            RiskItem(
                id=str(uuid.uuid4()),
                type="general",
                label="潜在风险",
                span=text[:min(10, len(text))],
                start=0,
                end=min(10, len(text)),
                severity=2,
                confidence=0.6,
                explanation="文本中可能存在需要进一步分析的表述，建议人工审核。",
                possible_effect="取决于具体语境和受众。",
                recommended_tools=["subjective_expression"],
            ),
        ],
        audience_reactions=[
            AudienceReaction(
                audience="一般受众",
                reaction="可能感到轻微不适",
                likelihood="low",
            ),
        ],
        conflict_path=[],
        recommended_tools=[
            RecommendedTool(
                tool="subjective_expression",
                label="主观化表达",
                description="将客观断言转为个人感受表达。",
            ),
        ],
    )


def _build_generic_rewrite(text: str, mode: str) -> RewriteResult:
    labels = {"preserve": "保留情感", "balanced": "平衡改写", "public": "公开发布"}
    return RewriteResult(
        mode=mode,
        label=labels[mode],
        text=text,
        changes=[],
        quality=RewriteQuality(
            semantic_preservation=0.9,
            stance_preservation=0.9,
            emotion_preservation=0.9,
            risk_reduction=0.3,
            naturalness=0.9,
        ),
    )


# ===========================================================================
# Case matcher
# ===========================================================================

def _match_case(text: str) -> str | None:
    """Return the case key if text matches one of the 4 example cases."""
    if CASE1_TEXT in text:
        return "case1"
    if CASE2_TEXT in text:
        return "case2"
    if CASE3_TEXT in text:
        return "case3"
    if CASE4_TEXT in text:
        return "case4"
    return None


# ===========================================================================
# Public API
# ===========================================================================

def mock_analyze(
    text: str,
    scene: str,
    audience: str,
    relationship: str,
) -> AnalysisResult:
    """Return a mock AnalysisResult based on the input text."""
    case = _match_case(text)
    builders = {
        "case1": _build_case1_analysis,
        "case2": _build_case2_analysis,
        "case3": _build_case3_analysis,
        "case4": _build_case4_analysis,
    }
    builder = builders.get(case, None)
    if builder:
        return builder(text)
    return _build_generic_analysis(text)


def mock_rewrite(
    text: str,
    analysis: AnalysisResult,
    mode: str,
) -> RewriteResult:
    """Return a mock RewriteResult for the given mode."""
    case = _match_case(text)
    builders = {
        "case1": _build_case1_rewrite,
        "case2": _build_case2_rewrite,
        "case3": _build_case3_rewrite,
        "case4": _build_case4_rewrite,
    }
    builder = builders.get(case, None)
    if builder:
        return builder(text, mode)
    return _build_generic_rewrite(text, mode)


def mock_transform(
    text: str,
    tool: str,
    span: str,
    start: int,
    end: int,
) -> TransformResult:
    """Return a mock TransformResult applying the specified tool to the span."""
    tool_labels = {
        "identity_neutralize": "身份中立化",
        "scope_limiter": "范围限定",
        "subjective_expression": "主观化表达",
        "degree_softener": "程度弱化",
        "fact_description": "事实描述",
        "behavior_focus": "行为聚焦",
        "perspective_switch": "视角切换",
        "evidence_qualifier": "证据限定",
    }
    label = tool_labels.get(tool, tool)

    # Generate a plausible transformation based on the tool type
    if tool == "identity_neutralize":
        replacement = "有些人"
        changes = [RewriteChange(original=span, replacement=replacement, reason=f"使用{label}移除身份标签。")]
    elif tool == "scope_limiter":
        replacement = f"某些情况下的{span}"
        changes = [RewriteChange(original=span, replacement=replacement, reason=f"使用{label}缩小评价范围。")]
    elif tool == "subjective_expression":
        replacement = f"我觉得{span}"
        changes = [RewriteChange(original=span, replacement=replacement, reason=f"使用{label}转为个人感受。")]
    elif tool == "degree_softener":
        replacement = f"可能有些{span}"
        changes = [RewriteChange(original=span, replacement=replacement, reason=f"使用{label}弱化程度。")]
    elif tool == "fact_description":
        replacement = f"观察到{span}"
        changes = [RewriteChange(original=span, replacement=replacement, reason=f"使用{label}转为事实描述。")]
    elif tool == "behavior_focus":
        replacement = f"这个行为表现为{span}"
        changes = [RewriteChange(original=span, replacement=replacement, reason=f"使用{label}聚焦行为。")]
    elif tool == "perspective_switch":
        replacement = f"也许{span}是有原因的"
        changes = [RewriteChange(original=span, replacement=replacement, reason=f"使用{label}切换视角。")]
    elif tool == "evidence_qualifier":
        replacement = f"从内容来看{span}"
        changes = [RewriteChange(original=span, replacement=replacement, reason=f"使用{label}添加证据限定。")]
    else:
        replacement = span
        changes = [RewriteChange(original=span, replacement=replacement, reason=f"应用{label}工具。")]

    transformed_text = text[:start] + replacement + text[end:]

    return TransformResult(
        original_text=text,
        transformed_text=transformed_text,
        tool=tool,
        changes=changes,
    )


def mock_compare(original: str, rewritten: str) -> CompareResult:
    """Return a mock CompareResult by performing character-level diff."""
    # Delegate to the actual comparison service logic
    from app.services.comparison_service import _build_diff_segments

    segments = _build_diff_segments(original, rewritten)
    return CompareResult(
        original=original,
        rewritten=rewritten,
        segments=segments,
    )
