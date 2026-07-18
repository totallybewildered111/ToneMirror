"""LLM service: OpenAI-compatible chat completions client with JSON repair.

Provides:
- LLMClient: async HTTP client with connection reuse
- call(): raw text completion
- call_json(): JSON completion with schema validation and automatic repair
- analyze_with_llm / rewrite_with_llm / transform_with_llm: high-level helpers

Security: never logs API keys or full user text (only text length).
"""

from __future__ import annotations

import json
from typing import TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.config import settings
from app.logging_config import get_logger
from app.prompts.analysis_prompt import build_analysis_prompt, get_analysis_json_schema
from app.prompts.rewrite_prompt import build_rewrite_prompt, get_rewrite_json_schema
from app.prompts.review_prompt import build_review_prompt
from app.schemas.analyze import AnalysisResult
from app.schemas.rewrite import RewriteResult, TransformResult
from app.utils.json_utils import LLMJSONError, extract_json_from_text

logger = get_logger(__name__)

T = TypeVar("T", bound=BaseModel)


# ---------------------------------------------------------------------------
# Exception
# ---------------------------------------------------------------------------

class LLMValidationError(Exception):
    """Raised when LLM output cannot be parsed or validated after repair."""

    def __init__(self, message: str, raw_output: str | None = None) -> None:
        super().__init__(message)
        self.raw_output = raw_output


# ---------------------------------------------------------------------------
# LLM Client
# ---------------------------------------------------------------------------

class LLMClient:
    """Async HTTP client for OpenAI-compatible chat completions API.

    Creates a single ``httpx.AsyncClient`` for connection reuse across
    multiple requests. Must be closed when no longer needed.
    """

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        timeout: int = 60,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._timeout = timeout
        self._http = httpx.AsyncClient(timeout=timeout)

    # ---- low-level --------------------------------------------------------

    async def call(
        self,
        messages: list[dict[str, str]],
        temperature: float = 0.3,
    ) -> str:
        """Send a chat completion request and return the assistant's raw text.

        Args:
            messages: OpenAI-format message list.
            temperature: Sampling temperature (0.0 - 2.0).

        Returns:
            The assistant's reply as a plain string.

        Raises:
            LLMValidationError: On HTTP or transport errors.
        """
        url = f"{self._base_url}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        payload: dict = {
            "model": self._model,
            "messages": messages,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
        }

        try:
            resp = await self._http.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()
            content: str = data["choices"][0]["message"]["content"]
            return content
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            logger.error(
                "LLM API HTTP %d (model=%s)",
                status,
                self._model,
            )
            raise LLMValidationError(
                f"LLM API returned HTTP {status}"
            ) from exc
        except httpx.RequestError as exc:
            logger.error("LLM API transport error: %s", exc)
            raise LLMValidationError(
                f"LLM API request failed: {exc}"
            ) from exc
        except (KeyError, IndexError) as exc:
            logger.error("LLM API returned unexpected response shape")
            raise LLMValidationError(
                "LLM API returned unexpected response shape"
            ) from exc

    # ---- JSON-aware -------------------------------------------------------

    async def call_json(
        self,
        messages: list[dict[str, str]],
        schema_class: type[T],
        temperature: float = 0.3,
    ) -> T:
        """Call the LLM and validate the response against a Pydantic schema.

        Flow:
        1. Call LLM for raw text
        2. Extract JSON from the text
        3. Validate against ``schema_class``
        4. On failure: send a repair prompt with the schema, retry once
        5. On second failure: raise ``LLMValidationError``

        Args:
            messages: Chat messages.
            schema_class: Pydantic model to validate against.
            temperature: Sampling temperature.

        Returns:
            Validated Pydantic model instance.

        Raises:
            LLMValidationError: If validation fails after repair attempt.
        """
        schema_name = schema_class.__name__
        logger.debug("call_json: expecting %s", schema_name)

        # --- first attempt ---
        raw_text = await self.call(messages, temperature=temperature)

        try:
            parsed = extract_json_from_text(raw_text)
            return schema_class.model_validate(parsed)
        except (LLMJSONError, ValidationError) as first_error:
            logger.warning(
                "%s validation failed (attempt 1), attempting repair: %s",
                schema_name,
                first_error,
            )

        # --- repair attempt ---
        # Determine which schema string to embed in the repair prompt
        if schema_class is AnalysisResult:
            schema_str = get_analysis_json_schema()
        elif schema_class is RewriteResult:
            schema_str = get_rewrite_json_schema()
        else:
            schema_str = json.dumps(
                schema_class.model_json_schema(),
                ensure_ascii=False,
                indent=2,
            )

        repair_messages = build_review_prompt(
            raw_output=raw_text,
            target_schema=schema_str,
            error_detail=str(first_error)[:1000],
        )

        raw_text2 = await self.call(repair_messages, temperature=0.1)

        try:
            parsed2 = extract_json_from_text(raw_text2)
            return schema_class.model_validate(parsed2)
        except (LLMJSONError, ValidationError) as second_error:
            logger.error(
                "%s validation failed after repair: %s",
                schema_name,
                second_error,
            )
            raise LLMValidationError(
                f"LLM output failed {schema_name} validation after repair: {second_error}",
                raw_output=raw_text2[:500],
            ) from second_error

    # ---- lifecycle --------------------------------------------------------

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._http.aclose()


