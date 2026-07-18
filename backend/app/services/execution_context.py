"""Request-local execution observability without storing user text."""

from __future__ import annotations

from contextvars import ContextVar

_request_id: ContextVar[str | None] = ContextVar("llm_request_id", default=None)
_call_counts: ContextVar[dict[str, int] | None] = ContextVar("llm_call_counts", default=None)


def begin(request_id: str) -> None:
    _request_id.set(request_id)
    _call_counts.set({})


def request_id() -> str | None:
    return _request_id.get()


def increment(operation: str) -> None:
    counts = dict(_call_counts.get() or {})
    counts[operation] = counts.get(operation, 0) + 1
    _call_counts.set(counts)


def counts() -> dict[str, int]:
    return dict(_call_counts.get() or {})
