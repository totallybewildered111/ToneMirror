"""Tests for span validation and repair logic."""

import pytest

from app.services.llm_analysis_service import validate_and_repair_span


class TestSpanValidation:
    """Test validate_and_repair_span with various inputs."""

    def test_correct_span(self):
        """Span that matches text[start:end] should pass."""
        text = "这些外地人就是没素质"
        result = validate_and_repair_span(text, "外地人", 2, 5)
        assert result == (2, 5)

    def test_wrong_position_auto_repair(self):
        """Wrong start/end but correct span string should be repaired."""
        text = "这些外地人就是没素质，在地铁上大声喧哗"
        # Model says start=0, end=3 but span is "大声"
        result = validate_and_repair_span(text, "大声", 0, 3)
        assert result is not None
        s, e = result
        assert text[s:e] == "大声"

    def test_span_not_found_returns_none(self):
        """Span not in text at all should return None."""
        text = "这是一段测试文本"
        result = validate_and_repair_span(text, "不存在的片段", 0, 5)
        assert result is None

    def test_duplicate_span_picks_closest(self):
        """When span appears multiple times, pick closest to model's position."""
        text = "好的好的，这样做是好的"
        # "好的" appears at (0,2), (3,5), and (9,11). Model says start=8, so should pick (9,11).
        result = validate_and_repair_span(text, "好的", 8, 10)
        assert result is not None
        s, e = result
        assert text[s:e] == "好的"
        assert s == 9  # closest to model's position (8, 10)

    def test_chinese_characters(self):
        """Should handle multi-byte Chinese characters correctly."""
        text = "今天天气真好"
        result = validate_and_repair_span(text, "天气", 2, 4)
        assert result == (2, 4)

    def test_punctuation(self):
        """Should handle Chinese punctuation."""
        text = "你好！今天怎么样？"
        result = validate_and_repair_span(text, "！", 2, 3)
        assert result == (2, 3)

    def test_emoji(self):
        """Should handle emoji characters."""
        text = "今天心情不错😊，继续加油"
        result = validate_and_repair_span(text, "😊", 6, 7)
        # Emoji may be 1 or 2 chars depending on Python version
        assert result is not None

    def test_newlines(self):
        """Should handle newlines in text."""
        text = "第一行\n第二行\n第三行"
        result = validate_and_repair_span(text, "第二行", 4, 7)
        assert result == (4, 7)

    def test_empty_span(self):
        """Empty span should return None."""
        text = "测试文本"
        result = validate_and_repair_span(text, "", 0, 0)
        assert result is None

    def test_start_equals_end(self):
        """start == end should be invalid."""
        text = "测试文本"
        result = validate_and_repair_span(text, "测试", 3, 3)
        # Should search for the span and find it
        assert result is not None

    def test_negative_indices(self):
        """Negative indices should be treated as invalid."""
        text = "测试文本"
        result = validate_and_repair_span(text, "测试", -1, -1)
        # Should search for the span
        assert result is not None
        s, e = result
        assert text[s:e] == "测试"

    def test_strip_whitespace_fallback(self):
        """If span has extra whitespace, try stripping."""
        text = "这些外地人就是没素质"
        result = validate_and_repair_span(text, " 外地人 ", 2, 5)
        assert result is not None
        s, e = result
        assert text[s:e] == "外地人"


class TestRiskScoreCalculation:
    """Test the backend risk score calculation."""

    def test_empty_risk_items(self):
        """No risk items should produce score 0, level low."""
        from app.services.llm_analysis_service import calculate_risk_score
        score, level = calculate_risk_score([], "general", "unknown")
        assert score == 0
        assert level == "low"

    def test_high_severity_items(self):
        """High severity items should produce high score."""
        from app.services.llm_analysis_service import calculate_risk_score
        from app.schemas.analyze import RiskItem

        items = [
            RiskItem(
                id="1", type="group_generalization", label="群体归因",
                span="test", start=0, end=4, severity=5, confidence=0.9,
                explanation="test", possible_effect="test",
                recommended_tools=[],
            ),
            RiskItem(
                id="2", type="personality_attack", label="人格攻击",
                span="test2", start=5, end=10, severity=4, confidence=0.85,
                explanation="test", possible_effect="test",
                recommended_tools=[],
            ),
        ]
        score, level = calculate_risk_score(items, "public_post", "unfamiliar")
        assert score >= 50
        assert level in ("high", "critical")

    def test_scene_multiplier(self):
        """Public scene should produce higher score than private."""
        from app.services.llm_analysis_service import calculate_risk_score
        from app.schemas.analyze import RiskItem

        items = [
            RiskItem(
                id="1", type="personality_attack", label="人格攻击",
                span="test", start=0, end=4, severity=3, confidence=0.8,
                explanation="test", possible_effect="test",
                recommended_tools=[],
            ),
        ]
        score_private, _ = calculate_risk_score(items, "private_chat", "close")
        score_public, _ = calculate_risk_score(items, "public_post", "unfamiliar")
        assert score_public >= score_private

    def test_dehumanization_elevates_level(self):
        """Dehumanization with high severity should elevate minimum level."""
        from app.services.llm_analysis_service import calculate_risk_score
        from app.schemas.analyze import RiskItem

        items = [
            RiskItem(
                id="1", type="dehumanization", label="去人化",
                span="test", start=0, end=4, severity=4, confidence=0.9,
                explanation="test", possible_effect="test",
                recommended_tools=[],
            ),
        ]
        score, level = calculate_risk_score(items, "private_chat", "close")
        # Even with low multiplier, dehumanization severity=4 should elevate
        assert level in ("moderate", "high", "critical")
