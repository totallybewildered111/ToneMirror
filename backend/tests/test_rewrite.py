"""Tests for the /api/rewrite, /api/transform, and /api/compare endpoints."""

import pytest

CASE1_TEXT = "这些外地人就是没素质，一来就把小区搞得乌烟瘴气。真是丢人。"


async def _get_analysis(client, text: str) -> dict:
    """Helper: run analysis and return the result dict."""
    resp = await client.post("/api/analyze", json={"text": text})
    assert resp.status_code == 200
    return resp.json()


@pytest.mark.asyncio
async def test_rewrite_returns_three_modes(client):
    """POST /api/rewrite returns exactly 3 rewrite results (preserve, balanced, public)."""
    analysis = await _get_analysis(client, CASE1_TEXT)
    resp = await client.post(
        "/api/rewrite",
        json={"text": CASE1_TEXT, "analysis_result": analysis},
    )
    assert resp.status_code == 200
    data = resp.json()
    rewrites = data["rewrites"]
    assert len(rewrites) == 3
    modes = {r["mode"] for r in rewrites}
    assert modes == {"preserve", "balanced", "public"}


@pytest.mark.asyncio
async def test_rewrite_quality_scores(client):
    """Verify all quality scores are between 0 and 1."""
    analysis = await _get_analysis(client, CASE1_TEXT)
    resp = await client.post(
        "/api/rewrite",
        json={"text": CASE1_TEXT, "analysis_result": analysis},
    )
    assert resp.status_code == 200
    for rw in resp.json()["rewrites"]:
        q = rw["quality"]
        for key in (
            "semantic_preservation",
            "stance_preservation",
            "emotion_preservation",
            "risk_reduction",
            "naturalness",
        ):
            assert 0.0 <= q[key] <= 1.0, f"{key}={q[key]} out of range in mode={rw['mode']}"


@pytest.mark.asyncio
async def test_transform_endpoint(client):
    """POST /api/transform with valid tool and span returns transformed text."""
    text = CASE1_TEXT
    span = "外地人"
    start = text.find(span)
    end = start + len(span)
    resp = await client.post(
        "/api/transform",
        json={
            "text": text,
            "tool": "identity_neutralize",
            "span": span,
            "start": start,
            "end": end,
        },
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["tool"] == "identity_neutralize"
    assert data["original_text"] == text
    assert data["transformed_text"] != text
    assert len(data["changes"]) > 0


@pytest.mark.asyncio
async def test_compare_endpoint(client):
    """POST /api/compare returns diff segments."""
    original = "这些外地人就是没素质"
    rewritten = "有些人真的太过分了"
    resp = await client.post(
        "/api/compare",
        json={"original": original, "rewritten": rewritten},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["original"] == original
    assert data["rewritten"] == rewritten
    assert len(data["segments"]) > 0
    # Every segment must have a valid type
    for seg in data["segments"]:
        assert seg["type"] in ("equal", "delete", "insert")
