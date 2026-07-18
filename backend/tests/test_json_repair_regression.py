"""Regression tests for empty/malformed LLM responses entering JSON repair."""

import pytest

from app.exceptions import LLMResponseFormatError


class EmptyThenValidClient:
    _model = "test-model"
    _api_style = "chat_completions"

    def __init__(self, result):
        self.result = result
        self.calls = 0

    async def generate_json(self, **_kwargs):
        self.calls += 1
        if self.calls == 1:
            raise LLMResponseFormatError("empty response", raw_output="")
        return self.result


@pytest.mark.asyncio
async def test_analysis_empty_response_is_never_repaired_into_false_success():
    from app.services.llm_analysis_service import _call_with_json_repair
    from app.exceptions import LLMValidationError
    client = EmptyThenValidClient({"ok": True})
    with pytest.raises(LLMValidationError, match="no final content"):
        await _call_with_json_repair(client, [
            {"content": "system"}, {"content": "user"},
        ])
    assert client.calls == 1


@pytest.mark.asyncio
async def test_rewrite_empty_response_retries_without_unbound_local():
    from app.services.llm_rewrite_service import _call_with_json_repair
    from app.exceptions import LLMValidationError
    client = EmptyThenValidClient({"text": "改写"})
    with pytest.raises(LLMValidationError, match="no final content"):
        await _call_with_json_repair(client, [
            {"content": "system"}, {"content": "user"},
        ], "balanced")
    assert client.calls == 1
