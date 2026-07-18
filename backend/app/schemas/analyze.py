"""Schemas for the analysis endpoint."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

from app.schemas.common import Audience, Relationship, Scene


# --- Request ---

class AnalysisRequest(BaseModel):
    text: str = Field(min_length=2, max_length=3000)
    scene: Scene = Scene.general
    audience: Audience = Audience.unknown
    relationship: Relationship = Relationship.unknown
    preserve_emotion: bool = True
    preserve_style: bool = True
    include_rewrites: bool = True


# --- Response Sub-models ---

class EmotionResult(BaseModel):
    primary: str
    secondary: str | None = None
    intensity: int = Field(ge=1, le=5)
    tone: str


class TendencyResult(BaseModel):
    fact_inference: int = Field(ge=0, le=100)
    behavior_personality: int = Field(ge=0, le=100)
    individual_group: int = Field(ge=0, le=100)
    cooperation_conflict: int = Field(ge=0, le=100)
    specific_abstract: int = Field(ge=0, le=100)
    solution_venting: int = Field(ge=0, le=100)
    open_judgment: int = Field(ge=0, le=100)


class RiskItem(BaseModel):
    id: str
    type: str
    label: str
    span: str
    start: int = Field(ge=0)
    end: int = Field(ge=0)
    severity: int = Field(ge=1, le=5)
    confidence: float = Field(ge=0.0, le=1.0)
    explanation: str
    possible_effect: str
    recommended_tools: list[str]
    source: Literal["rule", "llm", "both"] = "llm"


class AudienceReaction(BaseModel):
    audience: str
    reaction: str
    likelihood: Literal["low", "medium", "high"] = "medium"


class RecommendedTool(BaseModel):
    tool: str
    label: str
    description: str


class ExecutionMetadata(BaseModel):
    request_id: str = ""
    configured_mode: str = "mock"
    active_mode: str = "mock"
    source_mode: str = "mock"
    model: str | None = None
    fallback_used: bool = False
    fallback_reason: str | None = None
    llm_calls: dict[str, int] = Field(default_factory=dict)
    duration_ms: int = 0


class SpeechActAnalysis(BaseModel):
    primary_type: str = "unknown"
    secondary_types: list[str] = Field(default_factory=list)
    confidence: float | None = None
    is_quote: bool = False
    is_critical_quote: bool = False
    is_satire: bool | None = None
    is_reporting: bool = False
    is_direct_endorsement: bool | None = None
    explanation: str = ""


class MentionUseAnalysis(BaseModel):
    mode: str = "uncertain"
    confidence: float | None = None
    explanation: str = ""


class EntityStanceItem(BaseModel):
    entity: str
    entity_type: str
    span: str
    start: int
    end: int
    stance: Literal["positive", "negative", "neutral", "mixed", "uncertain"]
    relation: str
    confidence: float | None = None
    explanation: str


class PragmaticAnalysis(BaseModel):
    risk_level: str = "unknown"
    score: int | None = None
    summary: str = ""
    items: list[RiskItem] = Field(default_factory=list)


class HarmfulContentItem(BaseModel):
    type: str
    label: str
    span: str
    start: int
    end: int
    severity: int = Field(ge=1, le=5)
    confidence: float | None = None
    explanation: str
    contextual_dependency: str
    likely_interpretation: str


class HarmfulContentAnalysis(BaseModel):
    risk_level: str = "unknown"
    score: int | None = None
    summary: str = ""
    items: list[HarmfulContentItem] = Field(default_factory=list)


class ClaimItem(BaseModel):
    claim: str
    claim_type: str
    verifiability: str
    requires_external_verification: bool
    confidence: float | None = None


class FactCheckStatus(BaseModel):
    status: str = "not_applicable"
    evidence_summary: str | None = None
    sources: list[dict] = Field(default_factory=list)
    checked_at: str | None = None
    may_be_outdated: bool = False
    uncertainty: str | None = None


class FactualityAnalysis(BaseModel):
    contains_verifiable_claims: bool = False
    claims: list[ClaimItem] = Field(default_factory=list)
    fact_check_required: bool = False
    fact_check: FactCheckStatus = Field(default_factory=FactCheckStatus)
    summary: str = ""


class DistributionAnalysis(BaseModel):
    private_chat_risk: int = 0
    workplace_risk: int = 0
    public_post_risk: int = 0
    screenshot_risk: int = 0
    platform_moderation_risk: int = 0
    reputation_risk: int = 0
    summary: str = ""
    conflict_path: list[str] = Field(default_factory=list)


class AnalysisReliability(BaseModel):
    level: Literal["low", "medium", "high", "demo", "unknown"] = "unknown"
    context_sufficiency: Literal["low", "medium", "high", "unknown"] = "unknown"
    note: str = ""


# --- Full Analysis Result ---

class AnalysisResult(BaseModel):
    analysis_id: str
    source_mode: Literal["mock", "llm", "hybrid", "fallback"] = "mock"
    risk_level: Literal["low", "moderate", "high", "critical"] = "low"
    risk_score: int = Field(ge=0, le=100)
    confidence: float = Field(ge=0.0, le=1.0)
    summary: str
    core_intent: str
    core_facts: list[str]
    user_position: str
    emotion: EmotionResult
    tendencies: TendencyResult
    risk_items: list[RiskItem]
    audience_reactions: list[AudienceReaction]
    conflict_path: list[str]
    recommended_tools: list[RecommendedTool]
    warnings: list[str] = Field(default_factory=list)
    execution: ExecutionMetadata = Field(default_factory=ExecutionMetadata)
    speech_act: SpeechActAnalysis = Field(default_factory=SpeechActAnalysis)
    mention_use: MentionUseAnalysis = Field(default_factory=MentionUseAnalysis)
    entities: list[EntityStanceItem] = Field(default_factory=list)
    pragmatic_analysis: PragmaticAnalysis = Field(default_factory=PragmaticAnalysis)
    harmful_content_analysis: HarmfulContentAnalysis = Field(default_factory=HarmfulContentAnalysis)
    factuality_analysis: FactualityAnalysis = Field(default_factory=FactualityAnalysis)
    distribution_analysis: DistributionAnalysis = Field(default_factory=DistributionAnalysis)
    analysis_reliability: AnalysisReliability = Field(default_factory=AnalysisReliability)
    overall_summary: str = ""
    uncertainty_notes: list[str] = Field(default_factory=list)
