"""Unified async LLM client for OpenAI-compatible APIs.

This module is a **pure transport layer**.  It knows nothing about
business prompts, Pydantic schemas, or risk-analysis terminology.

Responsibilities:
    - Build HTTP requests (chat_completions or responses API style)
    - Send requests with timeout / retry / exponential back-off
    - Extract assistant text from the response
    - Return raw text or parsed JSON dict

Security:
    - Never logs API keys, full prompts, or full user text.
    - Logs only request metadata (text_length, model, status, duration).
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import time
from typing import Any
from urllib.parse import urlparse

import httpx

from app.config import settings
from app.exceptions import (
    LLMConfigurationError,
    LLMRequestError,
    LLMResponseFormatError,
    LLMTimeoutError,
    LLMError,
)
from app.logging_config import get_logger

logger = get_logger(__name__)


def _text_hash_prefix(text: str, length: int = 8) -> str:
    """Return a short hash prefix for logging (never the full text)."""
    return hashlib.sha256(text.encode()).hexdigest()[:length]


# ---------------------------------------------------------------------------
# Client
# ---------------------------------------------------------------------------

class LLMClient:
    """Async HTTP client for OpenAI-compatible LLM APIs.

    Supports two API styles controlled by ``api_style``:
    - ``chat_completions``: POST /chat/completions  (most providers)
    - ``responses``:        POST /responses          (newer OpenAI endpoint)
    """

    def __init__(
        self,
        base_url: str,
        api_key: str,
        model: str,
        *,
        api_style: str = "chat_completions",
        timeout: int = 60,
        max_retries: int = 2,
        max_output_tokens: int = 4000,
        disable_thinking: bool | None = None,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._api_key = api_key
        self._model = model
        self._api_style = api_style
        self._timeout = timeout
        self._max_retries = max_retries
        self._max_output_tokens = max_output_tokens
        host = (urlparse(self._base_url).hostname or "").lower()
        self._disable_thinking = (
            disable_thinking
            if disable_thinking is not None
            else host == "api.deepseek.com"
        )
        self._http = httpx.AsyncClient(
            base_url=self._base_url,
            timeout=httpx.Timeout(timeout, connect=10.0),
            limits=httpx.Limits(max_connections=10, max_keepalive_connections=5),
        )

    async def _rebuild_http_client(self) -> None:
        """Replace a possibly poisoned keep-alive pool after transport failure."""
        try:
            await self._http.aclose()
        except Exception:
            pass
        self._http = httpx.AsyncClient(
            base_url=self._base_url,
            timeout=httpx.Timeout(self._timeout, connect=10.0),
            limits=httpx.Limits(max_connections=10, max_keepalive_connections=5),
        )

    # ── Low-level: generate text ───────────────────────────────────────────

    async def generate_text(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        temperature: float | None = None,
    ) -> str:
        """Send a chat request and return the assistant's raw text reply.

        No JSON parsing or schema validation is performed here.
        """
        temp = temperature if temperature is not None else settings.LLM_TEMPERATURE
        request_id = _text_hash_prefix(f"{system_prompt}{user_prompt}", 12)
        start = time.monotonic()

        text = await self._request_with_retry(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temp,
            use_json_format=False,
        )

        duration_ms = round((time.monotonic() - start) * 1000, 1)
        logger.info(
            "LLM generate_text completed",
            extra={
                "request_id": request_id,
                "text_length": len(user_prompt),
                "model": self._model,
                "duration_ms": duration_ms,
                "response_length": len(text),
            },
        )
        return text

    # ── Low-level: generate JSON ───────────────────────────────────────────

    async def generate_json(
        self,
        system_prompt: str,
        user_prompt: str,
        *,
        response_schema: dict | None = None,
        temperature: float | None = None,
    ) -> dict:
        """Send a chat request expecting a JSON response.

        Steps:
        1. Send request with ``response_format={"type": "json_object"}``.
        2. Parse the response text as JSON.
        3. On parse failure raise ``LLMResponseFormatError``.

        This method does NOT perform Pydantic validation or business repair.
        That is the caller's responsibility.
        """
        temp = temperature if temperature is not None else settings.LLM_TEMPERATURE
        request_id = _text_hash_prefix(f"{system_prompt}{user_prompt}", 12)
        start = time.monotonic()

        raw_text = await self._request_with_retry(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temp,
            use_json_format=True,
        )

        duration_ms = round((time.monotonic() - start) * 1000, 1)
        logger.info(
            "LLM generate_json completed",
            extra={
                "request_id": request_id,
                "text_length": len(user_prompt),
                "model": self._model,
                "duration_ms": duration_ms,
                "response_length": len(raw_text),
            },
        )

        # Parse JSON
        try:
            result = json.loads(raw_text)
        except json.JSONDecodeError:
            # Try to extract JSON from code fences or surrounding text
            from app.utils.json_utils import extract_json_from_text, LLMJSONError

            try:
                result = extract_json_from_text(raw_text)
            except LLMJSONError as exc:
                raise LLMResponseFormatError(
                    f"LLM response is not valid JSON: {exc}",
                    raw_output=raw_text[:500],
                ) from exc

        if not isinstance(result, dict):
            raise LLMResponseFormatError(
                "LLM response JSON is not an object",
                raw_output=raw_text[:500],
            )
        return result

    # ── Internal: request with retry ───────────────────────────────────────

    async def _request_with_retry(
        self,
        messages: list[dict[str, str]],
        temperature: float,
        use_json_format: bool,
    ) -> str:
        """Send a request, retrying on transient failures with exponential back-off.

        Returns the raw assistant text content.

        Raises:
            LLMTimeoutError: After all retries on timeout.
            LLMRequestError: After all retries on non-transient HTTP errors.
        """
        last_error: Exception | None = None

        for attempt in range(self._max_retries + 1):
            try:
                return await self._send_request(messages, temperature, use_json_format)
            except LLMTimeoutError as exc:
                last_error = exc
                if attempt < self._max_retries:
                    wait = 2 ** attempt  # 1s, 2s, 4s...
                    logger.warning(
                        "LLM timeout (attempt %d/%d), retrying in %ds",
                        attempt + 1,
                        self._max_retries + 1,
                        wait,
                    )
                    await asyncio.sleep(wait)
                else:
                    logger.error("LLM timeout after %d attempts", self._max_retries + 1)
            except LLMRequestError as exc:
                last_error = exc
                # Transport errors have no HTTP status.  They are transient and
                # may leave a stale keep-alive pool, so rebuild before retrying.
                transient_transport = exc.status_code is None
                transient_http = bool(
                    exc.status_code and (exc.status_code == 429 or exc.status_code >= 500)
                )
                if transient_transport or transient_http:
                    if attempt < self._max_retries:
                        wait = 2 ** attempt
                        if transient_transport:
                            await self._rebuild_http_client()
                        logger.warning(
                            "LLM transient failure %s (attempt %d/%d), retrying in %ds",
                            exc.status_code or "transport",
                            attempt + 1,
                            self._max_retries + 1,
                            wait,
                        )
                        await asyncio.sleep(wait)
                        continue
                # Non-retryable error (401, 403, 404, etc.) or exhausted retries.
                logger.error("LLM request failed (non-retryable HTTP %s)", exc.status_code)
                raise

        # All retries exhausted
        if isinstance(last_error, LLMTimeoutError):
            raise LLMTimeoutError(
                f"LLM timed out after {self._max_retries + 1} attempts"
            ) from last_error
        raise last_error or LLMError("LLM request failed after retries")

    async def _send_request(
        self,
        messages: list[dict[str, str]],
        temperature: float,
        use_json_format: bool,
    ) -> str:
        """Send a single request and extract the assistant text.

        Raises:
            LLMTimeoutError: On httpx.TimeoutException.
            LLMRequestError: On HTTP errors or transport failures.
            LLMResponseFormatError: On unexpected response shape.
        """
        if self._api_style == "responses":
            return await self._send_responses_api(messages, temperature, use_json_format)
        return await self._send_chat_completions(messages, temperature, use_json_format)

    async def _send_chat_completions(
        self,
        messages: list[dict[str, str]],
        temperature: float,
        use_json_format: bool,
    ) -> str:
        """Standard POST /chat/completions request."""
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": self._max_output_tokens,
        }
        if use_json_format:
            payload["response_format"] = {"type": "json_object"}
        # DeepSeek V4 defaults to thinking mode.  Its max_tokens budget includes
        # hidden reasoning tokens, so structured business requests can exhaust
        # the budget and return an empty final content.  Analysis/rewrite need a
        # bounded JSON answer, not chain-of-thought.
        if self._disable_thinking:
            payload["thinking"] = {"type": "disabled"}

        try:
            resp = await self._http.post(
                "/chat/completions",
                json=payload,
                headers=headers,
            )
        except httpx.TimeoutException as exc:
            raise LLMTimeoutError(f"LLM request timed out after {self._timeout}s") from exc
        except httpx.RequestError as exc:
            raise LLMRequestError(f"LLM transport error: {exc}") from exc

        if resp.status_code != 200:
            raise LLMRequestError(
                f"LLM API returned HTTP {resp.status_code}: {resp.text[:200]}",
                status_code=resp.status_code,
            )

        try:
            data = resp.json()
            choice = data["choices"][0]
            message = choice["message"]
            content = message.get("content") or ""
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMResponseFormatError(
                "LLM API returned unexpected response shape",
                raw_output=resp.text[:500],
            ) from exc

        if not isinstance(content, str) or not content.strip():
            reasoning = message.get("reasoning_content") or ""
            finish_reason = choice.get("finish_reason") or "unknown"
            raise LLMResponseFormatError(
                "LLM returned empty final content "
                f"(finish_reason={finish_reason}, reasoning_length={len(reasoning)})",
                raw_output="",
            )

        return content

    async def _send_responses_api(
        self,
        messages: list[dict[str, str]],
        temperature: float,
        use_json_format: bool,
    ) -> str:
        """Newer POST /responses API style (OpenAI Responses endpoint).

        Converts chat messages to the responses API input format.
        """
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self._api_key}",
        }
        # Convert messages to the "input" format
        input_items = []
        for msg in messages:
            input_items.append({
                "role": msg["role"],
                "content": msg["content"],
            })

        payload: dict[str, Any] = {
            "model": self._model,
            "input": input_items,
            "temperature": temperature,
            "max_output_tokens": self._max_output_tokens,
        }
        if use_json_format:
            payload["response_format"] = {"type": "json_object"}

        try:
            resp = await self._http.post(
                "/responses",
                json=payload,
                headers=headers,
            )
        except httpx.TimeoutException as exc:
            raise LLMTimeoutError(f"LLM request timed out after {self._timeout}s") from exc
        except httpx.RequestError as exc:
            raise LLMRequestError(f"LLM transport error: {exc}") from exc

        if resp.status_code != 200:
            raise LLMRequestError(
                f"LLM API returned HTTP {resp.status_code}: {resp.text[:200]}",
                status_code=resp.status_code,
            )

        try:
            data = resp.json()
            # Responses API returns output items; extract text
            output = data.get("output", data.get("output_text", ""))
            if isinstance(output, list) and output:
                # First output item's content
                first_item = output[0]
                if isinstance(first_item, dict):
                    content = first_item.get("content", first_item.get("text", ""))
                    if isinstance(content, list) and content:
                        return content[0].get("text", str(content[0]))
                    return str(content)
                return str(first_item)
            return str(output)
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMResponseFormatError(
                "LLM Responses API returned unexpected shape",
                raw_output=resp.text[:500],
            ) from exc

    # ── Lifecycle ──────────────────────────────────────────────────────────

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._http.aclose()


# ---------------------------------------------------------------------------
# Singleton management
# ---------------------------------------------------------------------------

_llm_client: LLMClient | None = None


def get_llm_client() -> LLMClient:
    """Return the active LLMClient.

    First tries the client manager (Phase 3), falls back to singleton.
    """
    global _llm_client

    # Try the new client manager first (sync wrapper)
    try:
        from app.services.llm_client_manager import _current_client
        if _current_client is not None:
            return _current_client
    except ImportError:
        pass

    if _llm_client is not None:
        return _llm_client

    if not settings.llm_configured:
        raise LLMConfigurationError(
            "LLM not configured: LLM_BASE_URL, LLM_API_KEY, and LLM_MODEL "
            "must all be set. Use APP_MODE=mock for demo mode."
        )

    _llm_client = LLMClient(
        base_url=settings.LLM_BASE_URL,  # type: ignore[arg-type]
        api_key=settings.LLM_API_KEY,  # type: ignore[arg-type]
        model=settings.LLM_MODEL,  # type: ignore[arg-type]
        api_style=settings.LLM_API_STYLE,
        timeout=settings.LLM_TIMEOUT_SECONDS,
        max_retries=settings.LLM_MAX_RETRIES,
        max_output_tokens=settings.LLM_MAX_OUTPUT_TOKENS,
    )
    logger.info(
        "LLMClient initialised (model=%s, api_style=%s)",
        settings.LLM_MODEL,
        settings.LLM_API_STYLE,
    )
    return _llm_client


def reset_llm_client() -> None:
    """Reset the singleton (useful for testing)."""
    global _llm_client
    _llm_client = None
