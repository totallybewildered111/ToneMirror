"""Rewrite service: orchestrates mock/LLM rewrite generation with consistency review.

Flow:
1. Generate 3 rewrites (parallel in LLM mode, sequential in mock)
2. For each successful rewrite: run consistency review
3. If review finds critical issues: regenerate ONCE
4. Apply review scores to rewrite quality
5. Fall back to mock for any failed modes
"""

from __future__ import annotations

import asyncio

from app.config import settings
from app.exceptions import LLMError
from app.logging_config import get_logger
from app.schemas.analyze import AnalysisResult
from app.schemas.rewrite import RewriteAllResult, RewriteResult
from app.services import fallback_service
from app.services.consistency_review_service import (
    apply_review_to_rewrite,
    needs_regeneration,
    review_rewrite,
)

logger = get_logger(__name__)


async def rewrite_all(
    text: str, analysis: AnalysisResult, mode: str | None = None
) -> RewriteAllResult:
    """Generate rewrites for all three modes at once.

    In mock mode: sequential via mock_service.
    In LLM mode: parallel via asyncio.gather with per-mode fallback,
                 followed by consistency review on each successful result.
    """
    modes = ["preserve", "balanced", "public"]
    use_llm = fallback_service.should_use_llm()
    from app.services.effective_config_service import effective_config_provider
    effective = await effective_config_provider.get()

    if not use_llm:
        results = [_mock_rewrite(text, analysis, m) for m in modes]
        return RewriteAllResult(rewrites=[_normalize_unchanged(text, r) for r in results])

    # LLM mode: generate all 3
    if effective.rewrite_parallel:
        from app.services.llm_rewrite_service import rewrite_all_parallel
        gathered = await rewrite_all_parallel(text, analysis)
    else:
        from app.services.llm_rewrite_service import rewrite_all_sequential
        gathered = await rewrite_all_sequential(text, analysis)

    async def process_result(m: str, res) -> RewriteResult:
        if isinstance(res, BaseException):
            logger.warning("LLM rewrite failed for mode=%s: %s", m, res)
            return fallback_service.fallback_rewrite(
                text, analysis, m,
                reason=f"LLM 改写失败（{type(res).__name__}），使用降级结果",
            )
        return await _review_and_maybe_regen(text, analysis, res)

    # Review the three successful rewrites concurrently.  Sequential review
    # made one frontend request exceed its timeout even when every call worked.
    results = list(await asyncio.gather(*[
        process_result(m, res) for m, res in zip(modes, gathered)
    ]))

    return RewriteAllResult(rewrites=[_normalize_unchanged(text, r) for r in results])


async def rewrite_one(
    text: str, analysis: AnalysisResult, mode: str
) -> RewriteResult:
    """Generate a single rewrite in the given mode."""
    use_llm = fallback_service.should_use_llm()

    if not use_llm:
        return _normalize_unchanged(text, _mock_rewrite(text, analysis, mode))

    try:
        from app.services.llm_rewrite_service import rewrite_one as llm_rewrite_one
        result = await llm_rewrite_one(text, analysis, mode)
        return _normalize_unchanged(text, await _review_and_maybe_regen(text, analysis, result))
    except LLMError as exc:
        logger.warning("LLM rewrite_one failed (mode=%s): %s", mode, exc)
        return fallback_service.fallback_rewrite(
            text, analysis, mode,
            reason=f"LLM 改写失败（{type(exc).__name__}），使用降级结果",
        )


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

async def _review_and_maybe_regen(
    text: str,
    analysis: AnalysisResult,
    rewrite: RewriteResult,
) -> RewriteResult:
    """Run consistency review, regenerate once if critical issues found."""
    review = await review_rewrite(text, analysis, rewrite)

    if needs_regeneration(review):
        logger.info(
            "Consistency review triggered regeneration for mode=%s "
            "(semantic=%.2f, stance=%.2f, over_san=%.2f, new_facts=%s)",
            rewrite.mode,
            review.semantic_preservation,
            review.stance_preservation,
            review.over_sanitization,
            review.new_facts_added,
        )
        # Regenerate once
        try:
            from app.services.llm_rewrite_service import rewrite_one as llm_rewrite_one
            new_rewrite = await llm_rewrite_one(text, analysis, rewrite.mode)
            # Review the new version too
            new_review = await review_rewrite(text, analysis, new_rewrite)
            # Use the better version
            if _is_better_review(new_review, review):
                return apply_review_to_rewrite(new_rewrite, new_review)
            else:
                # Original was better; return it with warnings
                warnings = list(rewrite.warnings)
                warnings.append("重新生成后质量未提升，保留初版结果")
                return apply_review_to_rewrite(
                    rewrite.model_copy(update={"warnings": warnings}),
                    review,
                )
        except LLMError as exc:
            logger.warning("Regeneration failed: %s", exc)
            # Return original with review applied
            return apply_review_to_rewrite(rewrite, review)

    return apply_review_to_rewrite(rewrite, review)


def _is_better_review(a, b) -> bool:
    """Return True if review a is better than review b."""
    score_a = (
        a.semantic_preservation * 2
        + a.stance_preservation * 2
        + a.naturalness
        - a.over_sanitization
        + (0 if a.new_facts_added else 0.5)
    )
    score_b = (
        b.semantic_preservation * 2
        + b.stance_preservation * 2
        + b.naturalness
        - b.over_sanitization
        + (0 if b.new_facts_added else 0.5)
    )
    return score_a > score_b


def _mock_rewrite(text: str, analysis: AnalysisResult, mode: str) -> RewriteResult:
    """Generate a mock rewrite."""
    from app.services.mock_service import mock_rewrite
    return mock_rewrite(text=text, analysis=analysis, mode=mode)


def _normalize_unchanged(original: str, rewrite: RewriteResult) -> RewriteResult:
    """Unchanged text cannot claim risk reduction or fabricated quality loss."""
    if rewrite.text != original:
        return rewrite.model_copy(update={"changed": True})
    warnings = list(rewrite.warnings)
    note = "无需改写：文本未发生变化，风险降低记为 0。"
    if note not in warnings:
        warnings.append(note)
    quality = rewrite.quality.model_copy(update={
        "semantic_preservation": 1.0,
        "stance_preservation": 1.0,
        "emotion_preservation": 1.0,
        "risk_reduction": 0.0,
    })
    return rewrite.model_copy(update={
        "changed": False, "changes": [], "quality": quality, "warnings": warnings,
    })
