"""Tests for LLM settings Pydantic schemas."""

import pytest
from pydantic import ValidationError

from app.schemas.llm_settings import (
    LLMSettingsUpdate,
    ConnectionTestRequest,
    PROVIDER_PRESETS,
)


class TestLLMSettingsUpdate:
    def test_valid_mock_mode(self):
        update = LLMSettingsUpdate(mode="mock")
        assert update.mode == "mock"

    def test_valid_llm_mode(self):
        update = LLMSettingsUpdate(
            mode="llm",
            base_url="https://api.openai.com/v1",
            model="gpt-4",
            api_key="sk-test",
        )
        assert update.mode == "llm"
        assert update.base_url == "https://api.openai.com/v1"

    def test_strips_trailing_slash(self):
        update = LLMSettingsUpdate(
            mode="llm",
            base_url="https://api.openai.com/v1/",
            model="gpt-4",
        )
        assert update.base_url == "https://api.openai.com/v1"

    def test_rejects_javascript_url(self):
        with pytest.raises(ValidationError):
            LLMSettingsUpdate(
                mode="llm",
                base_url="javascript:alert(1)",
                model="gpt-4",
            )

    def test_rejects_file_url(self):
        with pytest.raises(ValidationError):
            LLMSettingsUpdate(
                mode="llm",
                base_url="file:///etc/passwd",
                model="gpt-4",
            )

    def test_rejects_invalid_url_no_protocol(self):
        with pytest.raises(ValidationError):
            LLMSettingsUpdate(
                mode="llm",
                base_url="api.openai.com/v1",
                model="gpt-4",
            )

    def test_timeout_range(self):
        update = LLMSettingsUpdate(mode="mock", timeout_seconds=5)
        assert update.timeout_seconds == 5
        with pytest.raises(ValidationError):
            LLMSettingsUpdate(mode="mock", timeout_seconds=3)
        with pytest.raises(ValidationError):
            LLMSettingsUpdate(mode="mock", timeout_seconds=500)

    def test_temperature_range(self):
        update = LLMSettingsUpdate(mode="mock", temperature=0.0)
        assert update.temperature == 0.0
        with pytest.raises(ValidationError):
            LLMSettingsUpdate(mode="mock", temperature=-0.1)
        with pytest.raises(ValidationError):
            LLMSettingsUpdate(mode="mock", temperature=3.0)

    def test_max_tokens_range(self):
        update = LLMSettingsUpdate(mode="mock", max_output_tokens=256)
        assert update.max_output_tokens == 256
        with pytest.raises(ValidationError):
            LLMSettingsUpdate(mode="mock", max_output_tokens=100)


class TestConnectionTestRequest:
    def test_valid_request(self):
        req = ConnectionTestRequest(
            base_url="https://api.openai.com/v1",
            model="gpt-4",
        )
        assert req.api_style == "chat_completions"

    def test_rejects_invalid_url(self):
        with pytest.raises(ValidationError):
            ConnectionTestRequest(
                base_url="not-a-url",
                model="gpt-4",
            )


class TestProviderPresets:
    def test_all_presets_present(self):
        expected = ["custom", "openai", "deepseek", "siliconflow", "openrouter", "ollama"]
        for key in expected:
            assert key in PROVIDER_PRESETS

    def test_presets_have_required_fields(self):
        for key, preset in PROVIDER_PRESETS.items():
            assert preset.label
            assert preset.api_style in ("chat_completions", "responses")
            assert isinstance(preset.supports_model_listing, bool)

    def test_no_api_key_in_presets(self):
        for key, preset in PROVIDER_PRESETS.items():
            assert not hasattr(preset, "api_key")
