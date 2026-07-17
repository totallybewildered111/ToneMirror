"""Text utility functions for Chinese text processing."""

import re


def truncate_for_log(text: str, max_len: int = 50) -> str:
    """Truncate text for safe logging, never exposing full content."""
    if len(text) <= max_len:
        return text
    return text[:max_len] + f"...[truncated, total={len(text)}]"


def count_chinese_chars(text: str) -> int:
    """Count the number of Chinese characters in text."""
    return len(re.findall(r"[\u4e00-\u9fff]", text))


def is_mostly_chinese(text: str) -> bool:
    """Check if text is predominantly Chinese (>50% Chinese characters)."""
    if not text.strip():
        return False
    chinese_count = count_chinese_chars(text)
    # Count non-whitespace characters
    total = len(re.sub(r"\s", "", text))
    if total == 0:
        return False
    return (chinese_count / total) > 0.5
