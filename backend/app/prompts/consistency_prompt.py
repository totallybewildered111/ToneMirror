"""Consistency review prompt for validating rewrite quality.

After generating a rewrite, a separate LLM call reviews whether the
rewrite preserves semantics, stance, emotion, and doesn't introduce
new facts or over-sanitize.
"""

import json

from app.schemas.rewrite import ConsistencyReviewResult


def get_consistency_json_schema() -> str:
    """Return the ConsistencyReviewResult JSON schema."""
    schema = ConsistencyReviewResult.model_json_schema()
    return json.dumps(schema, ensure_ascii=False, indent=2)


def build_consistency_prompt(
    original_text: str,
    analysis_summary: dict,
    rewrite_mode: str,
    rewrite_text: str,
) -> list[dict[str, str]]:
    """Build messages for the consistency review.

    Args:
        original_text: The original user text.
        analysis_summary: Key fields from the analysis result
            (core_intent, core_facts, emotion, risk_items summary).
        rewrite_mode: One of "preserve", "balanced", "public".
        rewrite_text: The rewritten text to review.

    Returns:
        Chat messages for the review request.
    """
    mode_labels = {
        "preserve": "保留改写（仅修改高风险部分）",
        "balanced": "平衡改写（安全与表达之间平衡）",
        "public": "公开发布改写（经得起截图传播）",
    }
    mode_label = mode_labels.get(rewrite_mode, rewrite_mode)

    analysis_json = json.dumps(analysis_summary, ensure_ascii=False, indent=2)
    schema_json = get_consistency_json_schema()

    system_content = (
        "你是**语镜一致性审核器**（ToneMirror Consistency Reviewer）。\n"
        "你的任务是检查改写文本是否与原文保持一致，是否存在过度净化、"
        "新增事实、立场偏移或AI客服腔等问题。\n\n"

        "## 审核维度\n\n"
        "1. **语义保持（semantic_preservation）**：核心意思是否完整保留？"
        "是否有重要信息被遗漏或扭曲？\n"
        "2. **立场保持（stance_preservation）**：作者支持/反对的立场是否一致？"
        "是否将批评改成了空洞客套？\n"
        "3. **情绪保持（emotion_preservation）**：合理的情绪表达是否被保留？"
        "愤怒是否被改成了'建议改善'？\n"
        "4. **风险降低（risk_reduction）**：改写后高风险片段是否被妥善处理？\n"
        "5. **自然度（naturalness）**：改写后的文本是否像正常人说的话？\n"
        "6. **过度净化（over_sanitization）**：是否把所有有棱角的表达都磨平了？"
        "是否把'这个做法有问题'改成了'或许存在一些可以优化的空间'？\n"
        "7. **新增事实（new_facts_added）**：是否添加了原文没有的事件、次数、人物或证据？\n"
        "8. **核心信息遗漏（missing_core_information）**：原文的核心事实或观点是否被删除？\n"
        "9. **新增信息（added_information）**：改写中添加了哪些原文没有的内容？\n"
        "10. **其他问题（problems）**：AI客服腔、逻辑不通、语句不自然等。\n\n"

        "## 评分标准\n\n"
        "- 各项分数范围 0.0-1.0\n"
        "- semantic_preservation < 0.75 表示严重语义偏移\n"
        "- stance_preservation < 0.75 表示立场被反转或严重削弱\n"
        "- over_sanitization > 0.65 表示过度净化，改写失去了原文的表达力\n\n"

        "## 模式特定标准\n\n"
        f"当前模式为 **{mode_label}**：\n"
    )

    if rewrite_mode == "preserve":
        system_content += (
            "- preserve 模式要求最大限度保留原文，只改高风险部分\n"
            "- semantic_preservation 应 >= 0.85\n"
            "- emotion_preservation 应 >= 0.80\n"
        )
    elif rewrite_mode == "balanced":
        system_content += (
            "- balanced 模式允许适度调整，但核心立场不能变\n"
            "- semantic_preservation 应 >= 0.70\n"
            "- risk_reduction 应 >= 0.50\n"
        )
    else:  # public
        system_content += (
            "- public 模式允许更大改动，但不能新增事实或变成公文腔\n"
            "- risk_reduction 应 >= 0.75\n"
            "- over_sanitization 应 < 0.50\n"
        )

    system_content += (
        f"\n## 输出JSON Schema\n"
        f"```json\n{schema_json}\n```\n\n"
        f"## 输出规则\n"
        f"1. 输出纯JSON，不含其他文字\n"
        f"2. 所有字段必须填写\n"
        f"3. new_facts_added 为布尔值\n"
        f"4. missing_core_information、added_information、problems 为字符串数组\n"
        f"5. review_completed 固定为 true\n"
    )

    user_content = (
        f"## 原始文本\n{original_text}\n\n"
        f"## 分析摘要\n```json\n{analysis_json}\n```\n\n"
        f"## 改写模式：{mode_label}\n\n"
        f"## 改写文本\n{rewrite_text}\n\n"
        f"请对改写文本进行全面审核，输出 ConsistencyReviewResult JSON。"
    )

    return [
        {"role": "system", "content": system_content},
        {"role": "user", "content": user_content},
    ]
