"""Schemas for the rewrite, transform and consistency-review endpoints."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.analyze import AnalysisResult


# --- Rewrite ---

class RewriteRequest(BaseModel):
    text: str
    analysis_result: AnalysisResult
    mode: Literal["preserve", "balanced", "public"] = "balanced"


class RewriteChange(BaseModel):
    original: str
    replacement: str
    reason: str


class RewriteQuality(BaseModel):
    semantic_preservation: float = Field(ge=0.0, le=1.0)
    stance_preservation: float = Field(ge=0.0, le=1.0)
    emotion_preservation: float = Field(ge=0.0, le=1.0)
    risk_reduction: float = Field(ge=0.0, le=1.0)
    naturalness: float = Field(ge=0.0, le=1.0)
    over_sanitization: float = Field(ge=0.0, le=1.0, default=0.0)


class RewriteResult(BaseModel):
    mode: Literal["preserve", "balanced", "public"]
    label: str
    text: str
    changes: list[RewriteChange]
    quality: RewriteQuality
    warnings: list[str] = []
    changed: bool = True


class RewriteAllResult(BaseModel):
    """Always returns exactly 3 rewrite results (one per mode)."""
    rewrites: list[RewriteResult]


# --- Transform ---

class TransformRequest(BaseModel):
    text: str
    tool: str
    span: str
    start: int
    end: int


class TransformResult(BaseModel):
    original_text: str
    transformed_text: str
    tool: str
    changes: list[RewriteChange]


# --- Consistency Review ---

class ConsistencyReviewRequest(BaseModel):
    """Input for the consistency review service."""
    original_text: str
    analysis_result: AnalysisResult
    rewrite_mode: Literal["preserve", "balanced", "public"]
    rewrite_text: str


class ConsistencyReviewResult(BaseModel):
    """Output of the consistency review service."""
    semantic_preservation: float = Field(ge=0.0, le=1.0)
    stance_preservation: float = Field(ge=0.0, le=1.0)
    emotion_preservation: float = Field(ge=0.0, le=1.0)
    risk_reduction: float = Field(ge=0.0, le=1.0)
    naturalness: float = Field(ge=0.0, le=1.0)
    over_sanitization: float = Field(ge=0.0, le=1.0)
    new_facts_added: bool = False
    missing_core_information: list[str] = []
    added_information: list[str] = []
    problems: list[str] = []
    review_completed: bool = True
