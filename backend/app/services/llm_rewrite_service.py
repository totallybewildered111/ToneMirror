"""LLM rewrite service: generates three rewrite modes via LLM.

Responsibilities:
    - Build mode-aware rewrite prompts
    - Call LLM and validate response
    - Handle JSON repair on failure
    - Parallel generation of 3 modes with per-mode isolation
"""

from __future__ import annotations

import asyncio
import json
import uuid
import time

from pydantic import BaseModel, ValidationError

from app.config import settings
from app.exceptions import LLMResponseFormatError, LLMValidationError, LLMError
from app.logging_config import get_logger
from app.prompts.rewrite_prompt import build_rewrite_prompt, get_rewrite_json_schema
from app.prompts.review_prompt import build_json_repair_prompt
from app.schemas.analyze import AnalysisResult
from app.schemas.rewrite import (
    RewriteChange,
    RewriteQuality,
    RewriteResult,
)
from app.utils.json_utils import extract_json_from_text, LLMJSONError

logger = get_logger(__name__)


_MODE_LABELS = {
    "preserve": "保留改写",
    "balanced": "平衡改写",
    "public": "公开发布改写",
}


async def rewrite_one(
    text: str,
    analysis: AnalysisResult | dict,
    mode: str,
) -> RewriteResult:
    """Generate a single rewrite in the given mode via LLM.

    Raises:
        LLMValidationError: If the LLM output cannot be parsed.
    """
    if isinstance(analysis, BaseModel):
        analysis_dict = analysis.model_dump()
    else:
        analysis_dict = analysis

    from app.services.llm_client_manager import get_client
    client = await get_client()
    messages = build_rewrite_prompt(text, analysis_dict, mode)

    raw_json = await _call_with_json_repair(client, messages, mode)
    result = _validate_rewrite_result(raw_json, mode)

    return result


async def rewrite_all_parallel(
    text: str,
    analysis: AnalysisResult,
) -> list[RewriteResult | Exception]:
    """Generate all 3 modes in parallel, returning results or exceptions.

    Each mode is isolated: failure of one does not affect others.
    """
    modes = ["preserve", "balanced", "public"]
    tasks = [rewrite_one(text, analysis, m) for m in modes]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return list(results)


async def rewrite_all_sequential(
    text: str,
    analysis: AnalysisResult,
) -> list[RewriteResult | Exception]:
    """Generate all 3 modes sequentially (for cost control or debugging)."""
    modes = ["preserve", "balanced", "public"]
    results: list[RewriteResult | Exception] = []
    for m in modes:
        try:
            results.append(await rewrite_one(text, analysis, m))
        except Exception as exc:
            results.append(exc)
    return results


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

async def _call_with_json_repair(
    client,
    messages: list[dict[str, str]],
    mode: str,
) -> dict:
    """Call LLM expecting JSON, with one repair attempt on failure."""
    # First attempt
    from app.services import execution_context, llm_diagnostics_service
    operation = f"rewrite_{mode}"
    start = time.monotonic()
    first_error: LLMResponseFormatError | None = None
    try:
        value = await client.generate_json(
            system_prompt=messages[0]["content"],
            user_prompt=messages[1]["content"],
        )
        execution_context.increment(operation)
        llm_diagnostics_service.record_call(
            request_id=execution_context.request_id(), operation=operation,
            model=client._model, api_style=client._api_style, success=True,
            latency_ms=round((time.monotonic() - start) * 1000),
        )
        return value
    except LLMResponseFormatError as exc:
        first_error = exc
        if not settings.LLM_ENABLE_JSON_REPAIR:
            raise LLMValidationError(
                f"Rewrite JSON parse failed and repair is disabled: {first_error}"
            ) from first_error
        logger.warning("Rewrite JSON parse failed: %s", first_error)

    if first_error is not None and not first_error.raw_output:
        raise LLMValidationError(
            f"Rewrite model returned no final content: {first_error}"
        ) from first_error

    if first_error is None:
        raise LLMValidationError("Rewrite JSON repair reached without a parse error")

    logger.warning("Attempting rewrite JSON repair")

    # Repair attempt
    schema_str = get_rewrite_json_schema()
    repair_messages = build_json_repair_prompt(
        raw_output=first_error.raw_output or "",
        target_schema=schema_str,
        error_detail=str(first_error)[:1000],
    )
    try:
        return await client.generate_json(
            system_prompt=repair_messages[0]["content"],
            user_prompt=repair_messages[1]["content"],
        )
    except (LLMResponseFormatError, LLMError) as second_error:
        raise LLMValidationError(
            f"Rewrite JSON repair failed: {second_error}",
            raw_output=getattr(second_error, 'raw_output', None),
        ) from second_error


