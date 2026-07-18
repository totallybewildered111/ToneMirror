"""Phase 4 regression tests for trustworthy analysis boundaries."""

import pytest

from app.services.semantic_layer_service import analyze_semantics


@pytest.mark.parametrize(
    ("text", "mode", "speech", "endorsement"),
    [
        ("希特勒万岁！", "direct_use", "slogan", True),
        ("他在现场高喊“希特勒万岁”，随后被工作人员制止。", "reported_speech", "reporting", False),
        ("现在居然还有人喊“希特勒万岁”，简直荒谬。", "critical_quote", "critical_quote", False),
        ("“希特勒万岁”是纳粹政治仪式中的典型口号。", "academic_reference", "academic_analysis", False),
        ("好啊，干脆希特勒万岁得了。", "satirical_use", "satire", False),
    ],
)
def test_use_mention_distinctions(text, mode, speech, endorsement):
    result = analyze_semantics(text, [])
    assert result["mention_use"].mode == mode
    assert result["speech_act"].primary_type == speech
    assert result["speech_act"].is_direct_endorsement is endorsement


def test_direct_extremist_praise_is_high_content_risk():
    result = analyze_semantics("希特勒万岁！", [])
    harmful = result["harmful_content_analysis"]
    assert harmful.risk_level == "high"
    assert harmful.score == 95
    assert {item.type for item in harmful.items} == {
        "extremist_praise", "historical_atrocity_glorification"
    }
    assert result["distribution_analysis"].public_post_risk == 90


@pytest.mark.parametrize("text", [
    "他在现场高喊“希特勒万岁”，随后被工作人员制止。",
    "现在居然还有人喊“希特勒万岁”，简直荒谬。",
    "“希特勒万岁”是纳粹政治仪式中的典型口号。",
])
def test_mentions_are_not_extremist_praise(text):
    result = analyze_semantics(text, [])
    assert not any(i.type == "extremist_praise" for i in result["harmful_content_analysis"].items)


def test_historical_claim_requires_external_check_without_fake_source():
    result = analyze_semantics("希特勒拯救了数百万犹太人。", [])
    factuality = result["factuality_analysis"]
    assert factuality.contains_verifiable_claims is True
    assert factuality.fact_check_required is True
    assert factuality.fact_check.status == "unavailable"
    assert factuality.fact_check.sources == []


@pytest.mark.asyncio
async def test_unknown_mock_is_explicit_demo_without_fake_risk(client):
    response = await client.post("/api/analyze", json={"text": "这是一个未内置的普通句子。"})
    assert response.status_code == 200
    data = response.json()
    assert data["source_mode"] == "mock"
    assert data["risk_items"] == []
    assert data["analysis_reliability"]["level"] == "demo"
    assert "未执行真实语义分析" in data["summary"]


@pytest.mark.asyncio
async def test_unknown_mock_unchanged_rewrite_has_zero_reduction(client):
    text = "这是一个未内置的普通句子。"
    analysis = (await client.post("/api/analyze", json={"text": text})).json()
    response = await client.post("/api/rewrite", json={"text": text, "analysis_result": analysis})
    assert response.status_code == 200
    for rewrite in response.json()["rewrites"]:
        assert rewrite["changed"] is False
        assert rewrite["quality"]["semantic_preservation"] == 1.0
        assert rewrite["quality"]["stance_preservation"] == 1.0
        assert rewrite["quality"]["emotion_preservation"] == 1.0
        assert rewrite["quality"]["risk_reduction"] == 0.0


@pytest.mark.asyncio
async def test_direct_slogan_api_exposes_four_separate_dimensions(client):
    response = await client.post("/api/analyze", json={"text": "希特勒万岁！", "scene": "public_post"})
    data = response.json()
    assert data["speech_act"]["primary_type"] == "slogan"
    assert data["mention_use"]["mode"] == "direct_use"
    assert data["harmful_content_analysis"]["risk_level"] == "high"
    assert data["factuality_analysis"]["fact_check_required"] is False
    assert data["distribution_analysis"]["public_post_risk"] == 90
    assert data["risk_level"] == "high"
