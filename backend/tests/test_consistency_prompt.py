from app.prompts.consistency_prompt import build_consistency_prompt


def test_consistency_prompt_uses_original_and_rewrite_text():
    messages = build_consistency_prompt(
        original_text="原始内容",
        analysis_summary={"core_intent": "表达意见"},
        rewrite_mode="balanced",
        rewrite_text="改写内容",
    )

    user_prompt = messages[1]["content"]
    assert "## 原始文本\n原始内容" in user_prompt
    assert "## 改写文本\n改写内容" in user_prompt
