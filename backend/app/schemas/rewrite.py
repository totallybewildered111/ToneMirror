"""Schemas for the rewrite and transform endpoints."""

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


class RewriteResult(BaseModel):
    mode: str
    label: str
    text: str
    changes: list[RewriteChange]
    quality: RewriteQuality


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
