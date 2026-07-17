"""Privacy utility functions for safe text handling in logs."""


def sanitize_text_for_log(text: str) -> str:
    """Return only length information for logging, never the actual text."""
    return f"[text: {len(text)} chars]"


def mask_text(text: str) -> str:
    """Show only first 5 and last 5 characters, masking the middle."""
    if len(text) <= 12:
        return text[:3] + "***" + text[-3:] if len(text) > 6 else text
    return text[:5] + "***" + text[-5:]
