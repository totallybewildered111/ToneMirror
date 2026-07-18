"""Real business-pipeline capability test; connection alone is insufficient."""

from __future__ import annotations

from app.services.effective_config_service import effective_config_provider


async def test_pipeline() -> dict:
    effective = await effective_config_provider.get()
    checks: list[dict] = []
    if not effective.business_pipeline_ready or effective.configured_mode == "mock":
        return {"success": False, "checks": [{"name": "configuration", "success": False,
                "message": effective.unavailable_reason or "未配置真实模型"}]}
    try:
        from app.services.llm_client_manager import get_client
        client = await get_client()
        raw = await client.generate_json(
            system_prompt="只输出 JSON 对象。",
            user_prompt='输出 {"ok": true, "span": "测试"}',
        )
        checks.append({"name": "connection", "success": True})
        checks.append({"name": "structured_json", "success": raw.get("ok") is True})
    except Exception as exc:
        return {"success": False, "checks": [{"name": "connection", "success": False,
                "message": type(exc).__name__}]}
    try:
        from app.services.llm_analysis_service import analyze_with_llm
        result = await analyze_with_llm("他肯定故意不回我。", "general", "unknown", "unknown")
        span_ok = all(result_text.span == "他肯定故意不回我。"[result_text.start:result_text.end]
                      for result_text in result.risk_items)
        checks.extend([
            {"name": "analysis_schema", "success": True},
            {"name": "span_validation", "success": span_ok},
        ])
    except Exception as exc:
        checks.append({"name": "analysis_schema", "success": False,
                       "message": type(exc).__name__})
    try:
        from app.services.llm_rewrite_service import rewrite_one
        if 'result' not in locals():
            raise RuntimeError("analysis_schema_failed")
        rewrite = await rewrite_one("他肯定故意不回我。", result, "balanced")
        checks.append({"name": "rewrite", "success": bool(rewrite.text)})
    except Exception as exc:
        checks.append({"name": "rewrite", "success": False, "message": type(exc).__name__})
    return {"success": all(c["success"] for c in checks), "checks": checks}
