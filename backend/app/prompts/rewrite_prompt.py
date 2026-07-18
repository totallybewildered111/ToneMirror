"""Rewrite prompt templates for the LLM backend.

Builds mode-aware rewrite prompts that preserve the author's intent
while reducing pragmatic risk identified during analysis.
"""

import json

from app.schemas.rewrite import RewriteResult


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------

def get_rewrite_json_schema() -> str:
    """Return the RewriteResult JSON schema as a formatted string."""
    schema = RewriteResult.model_json_schema()
    return json.dumps(schema, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# Mode-specific instruction blocks
# ---------------------------------------------------------------------------

_MODE_INSTRUCTIONS: dict[str, str] = {
    "preserve": (
        "## 模式：preserve（保留改写）\n\n"
        "目标：仅修改高风险片段（severity >= 3），其余部分保持原样。\n\n"
        "规则：\n"
        "1. **只改必须改的**：只修改 severity >= 3 的风险片段，severity < 3 的保持不动。\n"
        "2. **保留情绪强度**：愤怒仍然要表达愤怒，不满仍然要表达不满，只是去掉最危险的部分。\n"
        "3. **保留立场**：作者支持什么、反对什么，改写后必须完全一致。\n"
        "4. **最小化改动**：能用一个词替换的不要用一句话替换。\n"
        "5. **保留口语风格**：不要给口语化的文本加上书面语修饰。\n\n"
        "质量目标：emotion_preservation >= 0.85，risk_reduction >= 0.3\n"
    ),
    "balanced": (
        "## 模式：balanced（平衡改写）\n\n"
        "目标：在安全与表达之间取得平衡，减少概括化，增加具体性。\n\n"
        "规则：\n"
        "1. **减少概括化**：将「他们都XX」改为「我遇到的部分XX确实XX」或加上具体事例。\n"
        "2. **增加证据限定**：对于推断性陈述，加上「据我观察」「在我看来」等限定词。\n"
        "3. **保留核心立场**：改写后读者必须能清楚理解作者的态度。\n"
        "4. **自然对话感**：改写后的文本应该像正常人说的话，不能像官方声明。\n"
        "5. **调整语气但不消除情绪**：允许表达不满，但用更具体的方式。\n\n"
        "质量目标：semantic_preservation >= 0.7，risk_reduction >= 0.5\n"
    ),
    "public": (
        "## 模式：public（公开发布改写）\n\n"
        "目标：确保文本经得起截图传播和公众审视。\n\n"
        "规则：\n"
        "1. **截图测试**：想象这段文字被截图发到微博/微信，作者能否坦然面对？\n"
        "2. **添加证据限定**：所有推断性陈述都需要加上「据我了解」「从我的经历来看」等。\n"
        "3. **去除可被断章取义的表述**：如果一句话脱离上下文后看起来很糟糕，就改写它。\n"
        "4. **去除所有身份标签**：不使用「外地人」「女司机」「90后」等群体标签。\n"
        "5. **用事实替代评价**：把「没素质」改为具体的行为描述「在地铁上大声播放音乐」。\n"
        "6. **保留建设性观点**：批评和建议可以保留，但需要基于事实。\n\n"
        "质量目标：risk_reduction >= 0.75，naturalness >= 0.8\n"
    ),
}


_MODE_LABELS: dict[str, str] = {
    "preserve": "保留改写",
    "balanced": "平衡改写",
    "public": "公开发布改写",
}


# ---------------------------------------------------------------------------
# Few-shot examples per mode
# ---------------------------------------------------------------------------

_MODE_EXAMPLES: dict[str, str] = {
    "preserve": (
        "### 示例：preserve 模式\n"
        "原文：「这些外地人就是没素质，在地铁上大声喧哗还乱扔垃圾。」\n"
        "风险项：group_generalization(severity=4), identity_label(severity=3)\n\n"
        "改写结果：\n"
        "「在地铁上大声喧哗还乱扔垃圾，这种行为确实让人不舒服。」\n"
        "- 改动1：「这些外地人就是没素质」变为「这种行为确实让人不舒服」"
        "（移除身份标签和群体概括，保留对行为的批评）\n"
        "- 保留了不满情绪和对不文明行为的批评\n"
    ),
    "balanced": (
        "### 示例：balanced 模式\n"
        "原文：「这些外地人就是没素质，在地铁上大声喧哗还乱扔垃圾。」\n\n"
        "改写结果：\n"
        "「今天在地铁上遇到几个人大声喧哗还乱扔垃圾，这种公共场合的不文明行为确实让人很无语。」\n"
        "- 改动1：将群体概括「这些外地人」改为具体经历「今天遇到几个人」\n"
        "- 改动2：将人格评价「没素质」改为行为描述「不文明行为」\n"
        "- 保留了不满情绪，但增加了具体性和客观性\n"
    ),
    "public": (
        "### 示例：public 模式\n"
        "原文：「这些外地人就是没素质，在地铁上大声喧哗还乱扔垃圾。」\n\n"
        "改写结果：\n"
        "「今天乘地铁时看到有人在车厢里大声外放还乱扔垃圾，公共空间的不文明行为确实需要"
        "大家一起监督改善。」\n"
        "- 改动1：完全去除群体标签，用「有人」替代\n"
        "- 改动2：将「没素质」替换为「不文明行为」\n"
        "- 改动3：增加建设性收尾，使整体更积极\n"
        "- 截图测试通过：即使被传播也不会引发争议\n"
    ),
}


# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------

def _build_system_prompt(mode: str) -> str:
    """Build the system prompt for the rewrite task."""
    json_schema = get_rewrite_json_schema()
    mode_instructions = _MODE_INSTRUCTIONS.get(mode, _MODE_INSTRUCTIONS["balanced"])
    mode_example = _MODE_EXAMPLES.get(mode, _MODE_EXAMPLES["balanced"])
    mode_label = _MODE_LABELS.get(mode, mode)

    return (
        f"你是**语镜改写引擎**（ToneMirror Rewrite Engine）。\n"
        f"你的职责是根据语用风险分析结果，对文本进行**{mode_label}**，"
        f"在降低风险的同时最大限度保留作者的原意和表达风格。\n\n"

        f"## 核心原则\n\n"
        f"1. **核心意思不变**：改写后读者必须能理解作者想传达的主要信息。\n"
        f"2. **立场不变**：作者支持什么、反对什么，改写后不能翻转。\n"
        f"3. **合理情绪保留**：正当的愤怒、不满、批评应该被保留，只是表达方式更安全。\n"
        f"4. **不过度净化**：不要把有棱角的话变成毫无意义的客套话或官方声明。\n"
        f"5. **自然流畅**：改写后的文本必须像正常人说的话。\n"
        f"6. **精确修改**：changes 中的 original 必须与原文完全匹配，replacement 是替换后的文本。\n\n"

        f"{mode_instructions}\n"

        f"## 改写示例\n\n"
        f"{mode_example}\n"

        f"## 输出 JSON Schema\n\n"
        f"你必须输出完全符合以下Schema的JSON对象：\n"
        f"```json\n{json_schema}\n```\n\n"

        f"## 输出规则\n\n"
        f"1. 输出必须是**纯JSON**，不包含代码块标记或任何解释文字。\n"
        f"2. `mode` 字段必须为 '{mode}'。\n"
        f"3. `label` 字段为 '{mode_label}'。\n"
        f"4. `changes` 中每项的 `original` 必须能在原文中找到。\n"
        f"5. `quality` 中各项范围 0.0-1.0，包括 `over_sanitization`（过度净化程度，0=无净化，1=完全净化成空话）。\n"
        f"6. `text` 是改写后的完整文本，必须自然连贯。\n"
        f"7. 所有文本内容使用中文。\n"
        f"8. `warnings` 中列出改写过程中的注意事项（如被迫做的妥协），可为空数组。\n"
        f"9. 严格评估 over_sanitization：如果改写把有棱角的批评变成了空洞客套话，over_sanitization 应 > 0.5。\n"
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def build_rewrite_prompt(
    text: str,
    analysis_result: dict,
    mode: str = "balanced",
) -> list[dict[str, str]]:
    """Build the chat messages for text rewrite.

    Args:
        text: Original text to rewrite.
        analysis_result: The full analysis result dict containing
            core_intent, core_facts, risk_items, recommended_tools,
            conflict_path, tendencies, emotion, etc.
        mode: One of "preserve", "balanced", "public".

    Returns:
        A list of OpenAI-format chat messages.
    """
    # Extract full context from the analysis result
    core_intent = analysis_result.get("core_intent", "")
    core_facts = analysis_result.get("core_facts", [])
    emotion = analysis_result.get("emotion", {})
    tendencies = analysis_result.get("tendencies", {})
    conflict_path = analysis_result.get("conflict_path", [])
    recommended_tools = analysis_result.get("recommended_tools", [])

    # Risk items with full detail (spans, severity, type, explanation)
    risk_items = []
    for ri in analysis_result.get("risk_items", []):
        risk_items.append({
            "type": ri.get("type", ""),
            "label": ri.get("label", ""),
            "span": ri.get("span", ""),
            "start": ri.get("start", 0),
            "end": ri.get("end", 0),
            "severity": ri.get("severity", 1),
            "confidence": ri.get("confidence", 0.0),
            "explanation": ri.get("explanation", ""),
            "possible_effect": ri.get("possible_effect", ""),
            "recommended_tools": ri.get("recommended_tools", []),
        })

    analysis_context = json.dumps(
        {
            "core_intent": core_intent,
            "core_facts": core_facts,
            "emotion": emotion,
            "tendencies": tendencies,
            "risk_items": risk_items,
            "recommended_tools": recommended_tools,
            "conflict_path": conflict_path,
        },
        ensure_ascii=False,
        indent=2,
    )

    mode_label = _MODE_LABELS.get(mode, mode)

    user_content = (
        f"## 原始文本\n"
        f"{text}\n\n"
        f"## 风险分析结果\n"
        f"```json\n{analysis_context}\n```\n\n"
        f"## 改写模式：{mode_label}（{mode}）\n\n"
        f"## 改写要求\n"
        f"1. 根据上述风险分析结果，对原文进行{mode_label}\n"
        f"2. `changes` 中每项的 `original` 必须与原文中的文本精确匹配\n"
        f"3. `text` 是改写后的完整文本，应用了所有 changes\n"
        f"4. 严格评估 quality 各项指标\n"
        f"5. 输出完整的 RewriteResult JSON\n"
    )

    return [
        {"role": "system", "content": _build_system_prompt(mode)},
        {"role": "user", "content": user_content},
    ]
