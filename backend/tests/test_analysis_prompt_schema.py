import json

from app.prompts.analysis_prompt import build_analysis_prompt, get_analysis_json_schema
from app.services.llm_analysis_service import _validate_analysis_result


def test_model_schema_excludes_backend_owned_sections():
    schema = json.loads(get_analysis_json_schema())
    properties = schema["properties"]

    assert "risk_items" in properties
    assert "tendencies" in properties
    assert "execution" not in properties
    assert "distribution_analysis" not in properties
    assert "analysis_reliability" not in properties


def test_model_schema_keeps_required_analysis_fields():
    schema = json.loads(get_analysis_json_schema())
    required = set(schema["required"])

    assert {"summary", "core_intent", "emotion", "tendencies", "risk_items"} <= required


def test_production_analysis_prompt_stays_bounded():
    messages = build_analysis_prompt(
        "这是一段测试文本", "general", "unknown", "unknown"
    )

    assert len(messages[0]["content"]) < 12_000
    assert "只输出纯JSON" in messages[0]["content"]


def test_backend_replaces_repeated_model_analysis_ids():
    payload = {
        "analysis_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
        "risk_level": "low",
        "risk_score": 0,
        "confidence": 0.9,
        "summary": "普通通知",
        "core_intent": "通知会议时间",
        "core_facts": ["会议改到下午三点"],
        "user_position": "通知者",
        "emotion": {"primary": "中性", "intensity": 1, "tone": "平静"},
        "tendencies": {
            "fact_inference": 0,
            "behavior_personality": 0,
            "individual_group": 0,
            "cooperation_conflict": 0,
            "specific_abstract": 0,
            "solution_venting": 0,
            "open_judgment": 0,
        },
        "risk_items": [],
        "audience_reactions": [],
        "conflict_path": [],
        "recommended_tools": [],
    }

    first = _validate_analysis_result(dict(payload), "llm")
    second = _validate_analysis_result(dict(payload), "llm")

    assert first.analysis_id.startswith("ana_")
    assert second.analysis_id.startswith("ana_")
    assert first.analysis_id != second.analysis_id
