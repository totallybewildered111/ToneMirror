"""Comparison service: character-level diff with grouped consecutive changes."""

import difflib

from app.schemas.compare import CompareResult, DiffSegment


def _build_diff_segments(original: str, rewritten: str) -> list[DiffSegment]:
    """Build diff segments using character-level SequenceMatcher, grouping consecutive changes."""
    matcher = difflib.SequenceMatcher(None, original, rewritten)
    segments: list[DiffSegment] = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            segments.append(
                DiffSegment(
                    type="equal",
                    text=original[i1:i2],
                    start=i1,
                    end=i2,
                )
            )
        elif tag == "replace":
            # A replace is a delete + insert
            segments.append(
                DiffSegment(
                    type="delete",
                    text=original[i1:i2],
                    start=i1,
                    end=i2,
                )
            )
            segments.append(
                DiffSegment(
                    type="insert",
                    text=rewritten[j1:j2],
                    start=j1,
                    end=j2,
                )
            )
        elif tag == "delete":
            segments.append(
                DiffSegment(
                    type="delete",
                    text=original[i1:i2],
                    start=i1,
                    end=i2,
                )
            )
        elif tag == "insert":
            segments.append(
                DiffSegment(
                    type="insert",
                    text=rewritten[j1:j2],
                    start=j1,
                    end=j2,
                )
            )

    return segments


def compare(original: str, rewritten: str) -> CompareResult:
    """Compare original and rewritten text, returning character-level diff segments."""
    segments = _build_diff_segments(original, rewritten)
    return CompareResult(
        original=original,
        rewritten=rewritten,
        segments=segments,
    )
