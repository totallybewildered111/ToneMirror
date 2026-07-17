"""Tests for the /api/analyze endpoint."""

import pytest

CASE1_TEXT = "这些外地人就是没素质，一来就把小区搞得乌烟瘴气。"
CASE4_TEXT = "这个视频为了流量，不惜歪曲事实来博眼球。"


@pytest.mark.asyncio
async def test_empty_text_validation(client):
    """POST /api/analyze with empty text returns 422."""
    resp = await client.post("/api/analyze", json={"text": ""})
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_too_short_text(client):
    """POST /api/analyze with 1-char text returns 422."""
    resp = await client.post("/api/analyze", json={"text": "你"})
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_too_long_text(client):
    """POST /api/analyze with >3000 chars returns 422."""
    resp = await client.post("/api/analyze", json={"text": "a" * 3001})
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_mock_analysis_case1(client):
    """Case 1 text returns valid AnalysisResult with risk_items and high risk."""
    resp = await client.post("/api/analyze", json={"text": CASE1_TEXT})
    assert resp.status_code == 200
    data = resp.json()
    assert data["risk_level"] == "high"
    assert len(data["risk_items"]) > 0
    assert data["risk_score"] >= 0


@pytest.mark.asyncio
async def test_mock_analysis_case4_low_risk(client):
    """Case 4 (video criticism) returns low or moderate risk."""
    resp = await client.post("/api/analyze", json={"text": CASE4_TEXT})
    assert resp.status_code == 200
    data = resp.json()
    assert data["risk_level"] in ("low", "moderate")


@pytest.mark.asyncio
async def test_risk_item_positions(client):
    """Verify risk_item start/end positions match the actual span in the text."""
    resp = await client.post("/api/analyze", json={"text": CASE1_TEXT})
    assert resp.status_code == 200
    data = resp.json()
    text = CASE1_TEXT
    for item in data["risk_items"]:
        span = item["span"]
        start = item["start"]
        end = item["end"]
        assert text[start:end] == span, (
            f"Position mismatch: text[{start}:{end}] = {text[start:end]!r}, expected {span!r}"
        )


@pytest.mark.asyncio
async def test_analysis_result_structure(client):
    """Verify all required top-level fields are present in the response."""
    resp = await client.post("/api/analyze", json={"text": CASE1_TEXT})
    assert resp.status_code == 200
    data = resp.json()
    required_fields = [
        "analysis_id",
        "risk_level",
        "risk_score",
        "confidence",
        "summary",
        "core_intent",
        "core_facts",
        "user_position",
        "emotion",
        "tendencies",
        "risk_items",
        "audience_reactions",
        "conflict_path",
        "recommended_tools",
    ]
    for field in required_fields:
        assert field in data, f"Missing field: {field}"
