"""Tests for rewrite, transform, compare, and consistency review."""

import pytest

CASE1_TEXT = "这些外地人就是没素质，在地铁上大声喧哗，真是丢人。"


@pytest.mark.asyncio
async def test_rewrite_returns_three_modes(client):
    """Rewrite endpoint should return exactly 3 modes."""
    # First get an analysis
    resp = await client.post("/api/analyze", json={"text": CASE1_TEXT})
    assert resp.status_code == 200
    analysis = resp.json()

    # Then rewrite
    resp = await client.post("/api/rewrite", json={
        "text": CASE1_TEXT,
        "analysis_result": analysis,
    })
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["rewrites"]) == 3
    modes = [r["mode"] for r in data["rewrites"]]
    assert set(modes) == {"preserve", "balanced", "public"}


@pytest.mark.asyncio
async def test_rewrite_quality_scores_valid(client):
    """All quality scores should be between 0 and 1."""
    resp = await client.post("/api/analyze", json={"text": CASE1_TEXT})
    analysis = resp.json()

    resp = await client.post("/api/rewrite", json={
        "text": CASE1_TEXT,
        "analysis_result": analysis,
    })
    data = resp.json()
    for rewrite in data["rewrites"]:
        q = rewrite["quality"]
        for field in [
            "semantic_preservation", "stance_preservation",
            "emotion_preservation", "risk_reduction", "naturalness",
            "over_sanitization",
        ]:
            assert 0.0 <= q[field] <= 1.0, f"{field}={q[field]} out of range"


@pytest.mark.asyncio
async def test_rewrite_has_warnings_field(client):
    """Each rewrite should have a warnings field (may be empty)."""
    resp = await client.post("/api/analyze", json={"text": CASE1_TEXT})
    analysis = resp.json()

    resp = await client.post("/api/rewrite", json={
        "text": CASE1_TEXT,
        "analysis_result": analysis,
    })
    data = resp.json()
    for rewrite in data["rewrites"]:
        assert "warnings" in rewrite
        assert isinstance(rewrite["warnings"], list)


@pytest.mark.asyncio
async def test_transform_endpoint(client):
    """Transform endpoint should return modified text."""
    resp = await client.post("/api/transform", json={
        "text": CASE1_TEXT,
        "tool": "identity_neutralize",
        "span": "外地人",
        "start": 2,
        "end": 5,
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["transformed_text"] != CASE1_TEXT
    assert data["tool"] == "identity_neutralize"


@pytest.mark.asyncio
async def test_compare_endpoint(client):
    """Compare endpoint should return diff segments."""
    resp = await client.post("/api/compare", json={
        "original": "这些外地人就是没素质",
        "rewritten": "有些人确实不太注意公共礼仪",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert "segments" in data
    assert len(data["segments"]) > 0
    for seg in data["segments"]:
        assert seg["type"] in ("equal", "delete", "insert")
