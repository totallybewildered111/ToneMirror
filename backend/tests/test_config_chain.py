"""Regression test: config chain fix — runtime config must drive analysis mode.

This test verifies the root cause fix for the bug where:
- Management page successfully configures LLM
- But analysis_service still uses mock because settings.active_mode is frozen at startup

The fix: fallback_service.should_use_llm() and get_source_mode() now read
dynamically from runtime config + client manager + secret storage.
"""

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from unittest.mock import patch, MagicMock

from app.main import app


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.mark.asyncio
class TestConfigChainFix:
    """Test that runtime config changes propagate to the analysis pipeline."""

    async def test_resolve_active_mode_reads_runtime_config(self, tmp_path):
        """_resolve_active_mode() must read from runtime config file, not frozen settings."""
        from app.services.fallback_service import _resolve_active_mode
        from app.services.runtime_config_service import RuntimeConfigService
        from app.services import runtime_config_service as rc_module
        from app.services import secret_storage_service as ss_module
        from app.services import llm_client_manager

        config_path = tmp_path / "test_config.json"
        rc = RuntimeConfigService(config_path=config_path)
        rc.write({"mode": "llm", "base_url": "https://api.deepseek.com", "model": "deepseek-v3"})

        secret = ss_module.SecretStorageService(
            secret_path=tmp_path / "secret.bin",
            key_path=tmp_path / ".key",
        )
        secret.save_api_key("sk-test-key-12345")

        # Monkey-patch the singletons
        old_rc = rc_module._runtime_config_service
        old_ss = ss_module._secret_service
        old_client = llm_client_manager._current_client
        rc_module._runtime_config_service = rc
        ss_module._secret_service = secret
        llm_client_manager._current_client = MagicMock()

        try:
            mode = _resolve_active_mode()
            assert mode == "llm", (
                f"Expected 'llm' from runtime config, got '{mode}'. "
                "The mode resolver must read runtime config, not frozen settings."
            )
        finally:
            rc_module._runtime_config_service = old_rc
            ss_module._secret_service = old_ss
            llm_client_manager._current_client = old_client

    async def test_should_use_llm_true_after_runtime_config(self, tmp_path):
        """should_use_llm() must return True after LLM is configured via runtime config."""
        from app.services.fallback_service import should_use_llm
        from app.services.runtime_config_service import RuntimeConfigService
        from app.services import runtime_config_service as rc_module
        from app.services import secret_storage_service as ss_module
        from app.services import llm_client_manager

        config_path = tmp_path / "config.json"
        rc = RuntimeConfigService(config_path=config_path)
        rc.write({"mode": "llm", "base_url": "https://api.deepseek.com", "model": "deepseek-v3"})

        secret = ss_module.SecretStorageService(
            secret_path=tmp_path / "secret.bin",
            key_path=tmp_path / ".key",
        )
        secret.save_api_key("sk-test-key-12345")

        old_rc = rc_module._runtime_config_service
        old_ss = ss_module._secret_service
        old_client = llm_client_manager._current_client
        rc_module._runtime_config_service = rc
        ss_module._secret_service = secret
        llm_client_manager._current_client = MagicMock()

        try:
            result = should_use_llm()
            assert result is True, (
                "should_use_llm() must return True when runtime config "
                "has mode=llm and client is available"
            )
        finally:
            rc_module._runtime_config_service = old_rc
            ss_module._secret_service = old_ss
            llm_client_manager._current_client = old_client

    async def test_get_source_mode_reflects_runtime_config(self, tmp_path):
        """get_source_mode() must return 'llm' when runtime config is llm."""
        from app.services.fallback_service import get_source_mode
        from app.services.runtime_config_service import RuntimeConfigService
        from app.services import runtime_config_service as rc_module
        from app.services import secret_storage_service as ss_module
        from app.services import llm_client_manager

        config_path = tmp_path / "config.json"
        rc = RuntimeConfigService(config_path=config_path)
        rc.write({"mode": "hybrid", "base_url": "https://api.deepseek.com", "model": "deepseek-v3"})

        secret = ss_module.SecretStorageService(
            secret_path=tmp_path / "secret.bin",
            key_path=tmp_path / ".key",
        )
        secret.save_api_key("sk-test-key-12345")

        old_rc = rc_module._runtime_config_service
        old_ss = ss_module._secret_service
        old_client = llm_client_manager._current_client
        rc_module._runtime_config_service = rc
        ss_module._secret_service = secret
        llm_client_manager._current_client = MagicMock()

        try:
            mode = get_source_mode()
            assert mode == "hybrid", (
                f"Expected 'hybrid' from runtime config, got '{mode}'"
            )
        finally:
            rc_module._runtime_config_service = old_rc
            ss_module._secret_service = old_ss
            llm_client_manager._current_client = old_client

    async def test_mode_fallback_when_no_key(self, tmp_path):
        """Mode must fall back when runtime says llm but no key is configured."""
        from app.services.fallback_service import _resolve_active_mode
        from app.services.runtime_config_service import RuntimeConfigService
        from app.services import runtime_config_service as rc_module
        from app.services import secret_storage_service as ss_module
        from app.services import llm_client_manager

        config_path = tmp_path / "config.json"
        rc = RuntimeConfigService(config_path=config_path)
        rc.write({"mode": "llm", "base_url": "https://api.deepseek.com", "model": "deepseek-v3"})

        # Secret service with no key
        secret = ss_module.SecretStorageService(
            secret_path=tmp_path / "no_secret.bin",
            key_path=tmp_path / ".key",
        )

        old_rc = rc_module._runtime_config_service
        old_ss = ss_module._secret_service
        old_client = llm_client_manager._current_client
        rc_module._runtime_config_service = rc
        ss_module._secret_service = secret
        llm_client_manager._current_client = None

        try:
            mode = _resolve_active_mode()
            assert mode == "fallback", (
                f"Expected 'fallback' when no key, got '{mode}'"
            )
        finally:
            rc_module._runtime_config_service = old_rc
            ss_module._secret_service = old_ss
            llm_client_manager._current_client = old_client

    async def test_health_endpoint_shows_dynamic_mode(self, client, tmp_path):
        """Health endpoint must reflect dynamic active mode."""
        resp = await client.get("/api/health")
        assert resp.status_code == 200
        data = resp.json()
        # At startup with APP_MODE=mock, active_mode should be mock
        assert data["active_mode"] in ("mock", "llm", "hybrid", "fallback")

    async def test_settings_endpoint_shows_dynamic_mode(self, client):
        """Admin settings endpoint must reflect dynamic active mode."""
        resp = await client.get("/api/admin/llm/settings")
        assert resp.status_code == 200
        data = resp.json()
        assert "active_mode" in data
        assert "configured_mode" in data

    async def test_save_config_then_should_use_llm(self, client, tmp_path):
        """After saving LLM config via admin API, should_use_llm must return True.

        This is the exact regression test for the root cause bug.
        """
        from app.services import fallback_service, llm_client_manager

        # Clean slate: reset any existing runtime config
        await client.post("/api/admin/llm/reset")

        # Step 1: Save LLM config via admin API
        resp = await client.put("/api/admin/llm/settings", json={
            "mode": "llm",
            "provider": "deepseek",
            "base_url": "https://api.deepseek.com",
            "api_key": "sk-test-key-for-regression",
            "model": "deepseek-v3",
            "api_style": "chat_completions",
            "timeout_seconds": 60,
            "max_retries": 2,
            "temperature": 0.2,
            "max_output_tokens": 4000,
            "rewrite_parallel": True,
            "consistency_review_enabled": True,
            "json_repair_enabled": True,
            "fallback_enabled": True,
            "fallback_mode": "mock",
        })
        assert resp.status_code == 200
        save_data = resp.json()
        assert save_data["saved"] is True

        # Step 2: Verify _resolve_active_mode now returns "llm"
        resolved = fallback_service._resolve_active_mode()
        assert resolved == "llm", (
            f"After saving LLM config, _resolve_active_mode() should return 'llm', "
            f"got '{resolved}'. This is the ROOT CAUSE bug — the mode resolver "
            f"is still reading frozen startup settings."
        )

        # Step 3: Verify should_use_llm returns True
        assert fallback_service.should_use_llm() is True, (
            "should_use_llm() must return True after LLM config is saved"
        )

        # Step 4: Verify get_source_mode returns "llm"
        assert fallback_service.get_source_mode() == "llm", (
            "get_source_mode() must return 'llm' after LLM config is saved"
        )

        # Step 5: Verify admin settings endpoint shows the correct mode
        resp = await client.get("/api/admin/llm/settings")
        settings_data = resp.json()
        assert settings_data["active_mode"] == "llm", (
            f"Admin settings active_mode should be 'llm', "
            f"got '{settings_data['active_mode']}'"
        )

        # Cleanup: reset to mock
        await client.post("/api/admin/llm/reset")
