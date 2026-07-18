"""Tests for runtime config service."""

import json
import tempfile
from pathlib import Path

import pytest

from app.services.runtime_config_service import RuntimeConfigService, DEFAULT_CONFIG


@pytest.fixture
def config_dir(tmp_path):
    return tmp_path


@pytest.fixture
def config_service(config_dir):
    path = config_dir / "test_config.json"
    return RuntimeConfigService(config_path=path)


class TestRuntimeConfigService:
    def test_default_config_values(self):
        """DEFAULT_CONFIG has all expected keys."""
        expected_keys = [
            "mode", "provider", "base_url", "model", "api_style",
            "timeout_seconds", "max_retries", "temperature", "max_output_tokens",
            "rewrite_parallel", "consistency_review_enabled", "json_repair_enabled",
            "fallback_enabled", "fallback_mode",
        ]
        for key in expected_keys:
            assert key in DEFAULT_CONFIG

    def test_read_returns_none_when_missing(self, config_service):
        assert config_service.read() is None

    def test_write_and_read_back(self, config_service):
        data = {"mode": "llm", "provider": "deepseek", "base_url": "https://api.deepseek.com"}
        config_service.write(data)
        result = config_service.read()
        assert result is not None
        assert result["mode"] == "llm"
        assert result["provider"] == "deepseek"

    def test_write_creates_backup(self, config_service):
        config_service.write({"mode": "mock"})
        config_service.write({"mode": "llm"})
        # Backup should exist with old content
        backup = config_service.config_path.with_suffix(".json.bak")
        assert backup.exists()
        backup_data = json.loads(backup.read_text())
        assert backup_data["mode"] == "mock"

    def test_corrupt_json_falls_back_to_backup(self, config_service):
        config_service.write({"mode": "mock"})
        config_service.write({"mode": "llm"})
        # Corrupt the main file
        config_service.config_path.write_text("{invalid json")
        result = config_service.read()
        assert result is not None
        assert result["mode"] == "mock"  # From backup

    def test_corrupt_no_backup_returns_none(self, config_service):
        config_service.config_path.parent.mkdir(parents=True, exist_ok=True)
        config_service.config_path.write_text("{broken")
        result = config_service.read()
        assert result is None

    def test_reset_removes_file(self, config_service):
        config_service.write({"mode": "llm"})
        assert config_service.exists()
        defaults = config_service.reset_to_default()
        assert not config_service.exists()
        assert defaults["mode"] == "mock"

    def test_merge_with_defaults(self, config_service):
        partial = {"mode": "llm", "provider": "openai"}
        merged = config_service.merge_with_defaults(partial)
        assert merged["mode"] == "llm"
        assert merged["provider"] == "openai"
        assert merged["temperature"] == DEFAULT_CONFIG["temperature"]
        assert merged["timeout_seconds"] == DEFAULT_CONFIG["timeout_seconds"]

    def test_unknown_keys_ignored_in_merge(self, config_service):
        data = {"mode": "llm", "unknown_field": "value"}
        merged = config_service.merge_with_defaults(data)
        assert "unknown_field" not in merged
