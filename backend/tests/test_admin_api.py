"""Tests for admin LLM management API."""

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
class TestAdminSettings:
    async def test_get_settings_returns_public_config(self, client):
        resp = await client.get("/api/admin/llm/settings")
        assert resp.status_code == 200
        data = resp.json()
        assert "configured_mode" in data
        assert "active_mode" in data
        assert "api_key_configured" in data
        # Must NOT contain api_key field
        assert "api_key" not in data
        assert "LLM_API_KEY" not in str(data)

    async def test_get_settings_has_all_fields(self, client):
        resp = await client.get("/api/admin/llm/settings")
        data = resp.json()
        expected_fields = [
            "configured_mode", "active_mode", "provider", "base_url",
            "api_key_configured", "model", "api_style", "timeout_seconds",
            "max_retries", "temperature", "max_output_tokens",
            "rewrite_parallel", "consistency_review_enabled",
            "json_repair_enabled", "fallback_enabled", "fallback_mode",
            "config_source", "restart_required", "warnings",
        ]
        for field in expected_fields:
            assert field in data, f"Missing field: {field}"

    async def test_update_settings_mock_mode(self, client):
        resp = await client.put("/api/admin/llm/settings", json={
            "mode": "mock",
            "provider": "custom",
            "base_url": "",
            "model": "",
            "api_style": "chat_completions",
            "timeout_seconds": 60,
            "max_retries": 2,
            "temperature": 0.2,
            "max_output_tokens": 4000,
            "rewrite_parallel": True,
            "consistency_review_enabled": True,
            "json_repair_enabled": True,
            "fallback_enabled": True,
            "fallback_mode": "mock",
        })
        assert resp.status_code == 200
        data = resp.json()
        assert data["saved"] is True

    async def test_update_settings_invalid_url(self, client):
        resp = await client.put("/api/admin/llm/settings", json={
            "mode": "llm",
            "provider": "custom",
            "base_url": "javascript:alert(1)",
            "model": "test",
            "api_style": "chat_completions",
        })
        assert resp.status_code == 422  # Validation error

    async def test_get_presets(self, client):
        resp = await client.get("/api/admin/llm/presets")
        assert resp.status_code == 200
        data = resp.json()
        assert "custom" in data
        assert "openai" in data
        assert "deepseek" in data
        assert "ollama" in data
        # Each preset has required fields
        for key, preset in data.items():
            assert "label" in preset
            assert "base_url" in preset
            assert "api_style" in preset

    async def test_reset_settings(self, client):
        resp = await client.post("/api/admin/llm/reset", json={})
        assert resp.status_code == 200
        data = resp.json()
        assert data["saved"] is True

    async def test_get_diagnostics_empty(self, client):
        resp = await client.get("/api/admin/llm/diagnostics")
        assert resp.status_code == 200
        assert isinstance(resp.json(), list)

    async def test_clear_diagnostics(self, client):
        resp = await client.delete("/api/admin/llm/diagnostics")
        assert resp.status_code == 200
        assert resp.json()["success"] is True

    async def test_get_stats(self, client):
        resp = await client.get("/api/admin/llm/stats")
        assert resp.status_code == 200
        data = resp.json()
        assert "total_calls" in data
        assert "success_rate" in data

    async def test_clear_api_key_endpoint(self, client):
        resp = await client.delete("/api/admin/llm/api-key")
        assert resp.status_code == 200


@pytest.mark.asyncio
class TestConnectionTest:
    async def test_connection_test_validation_empty_url(self, client):
        """Empty base_url is rejected by Pydantic validation (422)."""
        resp = await client.post("/api/admin/llm/test-connection", json={
            "provider": "custom",
            "base_url": "",
            "model": "",
            "api_style": "chat_completions",
            "timeout_seconds": 10,
        })
        # Pydantic validator requires base_url to start with http:// or https://
        assert resp.status_code == 422

    async def test_connection_test_records_diagnostic(self, client):
        """A connection test with a valid but unreachable URL records a diagnostic."""
        await client.post("/api/admin/llm/test-connection", json={
            "provider": "custom",
            "base_url": "http://localhost:19999/v1",
            "model": "test-model",
            "api_style": "chat_completions",
            "timeout_seconds": 5,
        })
        resp = await client.get("/api/admin/llm/diagnostics")
        records = resp.json()
        test_records = [r for r in records if r["operation"] == "connection_test"]
        assert len(test_records) >= 1
