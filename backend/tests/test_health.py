"""Tests for the health check endpoint."""

import pytest


@pytest.mark.asyncio
async def test_health_check(client):
    """Health check returns ok with mode and configuration info."""
    # Ensure clean state (other tests may have saved runtime config)
    await client.post("/api/admin/llm/reset")

    resp = await client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["configured_mode"] == "mock"
    assert data["active_mode"] == "mock"
    assert "version" in data
    assert "model" in data
    assert "api_style" in data
    # Ensure no sensitive data is exposed
    assert "sk-" not in str(data)


@pytest.mark.asyncio
async def test_health_no_api_key_leak(client):
    """Health check never exposes API key or base URL."""
    resp = await client.get("/api/health")
    data = resp.json()
    # Even in mock mode, ensure no sensitive fields exist
    for key, value in data.items():
        if isinstance(value, str):
            assert "sk-" not in value, f"API key leaked in field '{key}'"
            assert "Bearer" not in value, f"Bearer token leaked in field '{key}'"
