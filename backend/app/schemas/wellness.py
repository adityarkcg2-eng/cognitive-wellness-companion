from datetime import date, datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# ---------------------------------------------------------------------------
# Health & User Onboarding
# ---------------------------------------------------------------------------
class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    service: str
    version: str
    database: Literal["connected", "unavailable"]
    mock_auth: bool
    mock_llm: bool
    timestamp: datetime


class OnboardingRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=255)
    email: EmailStr | None = None
    consent_ref_id: str = Field(
        ...,
        min_length=4,
        max_length=128,
        description="External Google Form consent reference ID only (never raw consent text).",
    )

    @field_validator("consent_ref_id")
    @classmethod
    def validate_consent_ref_id(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned or " " in cleaned:
            raise ValueError("consent_ref_id must be a compact external reference ID without spaces.")
        return cleaned


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    firebase_uid: str
    email: str
    full_name: str
    consent_ref_id: str | None
    role: str
    has_consent: bool = False
    has_safety_screen: bool = False
    created_at: datetime


# ---------------------------------------------------------------------------
# Set B Baseline Assessment (PSS-10 + I-PANAS-SF + PSQI)
# ---------------------------------------------------------------------------
class BaselineRequest(BaseModel):
    pss10_items: list[int] = Field(
        ...,
        min_length=10,
        max_length=10,
        description="10 PSS-10 responses, each integer 0..4.",
    )
    ipanas_pa_items: list[int] = Field(
        ...,
        min_length=5,
        max_length=5,
        description="5 Positive Affect I-PANAS-SF responses, each integer 1..5.",
    )
    ipanas_na_items: list[int] = Field(
        ...,
        min_length=5,
        max_length=5,
        description="5 Negative Affect I-PANAS-SF responses, each integer 1..5.",
    )
    psqi_components: list[int] = Field(
        ...,
        min_length=7,
        max_length=7,
        description="7 PSQI component scores, each integer 0..3.",
    )

    @field_validator("pss10_items")
    @classmethod
    def check_pss10_bounds(cls, items: list[int]) -> list[int]:
        if any(not (0 <= val <= 4) for val in items):
            raise ValueError("Each PSS-10 item must be between 0 and 4.")
        return items

    @field_validator("ipanas_pa_items", "ipanas_na_items")
    @classmethod
    def check_ipanas_bounds(cls, items: list[int]) -> list[int]:
        if any(not (1 <= val <= 5) for val in items):
            raise ValueError("Each I-PANAS-SF item must be between 1 and 5.")
        return items

    @field_validator("psqi_components")
    @classmethod
    def check_psqi_bounds(cls, items: list[int]) -> list[int]:
        if any(not (0 <= val <= 3) for val in items):
            raise ValueError("Each PSQI component score must be between 0 and 3.")
        return items


class BaselineResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    pss10_score: int
    ipanas_pa_score: int
    ipanas_na_score: int
    psqi_score: int
    created_at: datetime


# ---------------------------------------------------------------------------
# Safety Screen
# ---------------------------------------------------------------------------
class SafetyScreenRequest(BaseModel):
    has_contraindications: bool = Field(
        ...,
        description="True if breathwork/physical contraindications apply (e.g., dizziness, respiratory discomfort).",
    )
    high_risk_flag: bool = Field(
        ...,
        description="True if student indicates acute distress or requests immediate human support.",
    )
    safety_notes: str | None = Field(default=None, max_length=1000)


class SafetyScreenResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    has_contraindications: bool
    high_risk_flag: bool
    safety_notes: str | None
    updated_at: datetime


# ---------------------------------------------------------------------------
# Daily Check-In & Feature / ML / Safety / RAG Contracts
# ---------------------------------------------------------------------------
class DailyCheckinRequest(BaseModel):
    checkin_date: date | None = None
    sleep_hours: int = Field(..., ge=1, le=5, description="Sleep duration tier 1..5.")
    sleep_quality: int = Field(..., ge=1, le=5, description="Sleep quality rating 1..5.")
    energy: int = Field(..., ge=1, le=5, description="Energy rating 1..5.")
    focus: int = Field(..., ge=1, le=5, description="Cognitive focus rating 1..5.")
    anxiety: int = Field(..., ge=1, le=5, description="Restlessness/tension rating 1..5.")
    notes: str | None = Field(default=None, max_length=1000)


class DailyCheckinResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    checkin_date: date
    sleep_hours: int
    sleep_quality: int
    energy: int
    focus: int
    anxiety: int
    notes: str | None
    created_at: datetime


class FeatureSnapshot(BaseModel):
    """Engineered rolling and baseline-deviation features computed by FeatureEngine."""

    history_days: int
    latest_values: dict[str, float]
    rolling_3d_avg: dict[str, float]
    rolling_7d_avg: dict[str, float]
    baseline_deviation: dict[str, float]


class StructuredInsightVector(BaseModel):
    """Structured output contract produced by MLEngine (used by SafetyGate & RagLlmService)."""

    sleep_pattern: str
    stress_pattern: str
    cognitive_pattern: str
    primary_label: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    anomaly_flag: bool = False
    model_mode: Literal["heuristic_cold_start", "sklearn_xgboost_hybrid"]
    shap_summary: dict[str, Any]


SafetyDecision = Literal["ALLOW", "CAUTION", "BLOCK", "ESCALATE"]


class SafetyGateResult(BaseModel):
    decision: SafetyDecision
    reason: str
    allowed_practice_categories: list[str]
    support_contacts: list[dict[str, str]] = Field(default_factory=list)


class PatternResultResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    checkin_id: int
    sleep_pattern: str
    stress_pattern: str
    cognitive_pattern: str
    primary_label: str
    confidence: float
    shap_summary_json: dict[str, Any]
    created_at: datetime


class RecommendationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    pattern_id: int
    safety_decision: SafetyDecision
    safety_reason: str
    practice_title: str
    explanation_narrative: str
    user_feedback: int | None
    created_at: datetime


class FeedbackRequest(BaseModel):
    user_feedback: int = Field(
        ...,
        ge=1,
        le=3,
        description="Helpfulness rating: 1 (Not helpful), 2 (Somewhat helpful), 3 (Very helpful).",
    )


# ---------------------------------------------------------------------------
# Dashboard & Pipeline Composite Responses
# ---------------------------------------------------------------------------
class TrendSeries7D(BaseModel):
    dates: list[str]
    sleep_hours: list[int]
    sleep_quality: list[int]
    energy: list[int]
    focus: list[int]
    anxiety: list[int]


class DashboardResponse(BaseModel):
    user: UserProfileResponse
    baseline: BaselineResponse | None
    trends_7d: TrendSeries7D
    streak_count: int
    latest_pattern: PatternResultResponse | None
    latest_recommendation: RecommendationResponse | None
    non_diagnostic_notice: str = (
        "Self-management wellness companion only — not a medical diagnosis or treatment tool."
    )


class CheckinPipelineResponse(BaseModel):
    checkin: DailyCheckinResponse
    pattern: PatternResultResponse
    recommendation: RecommendationResponse
    dashboard: DashboardResponse
