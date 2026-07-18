"""Tests for LLM diagnostics service."""

from app.services import llm_diagnostics_service as diag


class TestDiagnostics:
    def setup_method(self):
        diag.clear_all()

    def test_record_and_retrieve(self):
        rid = diag.record_call(
            operation="analysis",
            model="gpt-4",
            api_style="chat_completions",
            success=True,
            latency_ms=500,
        )
        assert rid
        records = diag.get_recent()
        assert len(records) == 1
        assert records[0].operation == "analysis"
        assert records[0].success is True

    def test_newest_first(self):
        diag.record_call(operation="a", model="m1", api_style="cc", success=True, latency_ms=100)
        diag.record_call(operation="b", model="m2", api_style="cc", success=False, latency_ms=200)
        records = diag.get_recent()
        assert records[0].operation == "b"
        assert records[1].operation == "a"

    def test_ring_buffer_limit(self):
        for i in range(60):
            diag.record_call(operation=f"op_{i}", model="m", api_style="cc", success=True, latency_ms=i)
        records = diag.get_recent(50)
        assert len(records) <= 50

    def test_stats_empty(self):
        stats = diag.get_stats()
        assert stats["total_calls"] == 0
        assert stats["success_rate"] == 0.0

    def test_stats_with_records(self):
        diag.record_call(operation="a", model="m", api_style="cc", success=True, latency_ms=100)
        diag.record_call(operation="b", model="m", api_style="cc", success=False, latency_ms=200)
        stats = diag.get_stats()
        assert stats["total_calls"] == 2
        assert stats["success_count"] == 1
        assert stats["failure_count"] == 1
        assert stats["success_rate"] == 50.0
        assert stats["avg_latency_ms"] == 150

    def test_clear_all(self):
        diag.record_call(operation="a", model="m", api_style="cc", success=True, latency_ms=100)
        diag.clear_all()
        assert len(diag.get_recent()) == 0
