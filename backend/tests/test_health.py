"""Tests for the /api/health endpoint."""

import pytest


@pytest.mark.asyncio
async def test_health_endpoint(client):
    """GET /api/health returns 200 with status=ok, mode=mock, version=0.1.0."""
    resp = await client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["mode"] == "mock"
    assert data["version"] == "0.1.0"
