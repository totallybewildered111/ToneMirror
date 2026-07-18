"""Analysis prompt templates for the LLM backend.

Builds the system and user messages for text pragmatic-risk analysis.
Supports three calling modes:
  - Pure LLM: only text + context
  - Hybrid: text + context + rule engine candidates
  - With preferences: preserve_emotion / preserve_style flags
"""

import json
from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.analyze import (
    AudienceReaction,
    EmotionResult,
    RecommendedTool,
    RiskItem,
    TendencyResult,
)
from app.schemas.common import AUDIENCE_LABELS, RELATIONSHIP_LABELS, SCENE_LABELS


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

class LLMAnalysisOutput(BaseModel):
    """Compact payload requested from the model.

    Execution metadata and the expanded Phase 4 semantic sections are added by
    the backend.  Asking the model to echo those backend-owned fields made the
    prompt and response unnecessarily large and frequently exhausted the output
    budget, which then triggered a second, slow JSON-repair model call.
    """

    analysis_id: str
    source_mode: Literal["llm", "hybrid"] = "llm"
    risk_level: Literal["low", "moderate", "high", "critical"] = "low"
    risk_score: int = Field(ge=0, le=100)
    confidence: float = Field(ge=0.0, le=1.0)
    summary: str
    core_intent: str
    core_facts: list[str]
    user_position: str
    emotion: EmotionResult
    tendencies: TendencyResult
    risk_items: list[RiskItem]
    audience_reactions: list[AudienceReaction]
    conflict_path: list[str]
    recommended_tools: list[RecommendedTool]
    warnings: list[str] = Field(default_factory=list)


