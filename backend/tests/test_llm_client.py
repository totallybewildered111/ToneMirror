"""Tests for the LLM client using mock HTTP transport.

These tests verify the client's behavior WITHOUT calling any real API:
- Normal JSON response
- Timeout handling
- HTTP error codes (401, 429, 500)
- Non-JSON response
- Code-fence-wrapped JSON
- Retry success/failure
"""

import json

import httpx
import pytest

from app.exceptions import (
    LLMConfigurationError,
    LLMRequestError,
    LLMResponseFormatError,
    LLMTimeoutError,
)
from app.services.llm_client import LLMClient


def _make_client(handler) -> LLMClient:
    """Create an LLMClient with a mock httpx transport."""
    client = LLMClient(
        base_url="https://mock.api/v1",
        api_key="sk-test-key",
        model="test-model",
        timeout=5,
        max_retries=1,
    )
    # Replace the http client with one using the mock transport
    client._http = httpx.AsyncClient(
        transport=httpx.MockTransport(handler),
        base_url="https://mock.api/v1",
    )
    return client


def _json_response(data: dict, status: int = 200) -> httpx.Response:
    """Build a mock httpx.Response with JSON content."""
    return httpx.Response(
        status_code=status,
        json=data,
        headers={"content-type": "application/json"},
    )


# ── Normal JSON response ────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_generate_json_success():
    """Client should parse a valid JSON response correctly."""
    result_data = {"risk_level": "low", "score": 10}

    def handler(request: httpx.Request) -> httpx.Response:
        return _json_response({
            "choices": [{"message": {"content": json.dumps(result_data)}}]
        })

    client = _make_client(handler)
    result = await client.generate_json("sys", "user")
    assert result == result_data
    await client.close()


# ── Timeout ─────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_generate_json_timeout():
    """Client should raise LLMTimeoutError on timeout."""

    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("timeout")

    client = _make_client(handler)
    with pytest.raises(LLMTimeoutError):
        await client.generate_json("sys", "user")
    await client.close()


# ── HTTP 401 ────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_generate_json_401():
    """Client should raise LLMRequestError with status_code=401."""

    def handler(request: httpx.Request) -> httpx.Response:
        return _json_response({"error": "unauthorized"}, status=401)

    client = _make_client(handler)
    with pytest.raises(LLMRequestError) as exc_info:
        await client.generate_json("sys", "user")
    assert exc_info.value.status_code == 401
    await client.close()


# ── HTTP 429 with retry ─────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_generate_json_429_retry_then_success():
    """Client should retry on 429 and succeed."""
    call_count = 0
    result_data = {"status": "ok"}

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return _json_response({"error": "rate limited"}, status=429)
        return _json_response({
            "choices": [{"message": {"content": json.dumps(result_data)}}]
        })

    client = _make_client(handler)
    result = await client.generate_json("sys", "user")
    assert result == result_data
    assert call_count == 2
    await client.close()


# ── HTTP 500 ────────────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_generate_json_500_retry_exhausted():
    """Client should retry on 500, then raise after all retries fail."""
    call_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        return _json_response({"error": "server error"}, status=500)

    client = _make_client(handler)
    with pytest.raises(LLMRequestError) as exc_info:
        await client.generate_json("sys", "user")
    assert exc_info.value.status_code == 500
    assert call_count == 2  # initial + 1 retry
    await client.close()


# ── Non-JSON response ───────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_generate_json_non_json_content():
    """Client should raise LLMResponseFormatError on non-JSON content."""

    def handler(request: httpx.Request) -> httpx.Response:
        return _json_response({
            "choices": [{"message": {"content": "This is not JSON at all"}}]
        })

    client = _make_client(handler)
    with pytest.raises(LLMResponseFormatError):
        await client.generate_json("sys", "user")
    await client.close()


# ── Code-fence-wrapped JSON ─────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_generate_json_code_fences():
    """Client should extract JSON from code fences."""
    result_data = {"analysis_id": "ana_test123"}
    wrapped = f"```json\n{json.dumps(result_data)}\n```"

    def handler(request: httpx.Request) -> httpx.Response:
        return _json_response({
            "choices": [{"message": {"content": wrapped}}]
        })

    client = _make_client(handler)
    result = await client.generate_json("sys", "user")
    assert result == result_data
    await client.close()


# ── Response shape missing fields ───────────────────────────────────────────

@pytest.mark.asyncio
async def test_generate_json_missing_choices():
    """Client should raise LLMResponseFormatError when response shape is wrong."""

    def handler(request: httpx.Request) -> httpx.Response:
        return _json_response({"data": "unexpected format"})

    client = _make_client(handler)
    with pytest.raises(LLMResponseFormatError):
        await client.generate_json("sys", "user")
    await client.close()


@pytest.mark.asyncio
async def test_deepseek_business_request_disables_thinking_mode():
    """DeepSeek V4 must reserve the output budget for the final JSON."""
    captured: dict = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured.update(json.loads(request.content))
        return _json_response({
            "choices": [{"message": {"content": '{"ok": true}'}}]
        })

    client = LLMClient(
        base_url="https://api.deepseek.com",
        api_key="sk-test-key",
        model="deepseek-v4-pro",
        max_retries=0,
    )
    client._http = httpx.AsyncClient(
        transport=httpx.MockTransport(handler),
        base_url="https://api.deepseek.com",
    )

    assert await client.generate_json("output json", "test") == {"ok": True}
    assert captured["thinking"] == {"type": "disabled"}
    await client.close()


@pytest.mark.asyncio
async def test_empty_final_content_is_an_explicit_format_error():
    """Reasoning without a final answer must never become a successful result."""

    def handler(request: httpx.Request) -> httpx.Response:
        return _json_response({
            "choices": [{
                "finish_reason": "length",
                "message": {"content": "", "reasoning_content": "思考" * 20},
            }]
        })

    client = _make_client(handler)
    with pytest.raises(LLMResponseFormatError, match="empty final content"):
        await client.generate_json("sys", "user")
    await client.close()


# ── generate_text ───────────────────────────────────────────────────────────

@pytest.mark.asyncio
async def test_generate_text_success():
    """Client should return raw text for generate_text."""

    def handler(request: httpx.Request) -> httpx.Response:
        return _json_response({
            "choices": [{"message": {"content": "Hello, world!"}}]
        })

    client = _make_client(handler)
    text = await client.generate_text("sys", "user")
    assert text == "Hello, world!"
    await client.close()
