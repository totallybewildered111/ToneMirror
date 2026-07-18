"""LLM settings orchestration service.

Responsibilities:
- Merge default config, environment variables, and runtime config
- Return public configuration (never API key)
- Update configuration with hot-reload support
- Determine config source and whether restart is required
"""

from __future__ import annotations

import os
from typing import Any

from app.config import settings
from app.logging_config import get_logger
from app.schemas.llm_settings import (
    LLMSettingsPublic,
    LLMSettingsUpdate,
    SaveResult,
)
from app.services.runtime_config_service import (
    get_runtime_config_service,
    DEFAULT_CONFIG,
)
from app.services.secret_storage_service import get_secret_service

logger = get_logger(__name__)

# Track whether config has been modified at runtime
_runtime_config_applied: bool = False
_restart_required: bool = False


def _determine_config_source() -> str:
    """Determine where the current config comes from."""
    rc = get_runtime_config_service()
    if rc.exists():
        return "runtime_file"
    # Check if any LLM env vars are set
    env_keys = [
        "APP_MODE", "LLM_BASE_URL", "LLM_API_KEY", "LLM_MODEL",
    ]
    for key in env_keys:
        if os.environ.get(key):
            return "environment"
    return "default"


def get_public_settings() -> LLMSettingsPublic:
    """Build the public-facing settings snapshot."""
    from app.services.effective_config_service import effective_config_provider
    effective = effective_config_provider.snapshot()
    secret = get_secret_service()
    api_key_configured = bool(effective.api_key)

    # Determine effective values considering runtime overrides
    rc = get_runtime_config_service()
    runtime = rc.read()

    # Effective values
    mode = effective.configured_mode
    active = effective.active_mode
    provider = effective.provider
    base_url = effective.base_url
    model = effective.model
    api_style = effective.api_style
    timeout = effective.timeout_seconds
    max_retries = effective.max_retries
    temperature = effective.temperature
    max_tokens = effective.max_output_tokens

    # Override with runtime config if available and allowed
    config_source = effective.config_source

    warnings: list[str] = []
    if active == "fallback":
        warnings.append("\u771f\u5b9e\u6a21\u578b\u6682\u65f6\u4e0d\u53ef\u7528\uff0c\u7cfb\u7edf\u5f53\u524d\u4f7f\u7528\u964d\u7ea7\u5206\u6790\u6a21\u5f0f\u3002")
    if not api_key_configured and mode != "mock":
        warnings.append("API Key \u672a\u914d\u7f6e\uff0c\u5f53\u524d\u6a21\u5f0f\u53ef\u80fd\u65e0\u6cd5\u6b63\u5e38\u5de5\u4f5c\u3002")

    return LLMSettingsPublic(
        configured_mode=mode,  # type: ignore[arg-type]
        active_mode=active,  # type: ignore[arg-type]
        provider=provider,
        base_url=base_url,
        api_key_configured=api_key_configured,
        model=model,
        api_style=api_style,  # type: ignore[arg-type]
        timeout_seconds=timeout,
        max_retries=max_retries,
        temperature=temperature,
        max_output_tokens=max_tokens,
        rewrite_parallel=effective.rewrite_parallel,
        consistency_review_enabled=effective.consistency_review_enabled,
        json_repair_enabled=effective.json_repair_enabled,
        fallback_enabled=effective.fallback_enabled,
        fallback_mode=effective.fallback_mode,
        config_source=config_source,  # type: ignore[arg-type]
        restart_required=_restart_required,
        warnings=warnings,
    )


