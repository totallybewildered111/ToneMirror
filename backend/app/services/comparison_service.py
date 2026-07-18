"""Comparison service: character-level diff with grouped consecutive changes."""

import difflib

from app.schemas.compare import CompareResult, DiffSegment


def _build_diff_segments(original: str, rewritten: str) -> list[DiffSegment]:
    """Build diff segments using character-level SequenceMatcher, grouping
    consecutive changes of the same type into larger segments for cleaner display.
    """
    matcher = difflib.SequenceMatcher(None, original, rewritten)
    raw_segments: list[DiffSegment] = []

    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        if tag == "equal":
            raw_segments.append(
                DiffSegment(
                    type="equal",
                    text=original[i1:i2],
                    start=i1,
                    end=i2,
                )
            )
        elif tag == "replace":
            # A replace is a delete + insert
            raw_segments.append(
                DiffSegment(
                    type="delete",
                    text=original[i1:i2],
                    start=i1,
                    end=i2,
                )
            )
            raw_segments.append(
                DiffSegment(
                    type="insert",
                    text=rewritten[j1:j2],
                    start=j1,
                    end=j2,
                )
            )
        elif tag == "delete":
            raw_segments.append(
                DiffSegment(
                    type="delete",
                    text=original[i1:i2],
                    start=i1,
                    end=i2,
                )
            )
        elif tag == "insert":
            raw_segments.append(
                DiffSegment(
                    type="insert",
                    text=rewritten[j1:j2],
                    start=j1,
                    end=j2,
                )
            )

    # Group consecutive segments of the same type into larger segments
    return _merge_consecutive_segments(raw_segments)


def _merge_consecutive_segments(segments: list[DiffSegment]) -> list[DiffSegment]:
    """Merge consecutive segments that share the same type.

    For 'equal', 'delete', and 'insert' segments, adjacent segments of the
    same type are combined into a single larger segment with concatenated
    text and corrected start/end positions.
    """
    if not segments:
        return []

    merged: list[DiffSegment] = [segments[0]]

    for seg in segments[1:]:
        prev = merged[-1]
        if seg.type == prev.type:
            # Merge: concatenate text and extend position range
            merged[-1] = DiffSegment(
                type=prev.type,
                text=prev.text + seg.text,
                start=prev.start,
                end=seg.end,
            )
        else:
            merged.append(seg)

    return merged


def compare(original: str, rewritten: str) -> CompareResult:
    """Compare original and rewritten text, returning character-level diff segments."""
    segments = _build_diff_segments(original, rewritten)
    return CompareResult(
        original=original,
        rewritten=rewritten,
        segments=segments,
    )
