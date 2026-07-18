"""LLM client manager with hot-reload support.

Replaces the simple singleton in llm_client.py with a manager that:
- Supports configuration hot-reload without server restart
- Maintains a single active client (not per-request)
- Properly closes old clients when config changes
- Handles concurrent access safely
- Creates temporary clients for connection testing
"""

from __future__ import annotations

import asyncio
from typing import Any

import httpx

from app.exceptions import LLMConfigurationError
from app.logging_config import get_logger
from app.services.llm_client import LLMClient

logger = get_logger(__name__)

_lock = asyncio.Lock()
_current_client: LLMClient | None = None
_client_config_hash: str = ""


def _config_hash(config: dict[str, Any]) -> str:
    """Create a simple hash of connection-relevant config fields."""
    parts = [
        str(config.get("base_url", "")),
        str(config.get("model", "")),
        str(config.get("api_style", "")),
        str(config.get("timeout_seconds", "")),
        str(config.get("max_retries", "")),
        str(config.get("max_output_tokens", "")),
        # Don't include api_key in hash for logging, but use it for comparison
        str(hash(config.get("api_key", ""))),
    ]
    return "|".join(parts)


async def get_client() -> LLMClient:
    """Return the current active LLM client, creating one if needed.

    Raises LLMConfigurationError if LLM is not configured.
    """
    global _current_client, _client_config_hash

    async with _lock:
        if _current_client is not None:
            return _current_client

        from app.services.effective_config_service import effective_config_provider
        effective = await effective_config_provider.get()
        config = {
            "base_url": effective.base_url,
            "api_key": effective.api_key,
            "model": effective.model,
            "api_style": effective.api_style,
            "timeout_seconds": effective.timeout_seconds,
            "max_retries": effective.max_retries,
            "max_output_tokens": effective.max_output_tokens,
        }

        if not config.get("base_url") or not config.get("model"):
            raise LLMConfigurationError(
                "LLM not configured: base_url and model are required."
            )

        api_key = config.get("api_key", "")
        if not api_key:
            # Check if provider allows no key (e.g., Ollama)
            if config.get("base_url", "").startswith("http://localhost"):
                api_key = "ollama"  # Placeholder for local services
            else:
                raise LLMConfigurationError(
                    "API key is required for non-local LLM endpoints."
                )

        _current_client = LLMClient(
            base_url=config["base_url"],
            api_key=api_key,
            model=config["model"],
            api_style=config.get("api_style", "chat_completions"),
            timeout=config.get("timeout_seconds", 60),
            max_retries=config.get("max_retries", 2),
            max_output_tokens=config.get("max_output_tokens", 4000),
        )
        _client_config_hash = _config_hash(config)
        logger.info(
            "LLMClientManager: created client (model=%s, api_style=%s)",
            config.get("model"),
            config.get("api_style"),
        )
        return _current_client


async def reload_client() -> None:
    """Reload the client with updated configuration.

    Closes the old client and creates a new one.
    In-flight requests on the old client will complete normally.
    """
    global _current_client, _client_config_hash

    async with _lock:
        old_client = _current_client
        _current_client = None

        # Close old client
        if old_client is not None:
            try:
                await old_client.close()
                logger.info("LLMClientManager: old client closed")
            except Exception as exc:
                logger.warning("Error closing old client: %s", exc)

        from app.services.effective_config_service import effective_config_provider
        effective = await effective_config_provider.reload()
        if effective.configured_mode != "mock" and effective.business_pipeline_ready:
            _current_client = LLMClient(
                base_url=effective.base_url,
                api_key=effective.api_key,
                model=effective.model,
                api_style=effective.api_style,
                timeout=effective.timeout_seconds,
                max_retries=effective.max_retries,
                max_output_tokens=effective.max_output_tokens,
            )
            _client_config_hash = _config_hash(effective.model_dump())
            logger.info("LLMClientManager: client hot-reloaded (model=%s)", effective.model)
        else:
            logger.info("LLMClientManager: no real client active (mode=%s)", effective.active_mode)


async def close_client() -> None:
    """Close the current client (called on app shutdown)."""
    global _current_client

    async with _lock:
        if _current_client is not None:
            try:
                await _current_client.close()
            except Exception:
                pass
            _current_client = None
            logger.info("LLMClientManager: client closed on shutdown")


def create_temp_client(
    base_url: str,
    api_key: str,
    model: str,
    *,
    api_style: str = "chat_completions",
    timeout: int = 30,
) -> LLMClient:
    """Create a temporary client for connection testing.

    Caller is responsible for closing this client.
    """
    return LLMClient(
        base_url=base_url,
        api_key=api_key,
        model=model,
        api_style=api_style,
        timeout=timeout,
        max_retries=0,  # No retries for testing
        max_output_tokens=50,  # Minimal output
    )