# ---------------------------------------------------------------------------
# Singleton management
# ---------------------------------------------------------------------------

_llm_client: LLMClient | None = None


def get_llm_client() -> LLMClient:
    """Return a lazily-initialized singleton ``LLMClient``.

    Reads configuration from ``app.config.settings``.

    Raises:
        LLMValidationError: If LLM configuration is incomplete.
    """
    global _llm_client

    if _llm_client is not None:
        return _llm_client

    base_url = settings.LLM_BASE_URL
    api_key = settings.LLM_API_KEY
    model = settings.LLM_MODEL

    if not base_url or not api_key or not model:
        raise LLMValidationError(
            "LLM configuration incomplete: LLM_BASE_URL, LLM_API_KEY, and "
            "LLM_MODEL must all be set in the environment or .env file."
        )

    _llm_client = LLMClient(
        base_url=base_url,
        api_key=api_key,
        model=model,
        timeout=settings.LLM_TIMEOUT,
    )
    logger.info(
        "LLMClient initialised (model=%s, base_url=%s)",
        model,
        base_url,
    )
    return _llm_client


# ---------------------------------------------------------------------------
# High-level helpers
# ---------------------------------------------------------------------------

async def analyze_with_llm(
    text: str,
    scene: str,
    audience: str,
    relationship: str,
) -> AnalysisResult:
    """Run pragmatic-risk analysis on *text* using the LLM.

    Args:
        text: Text to analyse (max 3000 chars, enforced at API layer).
        scene: Scene enum value string.
        audience: Audience enum value string.
        relationship: Relationship enum value string.

    Returns:
        Validated ``AnalysisResult``.
    """
    logger.info(
        "analyze_with_llm: text_length=%d, scene=%s",
        len(text),
        scene,
    )
    client = get_llm_client()
    messages = build_analysis_prompt(text, scene, audience, relationship)
    return await client.call_json(messages, AnalysisResult)


async def rewrite_with_llm(
    text: str,
    analysis: AnalysisResult | dict,
    mode: str = "balanced",
) -> RewriteResult:
    """Rewrite *text* based on a previous analysis result.

    Args:
        text: Original text.
        analysis: Full analysis result -- either an ``AnalysisResult`` model
            instance or its dict representation.
        mode: Rewrite mode -- "preserve", "balanced", or "public".

    Returns:
        Validated ``RewriteResult``.
    """
    logger.info(
        "rewrite_with_llm: text_length=%d, mode=%s",
        len(text),
        mode,
    )

    # Normalise to dict for the prompt builder
    if isinstance(analysis, BaseModel):
        analysis_dict: dict = analysis.model_dump()
    else:
        analysis_dict = analysis

    client = get_llm_client()
    messages = build_rewrite_prompt(text, analysis_dict, mode)
    return await client.call_json(messages, RewriteResult)


async def transform_with_llm(
    text: str,
    tool: str,
    span: str,
    start: int,
    end: int,
) -> TransformResult:
    """Apply a single transformation tool to a specific span of text.

    Args:
        text: Full original text.
        tool: Tool name (e.g. "specify", "evidence", "soften").
        span: The text fragment to transform (must equal text[start:end]).
        start: Start character index.
        end: End character index.

    Returns:
        Validated ``TransformResult``.
    """
    logger.info(
        "transform_with_llm: tool=%s, span_length=%d, text_length=%d",
        tool,
        len(span),
        len(text),
    )

    tool_labels = {
        "specify": (
            "具体化 -- 将概括性表述替换为具体事例"
        ),
        "evidence": (
            "证据限定 -- 添加「据我了解」「在我看来」等限定词"
        ),
        "perspective": (
            "视角转换 -- 从对方角度重新表述"
        ),
        "emotion_scale": (
            "情绪调节 -- 降低情绪强度但保留核心情绪"
        ),
        "soften": (
            "语气柔化 -- 使语气更温和但不改变立场"
        ),
        "restructure": (
            "结构重组 -- 重新组织句子结构以降低风险"
        ),
        "remove": (
            "删除 -- 移除该片段并平滑衔接上下文"
        ),
    }
    tool_label = tool_labels.get(tool, tool)

    transform_schema = json.dumps(
        TransformResult.model_json_schema(),
        ensure_ascii=False,
        indent=2,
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

    messages = [
        {"role": "system", "content": system_content},
        {"role": "user", "content": user_content},
    ]

    client = get_llm_client()
    return await client.call_json(messages, TransformResult)
