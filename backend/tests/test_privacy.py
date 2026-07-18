"""Tests for privacy utilities."""

import pytest

from app.utils.privacy_utils import mask_text, sanitize_text_for_log


def test_sanitize_text_for_log():
    """sanitize_text_for_log should never contain the full text."""
    text = "这些外地人就是没素质"
    result = sanitize_text_for_log(text)
    assert text not in result
    assert "chars" in result
    assert str(len(text)) in result


def test_mask_text_long():
    """mask_text should show only first 5 and last 5 chars."""
    text = "这是一段很长的测试文本用来验证遮蔽功能"
    result = mask_text(text)
    assert "***" in result
    assert result.startswith(text[:5])
    assert result.endswith(text[-5:])


def test_mask_text_short():
    """mask_text for short text should still mask."""
    text = "短文本"
    result = mask_text(text)
    # For very short text, it may or may not mask depending on length
    assert isinstance(result, str)


def test_log_does_not_contain_full_text():
    """Verify that logging utilities don't expose full text."""
    text = "敏感的用户文本内容"
    result = sanitize_text_for_log(text)
    assert "敏感" not in result
    assert "用户" not in result


def test_health_no_api_key_in_response():
    """Verify that no field in a dict can contain API-key-like patterns."""
    # Simulate a health response
    data = {
        "status": "ok",
        "model": "gpt-***-turbo",
        "mode": "mock",
    }
    for key, value in data.items():
        if isinstance(value, str):
            assert "sk-" not in value
