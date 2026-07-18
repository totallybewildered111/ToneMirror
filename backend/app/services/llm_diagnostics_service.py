"""LLM call diagnostics service.

Maintains an in-memory ring buffer of recent LLM call records.
Does NOT persist to disk — records are lost on restart.
Never stores prompts, user text, API keys, or full responses.
"""

from __future__ import annotations

import threading
import uuid
from collections import deque
from datetime import datetime, timezone

from app.schemas.llm_settings import LLMCallDiagnostic

_MAX_RECORDS = 50

_lock = threading.Lock()
_records: deque[LLMCallDiagnostic] = deque(maxlen=_MAX_RECORDS)


def record_call(
    *,
    operation: str,
    model: str,
    api_style: str,
    success: bool,
    latency_ms: int,
    retry_count: int = 0,
    error_type: str | None = None,
    fallback_used: bool = False,
    request_id: str | None = None,
) -> str:
    """Record a call diagnostic entry. Returns the request_id."""
    request_id = request_id or str(uuid.uuid4())[:12]
    entry = LLMCallDiagnostic(
        request_id=request_id,
        operation=operation,
        model=model,
        api_style=api_style,
        success=success,
        latency_ms=latency_ms,
        retry_count=retry_count,
        error_type=error_type,
        fallback_used=fallback_used,
        created_at=datetime.now(timezone.utc).isoformat(),
    )
    with _lock:
        _records.append(entry)
    return request_id


def get_recent(count: int = 20) -> list[LLMCallDiagnostic]:
    """Return the most recent diagnostic records (newest first)."""
    with _lock:
        items = list(_records)
    items.reverse()
    return items[:count]


def get_stats() -> dict:
    """Return aggregate statistics from diagnostic records."""
    with _lock:
        records = list(_records)

    if not records:
        return {
            "total_calls": 0,
            "success_count": 0,
            "failure_count": 0,
            "success_rate": 0.0,
            "avg_latency_ms": 0,
            "last_success_at": None,
            "last_failure_at": None,
        }

    success = [r for r in records if r.success]
    failure = [r for r in records if not r.success]

    total_latency = sum(r.latency_ms for r in records)

    return {
        "total_calls": len(records),
        "success_count": len(success),
        "failure_count": len(failure),
        "success_rate": round(len(success) / len(records) * 100, 1),
        "avg_latency_ms": round(total_latency / len(records)),
        "last_success_at": success[-1].created_at if success else None,
        "last_failure_at": failure[-1].created_at if failure else None,
    }


def clear_all() -> None:
    """Clear all diagnostic records."""
    with _lock:
        _records.clear()