async def update_settings(update: LLMSettingsUpdate) -> SaveResult:
    """Apply settings update with hot-reload where possible."""
    global _runtime_config_applied, _restart_required

    warnings: list[str] = []

    if not settings.ALLOW_RUNTIME_LLM_CONFIG:
        return SaveResult(
            saved=False,
            applied=False,
            restart_required=False,
            message="\u8fd0\u884c\u65f6\u914d\u7f6e\u5df2\u88ab\u7981\u7528 (ALLOW_RUNTIME_LLM_CONFIG=false)\u3002",
            warnings=warnings,
        )

    # Handle API key
    secret = get_secret_service()
    if update.clear_api_key:
        secret.clear_api_key()
        logger.info("API key cleared by user request")
    elif update.api_key:
        secret.save_api_key(update.api_key)
        logger.info("API key updated")

    # Save non-secret config to runtime file
    runtime_data = {
        "mode": update.mode,
        "provider": update.provider,
        "base_url": update.base_url,
        "model": update.model,
        "api_style": update.api_style,
        "timeout_seconds": update.timeout_seconds,
        "max_retries": update.max_retries,
        "temperature": update.temperature,
        "max_output_tokens": update.max_output_tokens,
        "rewrite_parallel": update.rewrite_parallel,
        "consistency_review_enabled": update.consistency_review_enabled,
        "json_repair_enabled": update.json_repair_enabled,
        "fallback_enabled": update.fallback_enabled,
        "fallback_mode": update.fallback_mode,
    }

    rc = get_runtime_config_service()
    try:
        rc.write(runtime_data)
    except OSError as exc:
        return SaveResult(
            saved=False,
            applied=False,
            restart_required=False,
            message=f"\u914d\u7f6e\u4fdd\u5b58\u5931\u8d25: {exc}",
            warnings=warnings,
        )

    # Attempt hot-reload via client manager
    hot_reload_ok = False
    try:
        from app.services.llm_client_manager import reload_client
        await reload_client()
        hot_reload_ok = True
    except Exception as exc:
        logger.warning("Hot-reload failed: %s", exc)
        _restart_required = True
        warnings.append(f"\u70ed\u52a0\u8f7d\u5931\u8d25: {exc}\uff0c\u90e8\u5206\u8bbe\u7f6e\u5c06\u5728\u91cd\u542f\u540e\u751f\u6548\u3002")

    _runtime_config_applied = True

    from app.services.effective_config_service import effective_config_provider
    effective = await effective_config_provider.get()
    effective_mode = effective.active_mode
    actual_mode = effective.active_mode
    pipeline_ready = effective.business_pipeline_ready and actual_mode == update.mode

    if effective_mode == "mock":
        message = "\u914d\u7f6e\u5df2\u4fdd\u5b58\u5e76\u7acb\u5373\u751f\u6548\u3002\u5f53\u524d\u4e3a\u6f14\u793a\u6a21\u5f0f\u3002"
    elif hot_reload_ok and pipeline_ready:
        message = "\u914d\u7f6e\u5df2\u4fdd\u5b58\uff0c\u5206\u6790\u4e1a\u52a1\u94fe\u5df2\u5207\u6362\u5230\u771f\u5b9e\u6a21\u578b\u3002"
    elif hot_reload_ok and not pipeline_ready:
        message = "\u914d\u7f6e\u5df2\u4fdd\u5b58\uff0c\u4f46\u5206\u6790\u4e1a\u52a1\u94fe\u5c1a\u672a\u5b8c\u5168\u5207\u6362\u3002"
        _restart_required = True
        warnings.append(
            f"\u914d\u7f6e\u5df2\u4fdd\u5b58\uff0c\u4f46\u5b9e\u9645\u8fd0\u884c\u6a21\u5f0f\u4ecd\u4e3a {actual_mode}\uff0c"
            "\u53ef\u80fd\u9700\u8981\u91cd\u542f\u540e\u7aef\u3002"
        )
    else:
        message = "\u914d\u7f6e\u5df2\u4fdd\u5b58\uff0c\u90e8\u5206\u8bbe\u7f6e\u5c06\u5728\u540e\u7aef\u91cd\u542f\u540e\u751f\u6548\u3002"

    return SaveResult(
        saved=True,
        applied=hot_reload_ok and pipeline_ready,
        restart_required=not (hot_reload_ok and pipeline_ready),
        message=message,
        warnings=warnings,
        client_reloaded=hot_reload_ok,
        business_pipeline_ready=pipeline_ready,
        configured_mode=update.mode,
        active_mode=actual_mode,
    )


async def reset_settings() -> SaveResult:
    """Reset all runtime settings to defaults."""
    global _runtime_config_applied, _restart_required

    rc = get_runtime_config_service()
    rc.reset_to_default()

    secret = get_secret_service()
    secret.clear_api_key()

    # Try hot-reload
    try:
        from app.services.llm_client_manager import reload_client
        await reload_client()
    except Exception:
        pass

    _runtime_config_applied = False
    _restart_required = False

    return SaveResult(
        saved=True,
        applied=True,
        restart_required=False,
        message="\u914d\u7f6e\u5df2\u6062\u590d\u4e3a\u9ed8\u8ba4\u503c\u3002",
        warnings=[],
    )


def get_effective_config() -> dict[str, Any]:
    """Return the effective configuration dict for internal use.

    This merges env vars + runtime config and is used by the client manager.
    """
    secret = get_secret_service()
    rc = get_runtime_config_service()
    runtime = rc.read() if settings.ALLOW_RUNTIME_LLM_CONFIG else None

    # Start with env-based config
    config: dict[str, Any] = {
        "mode": settings.APP_MODE,
        "base_url": settings.LLM_BASE_URL or "",
        "api_key": settings.LLM_API_KEY or "",
        "model": settings.LLM_MODEL or "",
        "api_style": settings.LLM_API_STYLE,
        "timeout_seconds": settings.LLM_TIMEOUT_SECONDS,
        "max_retries": settings.LLM_MAX_RETRIES,
        "temperature": settings.LLM_TEMPERATURE,
        "max_output_tokens": settings.LLM_MAX_OUTPUT_TOKENS,
    }

    # Override with runtime config
    if runtime:
        for key in ["mode", "base_url", "model", "api_style",
                     "timeout_seconds", "max_retries", "temperature", "max_output_tokens"]:
            if key in runtime and runtime[key]:
                config[key] = runtime[key]

    # Override API key from encrypted storage
    stored_key = secret.load_api_key()
    if stored_key:
        config["api_key"] = stored_key

    return config
