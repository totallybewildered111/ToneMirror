"""Health check endpoint with enhanced mode/configuration info."""

from fastapi import APIRouter

from app.config import settings

router = APIRouter()


@router.get("/health")
async def health_check() -> dict:
    """Return service health status with mode and configuration info.

    Never exposes API keys or full base URLs.
    Uses dynamic mode resolution (not frozen startup values).
    """
    from app.services.effective_config_service import effective_config_provider
    effective = await effective_config_provider.get()

    result: dict = {
        "status": "ok",
        "configured_mode": effective.configured_mode,
        "active_mode": effective.active_mode,
        "llm_configured": bool(effective.base_url and effective.model and effective.api_key),
        "business_pipeline_ready": effective.business_pipeline_ready,
        "model": effective.model,
        "api_style": effective.api_style,
        "version": settings.APP_VERSION,
    }

    # Add provider info if available
    if effective.provider:
        result["provider"] = effective.provider

    # Add config source
    result["config_source"] = effective.config_source

    # Add connection test info if diagnostics available
    try:
        from app.services.llm_diagnostics_service import get_stats
        stats = get_stats()
        result["last_connection_test"] = {
            "success": stats.get("last_success_at") is not None,
            "checked_at": stats.get("last_success_at"),
        }
    except Exception:
        pass

    return result
