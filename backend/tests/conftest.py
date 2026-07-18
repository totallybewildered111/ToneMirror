"""Test fixtures for ToneMirror backend."""

import os

# Must be set before any app imports
os.environ["APP_MODE"] = "mock"
os.environ["LLM_API_KEY"] = ""
os.environ["LLM_BASE_URL"] = ""
os.environ["LLM_MODEL"] = ""
os.environ["LLM_ADMIN_LOCAL_ONLY"] = "false"
os.environ["LLM_ADMIN_TOKEN"] = ""

import pytest
import pytest_asyncio
import httpx


@pytest.fixture(autouse=True)
def _isolated_runtime_state(tmp_path):
    """Route every test to temporary config/secret files.

    Tests must never read, overwrite, reset, or delete the developer's real
    ``backend/data`` runtime configuration.
    """
    from app.services import runtime_config_service as rc_mod
    from app.services import secret_storage_service as ss_mod
    from app.services import llm_client_manager as cm_mod
    from app.services.runtime_config_service import RuntimeConfigService
    from app.services.secret_storage_service import SecretStorageService

    old_rc = rc_mod._runtime_config_service
    old_ss = ss_mod._secret_service
    old_client = cm_mod._current_client

    rc_mod._runtime_config_service = RuntimeConfigService(
        config_path=tmp_path / "runtime_llm_config.json"
    )
    ss_mod._secret_service = SecretStorageService(
        secret_path=tmp_path / "runtime_llm_secret.bin",
        key_path=tmp_path / ".secret_key",
    )
    cm_mod._current_client = None

    yield

    rc_mod._runtime_config_service = old_rc
    ss_mod._secret_service = old_ss
    cm_mod._current_client = old_client


@pytest_asyncio.fixture
async def client():
    """Provide an async test client for the FastAPI app."""
    from app.main import app

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
