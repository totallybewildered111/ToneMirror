"""JSON repair prompt for fixing invalid LLM JSON output.

Two-level repair strategy:
1. Local fix: strip fences, fix trailing commas, fix control chars
   (handled by json_utils.extract_json_from_text)
2. LLM repair: when local fix fails, send this prompt to repair the format.
   The repair prompt ONLY fixes format; it never changes business content.
"""

import json


def build_json_repair_prompt(
    raw_output: str,
    target_schema: dict | str,
    error_detail: str | None = None,
) -> list[dict[str, str]]:
    """Build messages to ask the LLM to fix its own invalid JSON output.

    This returns a NEW conversation (system + user) rather than messages
    to append, because the repair context is self-contained.

    Args:
        raw_output: The raw (invalid) text the LLM previously produced.
        target_schema: JSON schema (dict or string) describing the expected format.
        error_detail: Optional description of what specifically went wrong.

    Returns:
        A list of chat messages for the repair request.
    """
    truncated_raw = raw_output[:3000] if raw_output else "(empty output)"

    if isinstance(target_schema, dict):
        schema_str = json.dumps(target_schema, ensure_ascii=False, indent=2)
    else:
        schema_str = target_schema

    error_section = ""
    if error_detail:
        error_section = f"\n\n## 具体错误信息\n```\n{error_detail[:1000]}\n```"

    system_content = (
        "你是一个JSON修复专家。你的唯一任务是修正无效的JSON输出，使其完全符合目标Schema。\n\n"
        "## 严格规则\n"
        "1. **只修复格式，不改内容**：如果原始输出中有正确的业务数据，必须保留。\n"
        "2. 输出必须是合法的JSON，不能包含任何其他文字、解释或markdown标记。\n"
        "3. 所有必填字段必须存在，类型必须正确。\n"
        "4. 数值字段必须在约束范围内（如 ge/le 限制）：\n"
        "   - severity: 1-5\n"
        "   - confidence: 0.0-1.0\n"
        "   - risk_score: 0-100\n"
        "   - intensity: 1-5\n"
        "   - 各倾向维度: 0-100\n"
        "5. 数组字段必须是数组类型，不能是字符串。\n"
        "6. 如果某些字段完全缺失且无法推断，使用合理的默认值：\n"
        "   - 字符串: \"\"\n"
        "   - 数组: []\n"
        "   - 数值: 约束范围的中值\n"
        "   - 布尔: false\n"
        "7. 不要输出```json或```标记，直接输出纯JSON。\n"
        "8. 不要添加原文中不存在的风险项或事实。\n"
    )

    user_content = (
        f"## 上次的输出（格式有误）\n"
        f"```\n{truncated_raw}\n```\n"
        f"{error_section}\n\n"
        f"## 目标JSON Schema\n"
        f"```json\n{schema_str}\n```\n\n"
        f"## 要求\n"
        f"请修正上述输出，生成完全符合目标Schema的合法JSON。\n"
        f"直接输出JSON，不要包含任何说明文字、代码块标记或其他非JSON内容。"
    )

    return [
        {"role": "system", "content": system_content},
        {"role": "user", "content": user_content},
    ]


# Keep backward compatibility with the old name
build_review_prompt = build_json_repair_prompt