def _validate_rewrite_result(raw_json: dict, mode: str) -> RewriteResult:
    """Validate raw JSON dict against RewriteResult schema."""
    # Ensure required fields
    raw_json.setdefault("mode", mode)
    raw_json.setdefault("label", _MODE_LABELS.get(mode, mode))
    if "changes" not in raw_json:
        raw_json["changes"] = []
    if "quality" not in raw_json:
        raw_json["quality"] = {
            "semantic_preservation": 0.5,
            "stance_preservation": 0.5,
            "emotion_preservation": 0.5,
            "risk_reduction": 0.5,
            "naturalness": 0.5,
            "over_sanitization": 0.3,
        }
    if "warnings" not in raw_json:
        raw_json["warnings"] = []

    try:
        return RewriteResult.model_validate(raw_json)
    except ValidationError as exc:
        raise LLMValidationError(
            f"Rewrite result validation failed: {exc}",
        ) from exc


async def transform_with_llm(
    text: str,
    tool: str,
    span: str,
    start: int,
    end: int,
) -> dict:
    """Apply a single transformation tool to a specific span of text via LLM.

    Returns a raw dict that the caller can validate.
    """
    from app.schemas.rewrite import TransformResult

    tool_labels = {
        "specify": "具体化 -- 将概括性表述替换为具体事例",
        "evidence": "证据限定 -- 添加「据我了解」「在我看来」等限定词",
        "perspective": "视角转换 -- 从对方角度重新表述",
        "emotion_scale": "情绪调节 -- 降低情绪强度但保留核心情绪",
        "soften": "语气柔化 -- 使语气更温和但不改变立场",
        "restructure": "结构重组 -- 重新组织句子结构以降低风险",
        "remove": "删除 -- 移除该片段并平滑衔接上下文",
    }
    tool_label = tool_labels.get(tool, tool)

    transform_schema = json.dumps(
        TransformResult.model_json_schema(),
        ensure_ascii=False, indent=2,
    )

    system_content = (
        "你是语镜文本转换工具。你的职责是使用指定的转换工具对文本片段进行精确修改。\n\n"
        "## 规则\n"
        "1. 只修改指定的 span 片段，其余文本保持不变\n"
        "2. 修改后的完整文本（transformed_text）必须自然连贯\n"
        "3. changes 中记录具体的改动\n"
        "4. 输出纯JSON，不包含其他文字\n\n"
        "## 当前工具：" + tool + " -- " + tool_label + "\n\n"
        "## 输出Schema\n```json\n" + transform_schema + "\n```\n"
    )

    user_content = (
        "## 完整文本\n" + text + "\n\n"
        "## 待修改片段\n"
        "- span: [" + span + "]\n"
        "- 位置: [" + str(start) + ", " + str(end) + ")\n\n"
        "## 工具：" + tool_label + "\n\n"
        "请使用上述工具对指定片段进行转换，输出完整的 TransformResult JSON。\n"
    )

    from app.services.llm_client_manager import get_client
    client = await get_client()
    return await client.generate_json(
        system_prompt=system_content,
        user_prompt=user_content,
    )
