"""Tests for the analysis pipeline: mock mode, hybrid features, span validation."""

import pytest


CASE1_TEXT = "这些外地人就是没素质，在地铁上大声喧哗，真是丢人。"
CASE2_TEXT = "这么简单的东西你都做不好，我真的怀疑你的能力。"
CASE3_TEXT = "他三个小时不回消息，肯定是故意不理我。"
CASE4_TEXT = "这个视频为了流量歪曲事实，把事件的因果关系完全搞反了。"


@pytest.mark.asyncio
async def test_empty_text_returns_422(client):
    resp = await client.post("/api/analyze", json={"text": ""})
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_short_text_returns_422(client):
    resp = await client.post("/api/analyze", json={"text": "A"})
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_long_text_returns_422(client):
    resp = await client.post("/api/analyze", json={"text": "A" * 3001})
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_case1_group_generalization(client):
    """Case 1: group generalization text should return valid analysis."""
    resp = await client.post("/api/analyze", json={
        "text": CASE1_TEXT,
        "scene": "public_post",
        "audience": "general_public",
        "relationship": "unfamiliar",
    })
    assert resp.status_code == 200
    data = resp.json()

    assert data["source_mode"] == "mock"
    assert data["risk_level"] in ("moderate", "high")
    assert 0 <= data["risk_score"] <= 100
    assert len(data["risk_items"]) > 0
    assert data["core_intent"]
    assert data["emotion"]
    assert data["tendencies"]


@pytest.mark.asyncio
async def test_scene_weight_increases_score(client):
    """Public scene should produce higher score than general."""
    resp_general = await client.post("/api/analyze", json={
        "text": CASE1_TEXT, "scene": "general",
    })
    resp_public = await client.post("/api/analyze", json={
        "text": CASE1_TEXT, "scene": "public_post",
    })
    assert resp_general.status_code == 200
    assert resp_public.status_code == 200
    # Public scene should have equal or higher score
    assert resp_public.json()["risk_score"] >= resp_general.json()["risk_score"]


@pytest.mark.asyncio
async def test_case4_low_risk(client):
    """Case 4: legitimate criticism should have low/moderate risk."""
    resp = await client.post("/api/analyze", json={
        "text": CASE4_TEXT, "scene": "public_post",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["risk_level"] in ("low", "moderate")


@pytest.mark.asyncio
async def test_risk_item_positions_valid(client):
    """All risk item start/end positions should be valid for the text."""
    resp = await client.post("/api/analyze", json={"text": CASE1_TEXT})
    data = resp.json()
    for item in data["risk_items"]:
        if item["start"] > 0 and item["end"] > 0:
            assert item["start"] < item["end"]
            assert item["end"] <= len(CASE1_TEXT)
            span = CASE1_TEXT[item["start"]:item["end"]]
            assert span == item["span"]


@pytest.mark.asyncio
async def test_analysis_all_fields_present(client):
    """Analysis result should contain all required top-level fields."""
    resp = await client.post("/api/analyze", json={"text": CASE1_TEXT})
    data = resp.json()
    required_fields = [
        "analysis_id", "source_mode", "risk_level", "risk_score",
        "confidence", "summary", "core_intent", "core_facts",
        "user_position", "emotion", "tendencies", "risk_items",
        "audience_reactions", "conflict_path", "recommended_tools",
        "warnings",
    ]
    for field in required_fields:
        assert field in data, f"Missing field: {field}"


@pytest.mark.asyncio
async def test_risk_item_has_source_field(client):
    """Each risk item should have a source field (rule/llm/both)."""
    resp = await client.post("/api/analyze", json={"text": CASE1_TEXT})
    data = resp.json()
    for item in data["risk_items"]:
        assert "source" in item
        assert item["source"] in ("rule", "llm", "both")
