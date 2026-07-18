"""Pydantic schemas for LLM management center."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, field_validator


class LLMSettingsPublic(BaseModel):
    """Public-facing LLM configuration (never includes API key)."""

    configured_mode: Literal["mock", "llm", "hybrid"]
    active_mode: Literal["mock", "llm", "hybrid", "fallback"]
    provider: str
    base_url: str
    api_key_configured: bool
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
    fallback_mode: str
    config_source: Literal["environment", "runtime_file", "default", "fallback"]
    restart_required: bool
    warnings: list[str]


class LLMSettingsUpdate(BaseModel):
    """Request body for updating LLM settings."""

    mode: Literal["mock", "llm", "hybrid"]
    provider: str = "custom"
    base_url: str = ""
    api_key: str | None = None
    clear_api_key: bool = False
    model: str = ""
    api_style: Literal["chat_completions", "responses"] = "chat_completions"
    timeout_seconds: int = Field(default=60, ge=5, le=300)
    max_retries: int = Field(default=2, ge=0, le=5)
    temperature: float = Field(default=0.2, ge=0.0, le=2.0)
    max_output_tokens: int = Field(default=4000, ge=256, le=32768)
    rewrite_parallel: bool = True
    consistency_review_enabled: bool = True
    json_repair_enabled: bool = True
    fallback_enabled: bool = True
    fallback_mode: str = "mock"

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, v: str) -> str:
        v = v.strip().rstrip("/")
        if not v:
            return v
        if not v.startswith(("http://", "https://")):
            raise ValueError("Base URL must start with http:// or https://")
        dangerous = ("javascript:", "file:", "ftp:", "gopher:", "data:")
        for proto in dangerous:
            if v.lower().startswith(proto):
                raise ValueError(f"Protocol '{proto}' is not allowed")
        if "@" in v.split("//", 1)[-1] if "//" in v else False:
            raise ValueError("URL must not contain embedded credentials")
        return v


class SaveResult(BaseModel):
    """Result of saving settings."""

    saved: bool
    applied: bool
    restart_required: bool
    message: str
    warnings: list[str] = []
    client_reloaded: bool = False
    business_pipeline_ready: bool = False
    configured_mode: str = "mock"
    active_mode: str = "mock"


class ConnectionTestRequest(BaseModel):
    """Request body for testing LLM connection."""

    provider: str = "custom"
    base_url: str
    api_key: str | None = None
    model: str
    api_style: Literal["chat_completions", "responses"] = "chat_completions"
    timeout_seconds: int = Field(default=30, ge=5, le=120)

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, v: str) -> str:
        v = v.strip().rstrip("/")
        if not v.startswith(("http://", "https://")):
            raise ValueError("Base URL must start with http:// or https://")
        return v


class ConnectionTestResult(BaseModel):
    """Result of a connection test."""

    success: bool
    stage: str  # validation|dns|connection|timeout|authentication|rate_limit|model_not_found|response_format|provider_error|unknown
    latency_ms: int
    http_status: int | None = None
    model: str = ""
    api_style: str = ""
    message: str
    error_code: str | None = None
    suggestions: list[str] = []
    warnings: list[str] = []


class ModelListRequest(BaseModel):
    """Request body for fetching model list."""

    base_url: str
    api_key: str | None = None
    provider: str = "custom"

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, v: str) -> str:
        v = v.strip().rstrip("/")
        if not v.startswith(("http://", "https://")):
            raise ValueError("Base URL must start with http:// or https://")
        return v


class ModelInfo(BaseModel):
    """A single model entry."""

    id: str
    label: str
    owned_by: str = ""
    recommended: bool = False


class ModelListResult(BaseModel):
    """Result of model listing."""

    success: bool
    models: list[ModelInfo] = []
    warnings: list[str] = []
    message: str = ""


class ModelCapabilities(BaseModel):
    """Model capability flags (auto-inferred + manual override)."""

    supports_json_object: bool = True
    supports_json_schema: bool = False
    supports_responses_api: bool = False
    supports_chat_completions: bool = True
    supports_parallel_requests: bool = True


class LLMCallDiagnostic(BaseModel):
    """A single call diagnostic record."""

    request_id: str
    operation: str  # analysis|rewrite_preserve|rewrite_balanced|rewrite_public|consistency_review|json_repair|connection_test|model_listing
    model: str
    api_style: str
    success: bool
    latency_ms: int
    retry_count: int
    error_type: str | None = None
    fallback_used: bool
    created_at: str  # ISO-8601


class ProviderPreset(BaseModel):
    """Provider preset for quick configuration."""

    label: str
    base_url: str
    api_style: str
    supports_model_listing: bool


# Provider presets — shared between frontend and backend
PROVIDER_PRESETS: dict[str, ProviderPreset] = {
    "custom": ProviderPreset(
        label="自定义 OpenAI 兼容接口",
        base_url="",
        api_style="chat_completions",
        supports_model_listing=True,
    ),
    "openai": ProviderPreset(
        label="OpenAI",
        base_url="https://api.openai.com/v1",
        api_style="responses",
        supports_model_listing=True,
    ),
    "deepseek": ProviderPreset(
        label="DeepSeek",
        base_url="https://api.deepseek.com",
        api_style="chat_completions",
        supports_model_listing=True,
    ),
    "siliconflow": ProviderPreset(
        label="SiliconFlow",
        base_url="https://api.siliconflow.cn/v1",
        api_style="chat_completions",
        supports_model_listing=True,
    ),
    "openrouter": ProviderPreset(
        label="OpenRouter",
        base_url="https://openrouter.ai/api/v1",
        api_style="chat_completions",
        supports_model_listing=True,
    ),
    "ollama": ProviderPreset(
        label="Ollama 本地服务",
        base_url="http://localhost:11434/v1",
        api_style="chat_completions",
        supports_model_listing=True,
    ),
}
