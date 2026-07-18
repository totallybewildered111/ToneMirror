"""Single source of truth for the effective LLM configuration."""

from __future__ import annotations

import asyncio
from typing import Any, Literal

from pydantic import BaseModel

from app.config import settings


class EffectiveLLMConfig(BaseModel):
    configured_mode: Literal["mock", "llm", "hybrid"]
    active_mode: Literal["mock", "llm", "hybrid", "fallback"]
    provider: str
    base_url: str
    api_key: str
    model: str
    api_style: Literal["chat_completions", "responses"]
    timeout_seconds: int
    max_retries: int
    temperature: float
    max_output_tokens: int
    rewrite_parallel: bool
    consistency_review_enabled: bool
    json_repair_enabled: bool
    fallback_enabled: bool
    fallback_mode: Literal["mock", "rule"]
    config_source: Literal["runtime_file", "environment", "default"]
    business_pipeline_ready: bool
    unavailable_reason: str | None = None


class EffectiveLLMConfigProvider:
    """Resolve runtime config > environment > defaults on every snapshot."""

    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._revision = 0

    def snapshot(self) -> EffectiveLLMConfig:
        from app.services.runtime_config_service import get_runtime_config_service
        from app.services.secret_storage_service import get_secret_service

        runtime = (
            get_runtime_config_service().read()
            if settings.ALLOW_RUNTIME_LLM_CONFIG
            else None
        )
        source: str = "runtime_file" if runtime else "environment"
        if not runtime and not any(
            (settings.LLM_BASE_URL, settings.LLM_API_KEY, settings.LLM_MODEL)
        ) and settings.APP_MODE == "mock":
            source = "default"

        def value(name: str, env_value: Any) -> Any:
            if runtime is not None and name in runtime:
                return runtime[name]
            return env_value

        mode = value("mode", settings.APP_MODE)
        base_url = (value("base_url", settings.LLM_BASE_URL or "") or "").rstrip("/")
        model = value("model", settings.LLM_MODEL or "") or ""
        stored_key = get_secret_service().load_api_key()
        api_key = stored_key or settings.LLM_API_KEY or ""
        local_without_key = base_url.startswith(("http://localhost", "http://127.0.0.1"))
        ready = bool(base_url and model and (api_key or local_without_key))
        active = mode if mode == "mock" or ready else "fallback"
        reason = None if active != "fallback" else "LLM_CONFIGURATION_INCOMPLETE"

        return EffectiveLLMConfig(
            configured_mode=mode,
            active_mode=active,
            provider=value("provider", settings.LLM_PROVIDER),
            base_url=base_url,
            api_key=api_key or ("ollama" if local_without_key else ""),
            model=model,
            api_style=value("api_style", settings.LLM_API_STYLE),
            timeout_seconds=value("timeout_seconds", settings.LLM_TIMEOUT_SECONDS),
            # More than one retry can block a single UI analysis for several
            # minutes.  The effective business limit is intentionally one.
            max_retries=min(int(value("max_retries", settings.LLM_MAX_RETRIES)), 1),
            temperature=value("temperature", settings.LLM_TEMPERATURE),
            max_output_tokens=value("max_output_tokens", settings.LLM_MAX_OUTPUT_TOKENS),
            rewrite_parallel=value("rewrite_parallel", settings.LLM_REWRITE_PARALLEL),
            consistency_review_enabled=value(
                "consistency_review_enabled", settings.LLM_ENABLE_CONSISTENCY_REVIEW
            ),
            json_repair_enabled=value("json_repair_enabled", settings.LLM_ENABLE_JSON_REPAIR),
            fallback_enabled=value("fallback_enabled", settings.LLM_ENABLE_FALLBACK),
            fallback_mode=value("fallback_mode", settings.LLM_FALLBACK_MODE),
            config_source=source,
            business_pipeline_ready=ready if mode != "mock" else True,
            unavailable_reason=reason,
        )

    async def get(self) -> EffectiveLLMConfig:
        return self.snapshot()

    async def reload(self) -> EffectiveLLMConfig:
        async with self._lock:
            self._revision += 1
            return self.snapshot()


effective_config_provider = EffectiveLLMConfigProvider()
