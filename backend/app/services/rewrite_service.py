"""Rewrite service: orchestrates mock/LLM rewrite generation."""

from app.config import settings
from app.logging_config import get_logger
from app.schemas.analyze import AnalysisResult
from app.schemas.rewrite import RewriteAllResult, RewriteResult

logger = get_logger(__name__)


async def rewrite_all(text: str, analysis: AnalysisResult) -> RewriteAllResult:
    """Generate rewrites for all three modes at once."""
    modes = ["preserve", "balanced", "public"]
    results: list[RewriteResult] = []

    for mode in modes:
        result = await rewrite(text, analysis, mode)
        results.append(result)

    return RewriteAllResult(rewrites=results)


async def rewrite(text: str, analysis: AnalysisResult, mode: str) -> RewriteResult:
    """Generate a single rewrite in the given mode."""
    if settings.APP_MODE == "mock":
        from app.services.mock_service import mock_rewrite

        return mock_rewrite(text=text, analysis=analysis, mode=mode)
    else:
        from app.services.llm_service import rewrite_with_llm

        return await rewrite_with_llm(text=text, analysis=analysis, mode=mode)