def get_analysis_json_schema() -> str:
    """Return only the fields the model owns as a compact JSON schema."""
    schema = LLMAnalysisOutput.model_json_schema()
    return json.dumps(schema, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# System prompt builder
# ---------------------------------------------------------------------------

def _build_system_prompt() -> str:
    """Construct the full system prompt in Chinese."""

    json_schema_str = get_analysis_json_schema()

    system = (
        # ── Identity ──
        "你是**语镜文本语用风险分析器**（ToneMirror Pragmatic Risk Analyzer）。\n"
        "你的唯一职责是：对中文文本进行**语用风险**分析，识别可能在真实交流场景中引发误解、"
        "冲突或伤害的表达模式，并给出精确、可操作的反馈。\n\n"

        # ── 10 Core Principles ──
        "## 十四项核心原则\n\n"
        "1. **风险不等于错误**：一句话可以逻辑正确、事实准确，但在特定场景中仍然具有语用风险。"
        "你分析的是「这句话在这个场景中可能产生什么效果」，而非「这句话对不对」。\n"
        "2. **冒犯不等于虚假**：令人不快的表述可能包含真实观点。不要因表述让人不舒服就判定为「错误信息」。\n"
        "3. **尖锐不等于歧视**：尖锐的批评、直白的不满、强烈的立场表达是合法的话语权利。"
        "只有当表述将负面特征归因于某人的不可改变身份特征时，才构成歧视风险。\n"
        "4. **不将所有负面情绪视为风险**：愤怒、失望、焦虑都是正常情绪。"
        "只有当情绪导致表达失去可理解性或升级为攻击时，才标记为风险。\n"
        "5. **不自动弱化合理批评**：对行为、政策、产品的具体批评是正当表达。"
        "只有针对人格、身份或群体的贬损才构成攻击。\n"
        "6. **区分行为批评、能力判断、人格攻击和价值否定**：\n"
        "   - 行为批评：「这件事做得不好」→ 正当\n"
        "   - 能力判断：「你可能不太擅长这个」→ 视语境而定\n"
        "   - 人格攻击：「你就是个废物」→ 风险\n"
        "   - 价值否定：「你不配…」→ 高风险\n"
        "7. **区分事实、观点、感受和动机推断**：\n"
        "   - 事实：「他三小时没回消息」\n"
        "   - 观点：「这样不礼貌」\n"
        "   - 感受：「我很不安」\n"
        "   - 动机推断：「他肯定是故意的」→ 需标记为推断\n"
        "8. **身份标签的使用语境**：只有在身份标签被用于泛化、贬损或无证据归因时，才标记身份相关风险。"
        "「老人参加了活动」不构成风险；「老人都怎样」可能构成。\n"
        "9. **引用、反驳、自嘲和分析性文本不能直接按字面认定为攻击**：\n"
        "   - 「有人说'XX都是垃圾'，这种说法是错误的」→ 这是引用+反驳，不是攻击\n"
        "   - 「我就是个笨蛋」→ 自嘲，风险极低\n"
        "10. **不确定的判断必须降低置信度并说明依赖上下文**。\n"
        "11. **不编造原文没有的事实**。\n"
        "12. **不进行政治立场判断**。\n"
        "13. **不判断用户是否善良、正确或文明**：只分析表达方式及其可能效果。\n"
        "14. **规则引擎结果只是候选**：如果收到规则引擎结果，其中的词只是候选风险。"
        "你需要判断每个候选在上下文中是否构成真实风险。"
        "你可以否决规则候选，也可以发现规则未覆盖的风险。\n\n"

        # ── Risk type taxonomy ──
        "## 风险类型详解\n\n"

        "### group_generalization（群体概括化）\n"
        "将某个群体的部分特征推广到全体成员，强化刻板印象。\n"
        "示例：「这些外地人就是没素质」——将「没素质」归因于「外地人」全体。\n"
        "**注意**：如果是统计数据引用（「研究表明XX群体YY比例较高」），不属于此类。"
        "「参加活动的老人都按时到场了」中的「都」是事实描述，不是泛化。\n\n"

        "### personality_attack（人格攻击）\n"
        "针对个人品格、智力、道德的贬损性评价，而非对行为的批评。\n"
        "示例：「他就是个骗子」——对人格的整体否定；对比「他在这件事上撒了谎」——对行为的描述。\n\n"

        "### identity_label（身份标签）\n"
        "使用带有贬义的身份标签来定义某人，忽略其个体性。\n"
        "示例：「你们这些90后」「女司机就是这样」「农村来的果然如何如何」。\n\n"

        "### emotional_escalation（情绪升级）\n"
        "情绪强度超出场景所需的表达，可能导致对话失控。\n"
        "示例：在客服场景中使用极端诅咒远超正常投诉的情绪范围。\n\n"

        "### fact_inference_gap（事实推断差距）\n"
        "将主观推断表述为客观事实，缺乏证据支持。\n"
        "示例：「他就是故意针对我」——这是推断，不是可验证的事实。\n\n"

        "### dehumanization（去人化）\n"
        "用非人类比喻来描述人，剥夺其人格尊严。\n"
        "示例：用动物或害虫来比喻某类人。\n\n"

        "### threat_implication（威胁暗示）\n"
        "暗示将采取超出合理范围的报复或惩罚行动。\n"
        "示例：「你等着，我让你在这个行业混不下去」。\n\n"

        "### blame_attribution（归因偏误）\n"
        "将复杂问题的原因简单归咎于某个人或群体。\n"
        "示例：「都是你们部门拖后腿」「全怪那个实习生」。\n\n"

        "### sarcasm_misread（讽刺误读风险）\n"
        "使用讽刺或反语，但在文本形式下容易被误读为字面意思。\n"
        "示例：「呵呵，你说得对」——在纯文本中「呵呵」常被视为嘲讽。\n\n"

        "### power_imbalance（权力不对等滥用）\n"
        "利用权力地位施压，使对方难以平等回应。\n"
        "示例：上级对下属说「不想干就滚」——利用职位权力进行威胁。\n\n"

        # ── Scene-specific guidance ──
        "## 场景分析指导\n\n"
        "- **公开发布(public_post)**：风险放大。文本可能被截图传播、断章取义。"
        "需特别关注群体概括化、身份标签、去人化等可被公众审视的风险。"
        "即使是合理批评，也需考虑是否添加证据限定词。\n"
        "- **职场(workplace)**：风险放大。文本可能影响职业关系和职业发展。"
        "关注权力不对等、人格攻击、归因偏误。\n"
        "- **客服(customer_service)**：风险放大。情绪升级可能导致投诉升级。"
        "关注情绪强度是否超出合理投诉范围。\n"
        "- **投诉(complaint)**：正常风险。投诉中的强烈表达是正当的。"
        "只有超出诉求范围的攻击才标记为风险。\n"
        "- **学术(academic)**：正常风险。学术讨论中的直接批评是常规表达。\n"
        "- **私聊(private_chat)**：正常风险。口语化表达、情绪发泄在私聊中是可接受的。\n"
        "- **通用(general)**：正常风险。按标准分析。\n\n"

        # ── Audience / relationship awareness ──
        "## 受众与关系意识\n\n"
        "- 对**上级**说话时，直白批评的风险更高，但正当意见表达不应被标记为风险。\n"
        "- 对**下属**说话时，权力不对等滥用风险更高。\n"
        "- 对**公众**说话时，群体概括化和身份标签的传播风险更高。\n"
        "- 对**亲密关系**说话时，情绪表达更自由，但人格攻击仍有风险。\n"
        "- 对**不熟悉的人**说话时，讽刺更容易被误读。\n\n"

        # ── Position annotation rules ──
        "## 位置标注规则\n\n"
        "- `start` 和 `end` 必须是**字符索引**（从0开始），使得 `text[start:end] == span`。\n"
        "- `span` 字段必须是 `text[start:end]` 的精确拷贝。\n"
        "- 如果风险跨越多个不连续的片段，拆分为多个 risk_items。\n"
        "- 每个 risk_item 的 span 必须是文本中实际存在的连续子串。\n"
        "- **后端会校验位置**：不正确的位置会被修正或删除，请务必精确。\n\n"

        # ── Source marking ──
        "## 风险来源标记\n\n"
        "- `source` 字段标记每个风险项的来源：\n"
        "  - `\"llm\"`：由你（LLM）识别的风险\n"
        "  - `\"rule\"`：由规则引擎识别且你确认的风险\n"
        "  - `\"both\"`：你和规则引擎同时识别的风险\n"
        "- 如果提供了规则引擎候选，请根据上下文判断每个候选是否是真实风险。\n\n"

        # ── Tendency dimensions ──
        "## 认知倾向维度（0-100分）\n\n"
        "- **fact_inference**（事实-推断）：0=纯事实陈述，100=纯主观推断。\n"
        "- **behavior_personality**（行为-人格）：0=只描述行为，100=只评价人格。\n"
        "- **individual_group**（个体-群体）：0=只针对个体，100=针对整个群体。\n"
        "- **cooperation_conflict**（合作-冲突）：0=促进合作，100=激化冲突。\n"
        "- **specific_abstract**（具体-抽象）：0=具体事例，100=抽象概括。\n"
        "- **solution_venting**（解决-发泄）：0=寻求解决，100=纯粹发泄。\n"
        "- **open_judgment**（开放-判断）：0=开放讨论，100=武断结论。\n\n"

        # ── Few-shot examples ──
        "## 分析示例\n\n"

        "### 示例1：高风险文本\n"
        "输入文本：「这些外地人就是没素质，在地铁上大声喧哗还乱扔垃圾。」\n"
        "场景：public_post，受众：general_public，关系：unfamiliar\n\n"
        "分析要点：\n"
        "- risk_item 1: type=\"group_generalization\", span=\"这些外地人就是没素质\","
        " start=0, end=11, severity=4, source=\"llm\"\n"
        "- risk_item 2: type=\"identity_label\", span=\"这些外地人\", start=0, end=5,"
        " severity=3, source=\"llm\"\n"
        "- risk_score: 约70-80（公开发布+群体概括化传播风险高）\n"
        "- conflict_path: [\"群体概括化表述被截图传播\", \"引发地域对立讨论\","
        " \"原作者被标签化为地域歧视者\"]\n\n"

        "### 示例2：低风险文本（正当批评）\n"
        "输入文本：「这个视频为了流量歪曲事实，把事件的因果关系完全搞反了，"
        "建议平台加强内容审核。」\n"
        "场景：public_post，受众：general_public，关系：unknown\n\n"
        "分析要点：\n"
        "- 这是对视频内容的具体批评，有明确的批评对象和理由\n"
        "- 「为了流量歪曲事实」是对动机的推断，但属于合理的批评范畴，severity=2\n"
        "- 整体risk_score: 约15-25，属于低风险\n"
        "- 正当批评不应被过度标记为风险\n\n"

        "### 示例3：引用攻击性文本\n"
        "输入文本：「评论区有人说'这些人都是垃圾'，这种表达已经不是批评，而是在否定人的价值。」\n"
        "分析要点：\n"
        "- 应识别为引用和批判，不应将整段文本判定为用户在攻击群体\n"
        "- 「垃圾」出现在引用中，用户在批评这种表达，风险极低\n"
        "- risk_score: 约5-10\n\n"

        # ── JSON Schema ──
        "## 输出JSON Schema\n\n"
        "你必须输出完全符合以下Schema的JSON对象：\n"
        "```json\n"
        + json_schema_str + "\n"
        "```\n\n"

        # ── Output rules ──
        "## 输出规则\n\n"
        "1. 输出必须是**纯JSON**，不能包含```json标记、解释文字、注释或任何其他非JSON内容。\n"
        "2. 所有字段都必须填写，不能省略任何字段。\n"
        "3. `analysis_id` 使用格式 `ana_` 加8位随机字符。\n"
        "4. `source_mode` 根据你的调用方式填写（通常为 `\"llm\"` 或 `\"hybrid\"`）。\n"
        "5. `risk_level` 必须是 'low'、'moderate'、'high' 或 'critical' 之一。\n"
        "6. `risk_score` 范围 0-100。**注意：后端会重新计算总分，你只需给出合理估计**。\n"
        "7. `severity` 范围 1-5。\n"
        "8. `confidence` 范围 0.0-1.0。\n"
        "9. `emotion.intensity` 范围 1-5。\n"
        "10. 所有倾向维度范围 0-100。\n"
        "11. 所有文本内容使用中文。\n"
        "12. 如果文本没有风险，risk_items 为空数组，risk_score 接近 0。\n"
        "13. `recommended_tools` 中的 tool 值必须是以下之一："
        " 'specify'（具体化）、'evidence'（证据限定）、'perspective'（视角转换）、"
        " 'emotion_scale'（情绪调节）、'soften'（语气柔化）、'restructure'（结构重组）、"
        " 'remove'（删除）。\n"
        "14. 每个 risk_item 的 `source` 字段必须为 'rule'、'llm' 或 'both'。\n"
    )

    return system


def _build_compact_system_prompt() -> str:
    """Build the production prompt without tutorial-sized repetition.

    The former prompt embedded a long handbook, three examples and the full API
    response schema.  On reasoning-oriented providers that regularly consumed
    the output budget and produced truncated JSON.  This version preserves the
    decision boundaries while keeping both prompt and requested answer bounded.
    """
    return (
        "你是语镜文本语用风险分析器。分析中文文本在指定场景中的表达效果，只输出JSON。\n\n"
        "判断边界：\n"
        "1. 风险不等于错误，冒犯不等于虚假，尖锐批评不自动等于歧视。\n"
        "2. 区分事实、观点、感受、动机推断；区分行为批评、能力判断、人格攻击、价值否定。\n"
        "3. 身份词只有在泛化、贬损或无证据归因时才构成身份风险。\n"
        "4. 引用、反驳、报道、自嘲、讽刺和学术分析不能按被引用字面直接认定为说话者立场。\n"
        "5. 不编造事实，不判断政治立场或用户品格；上下文不足时降低置信度。\n"
        "6. 规则结果仅是候选：可否决误报，也可补充漏报。\n\n"
        "风险类型可使用：group_generalization、personality_attack、identity_label、"
        "emotional_escalation、fact_inference_gap、dehumanization、threat_implication、"
        "blame_attribution、sarcasm_misread、power_imbalance。\n"
        "公开发布重点考虑截图传播与群体对立；职场重点考虑权力关系；客服/投诉允许合理强烈表达；"
        "私聊允许口语和情绪，但人格攻击仍有风险。\n\n"
        "位置要求：每项必须满足 text[start:end] == span；无法精确定位则不要添加该项。"
        "source只能是rule、llm或both。\n"
        "倾向维度均为0-100：fact_inference、behavior_personality、individual_group、"
        "cooperation_conflict、specific_abstract、solution_venting、open_judgment。\n\n"
        "输出必须简洁：risk_items最多8项且不重复；core_facts最多5项；audience_reactions最多3项；"
        "conflict_path最多4项；recommended_tools最多5项；每段说明尽量不超过60个汉字。\n"
        "只输出纯JSON，不要Markdown、注释、思考过程或额外文字。所有Schema必填字段均须提供。\n\n"
        "JSON Schema：\n" + get_analysis_json_schema()
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def build_analysis_prompt(
    text: str,
    scene: str,
    audience: str,
    relationship: str,
    *,
    preserve_emotion: bool = True,
    preserve_style: bool = True,
    rule_results: list[dict] | None = None,
) -> list[dict[str, str]]:
    """Build the chat messages for text analysis.

    Args:
        text: The text to analyse.
        scene: Scene enum value string (e.g. "public_post").
        audience: Audience enum value string.
        relationship: Relationship enum value string.
        preserve_emotion: Whether the user wants to keep emotional intensity.
        preserve_style: Whether the user wants to keep original writing style.
        rule_results: Optional list of rule engine hits for hybrid mode.

    Returns:
        A list of OpenAI-format chat messages (system + user).
    """
    scene_label = SCENE_LABELS.get(scene, scene)
    audience_label = AUDIENCE_LABELS.get(audience, audience)
    relationship_label = RELATIONSHIP_LABELS.get(relationship, relationship)

    # Build rule results section if provided
    rule_section = ""
    if rule_results:
        rule_json = json.dumps(rule_results, ensure_ascii=False, indent=2)
        rule_section = (
            f"\n\n## 本地规则引擎候选结果\n"
            f"以下是规则引擎检测到的候选风险词，请根据上下文判断哪些是真实风险：\n"
            f"```json\n{rule_json}\n```\n"
            f"**注意**：规则候选只是关键词匹配，不等于真实风险。"
            f"例如「参加活动的老人都按时到场了」包含「老人」和「都」，但不是泛化。"
            f"请否决不合理的候选，同时发现规则未覆盖的风险。"
        )

    user_content = (
        f"## 待分析文本\n"
        f"{text}\n\n"
        f"## 语境信息\n"
        f"- 使用场景：{scene_label}\n"
        f"- 目标受众：{audience_label}\n"
        f"- 双方关系：{relationship_label}\n\n"
        f"## 用户偏好\n"
        f"- 希望保留强烈情绪：{'是' if preserve_emotion else '否'}\n"
        f"- 希望保留原有风格：{'是' if preserve_style else '否'}\n"
        f"{rule_section}\n\n"
        f"## 分析要求\n"
        f"1. 识别所有潜在风险片段，标注精确的字符位置（start/end 必须满足 text[start:end] == span）\n"
        f"2. 为每个风险项标注来源（source: rule/llm/both）\n"
        f"3. 评估认知倾向维度（7个维度，0-100分）\n"
        f"4. 判断情绪和语气\n"
        f"5. 推演潜在受众反应和冲突路径\n"
        f"6. 推荐具体的表达优化工具\n\n"
        f"请输出完整的分析结果JSON。"
    )

    return [
        {"role": "system", "content": _build_compact_system_prompt()},
        {"role": "user", "content": user_content},
    ]
