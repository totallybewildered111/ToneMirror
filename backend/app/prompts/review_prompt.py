"""Review/repair prompt for fixing invalid LLM JSON output."""


def build_review_prompt(raw_output: str) -> list[dict[str, str]]:
    """Build messages to ask the LLM to fix its own invalid JSON output.

    Returns a list of additional messages to append to the conversation.
    """
    return [
        {
            "role": "user",
            "content": (
                "你上次的输出不是合法的JSON格式，或者不符合要求的Schema。"
                "请修正并重新输出严格的JSON。"
                f"\n\n上次输出内容（可能不完整或格式错误）：\n{raw_output[:2000]}\n\n"
                "请直接输出修正后的JSON，不要包含任何其他说明文字。"
            ),
        }
    ]
