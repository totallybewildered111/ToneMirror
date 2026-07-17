"""Schemas for the analysis endpoint."""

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


# --- Response Sub-models ---

class EmotionResult(BaseModel):
    primary: str
    secondary: str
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
    start: int
    end: int
    severity: int = Field(ge=1, le=5)
    confidence: float = Field(ge=0.0, le=1.0)
    explanation: str
    possible_effect: str
    recommended_tools: list[str]


class AudienceReaction(BaseModel):
    audience: str
    reaction: str
    likelihood: str  # "high" | "medium" | "low"


class RecommendedTool(BaseModel):
    tool: str
    label: str
    description: str


# --- Full Analysis Result ---

class AnalysisResult(BaseModel):
    analysis_id: str
    risk_level: str  # "low" | "moderate" | "high" | "critical"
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
