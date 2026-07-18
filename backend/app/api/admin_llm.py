"""Admin API for LLM management center.

All endpoints are under /api/admin/llm and are protected by:
- Local-only access (configurable)
- Optional admin token
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request

from app.schemas.llm_settings import (
    ConnectionTestRequest,
    ConnectionTestResult,
    LLMCallDiagnostic,
    LLMSettingsPublic,
    LLMSettingsUpdate,
    ModelListRequest,
    ModelListResult,
    PROVIDER_PRESETS,
    ProviderPreset,
    SaveResult,
)
from app.services import (
    llm_connection_test_service,
    llm_diagnostics_service,
    llm_model_service,
    llm_settings_service,
)

router = APIRouter(prefix="/admin/llm")


@router.get("/settings", response_model=LLMSettingsPublic)
async def get_settings() -> LLMSettingsPublic:
    """Get current public LLM settings (no API key)."""
    return llm_settings_service.get_public_settings()


@router.put("/settings", response_model=SaveResult)
async def update_settings(update: LLMSettingsUpdate) -> SaveResult:
    """Update LLM settings with hot-reload."""
    return await llm_settings_service.update_settings(update)


@router.post("/test-connection", response_model=ConnectionTestResult)
async def test_connection(req: ConnectionTestRequest) -> ConnectionTestResult:
    """Test LLM connection with temporary config."""
    result = await llm_connection_test_service.test_connection(req)
    # Record in diagnostics
    llm_diagnostics_service.record_call(
        operation="connection_test",
        model=req.model,
        api_style=req.api_style,
        success=result.success,
        latency_ms=result.latency_ms,
        error_type=result.error_code,
    )
    return result


@router.post("/test-pipeline")
async def test_pipeline() -> dict:
    """Exercise structured output, analysis schema, spans and rewrite."""
    from app.services.llm_pipeline_test_service import test_pipeline as run_test
    return await run_test()


@router.post("/models", response_model=ModelListResult)
async def list_models(req: ModelListRequest) -> ModelListResult:
    """Fetch available models from provider."""
    result = await llm_model_service.list_models(req)
    # Record in diagnostics
    llm_diagnostics_service.record_call(
        operation="model_listing",
        model="",
        api_style="",
        success=result.success,
        latency_ms=0,
    )
    return result


@router.delete("/api-key")
async def clear_api_key() -> dict:
    """Clear the stored API key."""
    from app.services.secret_storage_service import get_secret_service
    secret = get_secret_service()
    success = secret.clear_api_key()
    if success:
        return {"success": True, "message": "API Key 已清除。"}
    raise HTTPException(status_code=500, detail="API Key 清除失败。")


@router.get("/diagnostics", response_model=list[LLMCallDiagnostic])
async def get_diagnostics() -> list[LLMCallDiagnostic]:
    """Get recent call diagnostic records."""
    return llm_diagnostics_service.get_recent(20)


@router.delete("/diagnostics")
async def clear_diagnostics() -> dict:
    """Clear all diagnostic records."""
    llm_diagnostics_service.clear_all()
    return {"success": True, "message": "诊断记录已清空。"}


@router.post("/reset", response_model=SaveResult)
async def reset_settings() -> SaveResult:
    """Reset all settings to defaults."""
    return await llm_settings_service.reset_settings()


@router.get("/presets", response_model=dict[str, ProviderPreset])
async def get_presets() -> dict[str, ProviderPreset]:
    """Get provider presets for quick configuration."""
    return PROVIDER_PRESETS


@router.get("/stats")
async def get_stats() -> dict:
    """Get diagnostic statistics."""
    return llm_diagnostics_service.get_stats()
