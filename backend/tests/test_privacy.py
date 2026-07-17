"""Tests for privacy utility functions."""

import pytest

from app.utils.privacy_utils import mask_text, sanitize_text_for_log


def test_log_does_not_contain_full_text():
    """sanitize_text_for_log must not return the full original text."""
    text = "这些外地人就是没素质，一来就把小区搞得乌烟瘴气。"
    result = sanitize_text_for_log(text)
    assert text not in result
    assert "chars" in result


def test_mask_text():
    """mask_text shows first 5 and last 5 chars with *** in the middle."""
    text = "这是一段比较长的测试文本用来验证掩码功能是否正确"
    result = mask_text(text)
    assert result.startswith(text[:5])
    assert result.endswith(text[-5:])
    assert "***" in result
