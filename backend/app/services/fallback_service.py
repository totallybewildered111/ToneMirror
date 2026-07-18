"""Fallback service: handles LLM failures gracefully.

Responsibilities:
    - Detect when LLM calls fail
    - Provide mock or rule-based fallback results
    - Add appropriate warnings to fallback results
    - Preserve partial results (e.g. analysis succeeded but rewrite failed)
"""

from __future__ import annotations

import uuid

from app.config import settings
from app.logging_config import get_logger
from app.schemas.analyze import (
    AnalysisResult,
    EmotionResult,
    RiskItem,
    TendencyResult,
)
from app.schemas.rewrite import (
    RewriteChange,
    RewriteQuality,
    RewriteResult,
)

logger = get_logger(__name__)


def _resolve_active_mode() -> str:
    """Resolve the actual active mode at request time (NOT startup time).

    Priority:
    1. Runtime config file (runtime_llm_config.json) if ALLOW_RUNTIME_LLM_CONFIG
    2. Environment variable APP_MODE
    3. Default "mock"

    If the resolved mode requires LLM but no client/key is available,
    returns "fallback" instead.
    """
    from app.services.effective_config_service import effective_config_provider
    return effective_config_provider.snapshot().active_mode


def _legacy_resolve_active_mode() -> str:
    """Deprecated implementation retained temporarily for reference."""
    from app.config import settings

    # 1. Determine configured mode
    mode = settings.APP_MODE

    if settings.ALLOW_RUNTIME_LLM_CONFIG:
        try:
            from app.services.runtime_config_service import get_runtime_config_service
            rc = get_runtime_config_service()
            data = rc.read()
            if data and "mode" in data:
                mode = data["mode"]
        except Exception:
            pass

    # 2. Mock mode needs no further checks
    if mode == "mock":
        return "mock"

    # 3. For llm/hybrid, check if LLM is actually available
    #    a) Check client manager for active client
    try:
        from app.services.llm_client_manager import _current_client
        if _current_client is not None:
            return mode
    except ImportError:
        pass

    #    b) Check if we can construct a client (has URL + model + key)
    base_url = settings.LLM_BASE_URL or ""
    model = settings.LLM_MODEL or ""
    has_key = bool(settings.LLM_API_KEY)

    if settings.ALLOW_RUNTIME_LLM_CONFIG:
        try:
            from app.services.runtime_config_service import get_runtime_config_service
            data = get_runtime_config_service().read()
            if data:
                base_url = data.get("base_url", "") or base_url
                model = data.get("model", "") or model
        except Exception:
            pass

        try:
            from app.services.secret_storage_service import get_secret_service
            if get_secret_service().has_api_key():
                has_key = True
        except Exception:
            pass

    if base_url and model and has_key:
        return mode

    # LLM not fully available — fallback or error
    if settings.LLM_ENABLE_FALLBACK:
        return "fallback"
    return mode  # Will fail when actually called, which is correct


def should_use_llm() -> bool:
    """Determine if LLM should be called based on CURRENT config (not startup).

    Returns False when:
    - Active mode is "mock"
    - Active mode is "fallback" (LLM not configured)
    - No active client and no way to create one
    """
    mode = _resolve_active_mode()
    return mode in ("llm", "hybrid")


def get_source_mode() -> str:
    """Return the source_mode string for analysis results."""
    mode = _resolve_active_mode()
    if mode == "fallback":
        return "fallback"
    if mode in ("llm", "hybrid"):
        return mode
    return "mock"


def add_fallback_warning(result: AnalysisResult, reason: str) -> AnalysisResult:
    """Add a warning message to an analysis result."""
    warnings = list(result.warnings) if result.warnings else []
    warnings.append(reason)
    return result.model_copy(update={"warnings": warnings, "source_mode": "fallback"})


def fallback_analysis(
    text: str,
    scene: str,
    audience: str,
    relationship: str,
    *,
    reason: str = "LLM 调用失败，使用降级分析结果",
) -> AnalysisResult:
    """Generate a fallback analysis result using mock service.

    Always adds a warning explaining the fallback.
    """
    from app.services.mock_service import mock_analyze

    logger.warning("Using fallback analysis: %s", reason)

    result = mock_analyze(text, scene, audience, relationship)
    return add_fallback_warning(result, reason)


def fallback_rewrite(
    text: str,
    analysis: AnalysisResult,
    mode: str,
    *,
    reason: str = "LLM 改写失败，使用降级结果",
) -> RewriteResult:
    """Generate a fallback rewrite using mock service."""
    from app.services.mock_service import mock_rewrite

    logger.warning("Using fallback rewrite (mode=%s): %s", mode, reason)

    result = mock_rewrite(text, analysis, mode)
    warnings = list(result.warnings)
    warnings.append(reason)
    return result.model_copy(update={"warnings": warnings})


def make_empty_rewrite(mode: str, reason: str) -> RewriteResult:
    """Create a minimal rewrite result when all else fails.

    This is the last resort: returns the original text unchanged
    with a warning explaining why no rewrite was possible.
    """
    mode_labels = {
        "preserve": "保留改写",
        "balanced": "平衡改写",
        "public": "公开发布改写",
    }
    return RewriteResult(
        mode=mode,
        label=mode_labels.get(mode, mode),
        text="[改写服务暂不可用]",
        changes=[],
        quality=RewriteQuality(
            semantic_preservation=0.0,
            stance_preservation=0.0,
            emotion_preservation=0.0,
            risk_reduction=0.0,
            naturalness=0.0,
            over_sanitization=0.0,
        ),
        warnings=[reason],
    )
