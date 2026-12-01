from datetime import UTC, date, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import desc, select, text
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.wellness import (
    BaselineAssessment,
    DailyCheckin,
    PatternResult,
    Recommendation,
    SafetyScreen,
    User,
)
from app.schemas.wellness import (
    BaselineRequest,
    BaselineResponse,
    CheckinPipelineResponse,
    DailyCheckinRequest,
    DailyCheckinResponse,
    DashboardResponse,
    FeedbackRequest,
    HealthResponse,
    OnboardingRequest,
    PatternResultResponse,
    RecommendationResponse,
    SafetyScreenRequest,
    SafetyScreenResponse,
    TrendSeries7D,
    UserProfileResponse,
)
from app.services.feature_engine import FeatureEngine
from app.services.ml_engine import MLEngine
from app.services.rag_llm_service import RagLlmService
from app.services.safety_gate import SafetyGate

router = APIRouter()

feature_engine = FeatureEngine()
ml_engine = MLEngine()
safety_gate = SafetyGate()
rag_llm_service = RagLlmService()

# PSS-10 0-based indices for positively stated items (items 4, 5, 7, 8 -> 0-based 3, 4, 6, 7)
_PSS10_REVERSE_INDICES = frozenset({3, 4, 6, 7})


def _score_pss10(items: list[int]) -> int:
    return sum(
        (4 - val) if idx in _PSS10_REVERSE_INDICES else val
        for idx, val in enumerate(items)
    )


def _compute_streak(checkins: list[DailyCheckin]) -> int:
    """Count consecutive check-in dates ending at the user's most recent check-in."""
    if not checkins:
        return 0
    unique_dates = sorted({c.checkin_date for c in checkins}, reverse=True)
    streak = 1
    expected_prev = unique_dates[0] - timedelta(days=1)
    for current_date in unique_dates[1:]:
        if current_date == expected_prev:
            streak += 1
            expected_prev -= timedelta(days=1)
        else:
            break
    return streak


def _build_user_profile(user: User, has_safety_screen: bool) -> UserProfileResponse:
    return UserProfileResponse(
        id=user.id,
        firebase_uid=user.firebase_uid,
        email=user.email,
        full_name=user.full_name,
        consent_ref_id=user.consent_ref_id,
        role=user.role,
        has_consent=bool(user.consent_ref_id),
        has_safety_screen=has_safety_screen,
        created_at=user.created_at,
    )


def _build_dashboard(db: Session, user: User) -> DashboardResponse:
    safety_screen = db.scalar(
        select(SafetyScreen).where(SafetyScreen.user_id == user.id)
    )
    latest_baseline = db.scalar(
        select(BaselineAssessment)
        .where(BaselineAssessment.user_id == user.id)
        .order_by(desc(BaselineAssessment.created_at), desc(BaselineAssessment.id))
    )
    all_checkins = list(
        db.scalars(
            select(DailyCheckin)
            .where(DailyCheckin.user_id == user.id)
            .order_by(DailyCheckin.checkin_date.asc(), DailyCheckin.created_at.asc(), DailyCheckin.id.asc())
        )
    )

    recent_7 = all_checkins[-7:]
    trends_7d = TrendSeries7D(
        dates=[c.checkin_date.isoformat() for c in recent_7],
        sleep_hours=[c.sleep_hours for c in recent_7],
        sleep_quality=[c.sleep_quality for c in recent_7],
        energy=[c.energy for c in recent_7],
        focus=[c.focus for c in recent_7],
        anxiety=[c.anxiety for c in recent_7],
    )

    latest_pattern = db.scalar(
        select(PatternResult)
        .where(PatternResult.user_id == user.id)
        .order_by(desc(PatternResult.created_at), desc(PatternResult.id))
    )
    latest_recommendation = db.scalar(
        select(Recommendation)
        .where(Recommendation.user_id == user.id)
        .order_by(desc(Recommendation.created_at), desc(Recommendation.id))
    )

    return DashboardResponse(
        user=_build_user_profile(user, has_safety_screen=safety_screen is not None),
        baseline=BaselineResponse.model_validate(latest_baseline) if latest_baseline else None,
        trends_7d=trends_7d,
        streak_count=_compute_streak(all_checkins),
        latest_pattern=PatternResultResponse.model_validate(latest_pattern) if latest_pattern else None,
        latest_recommendation=(
            RecommendationResponse.model_validate(latest_recommendation)
            if latest_recommendation
            else None
        ),
    )


@router.get("/health", response_model=HealthResponse, tags=["System"])
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    """Verify API readiness and PostgreSQL connectivity."""
    db_status: str = "connected"
    overall_status: str = "ok"
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_status = "unavailable"
        overall_status = "degraded"

    return HealthResponse(
        status=overall_status,  # type: ignore[arg-type]
        service=settings.APP_NAME,
        version=settings.APP_VERSION,
        database=db_status,  # type: ignore[arg-type]
        mock_auth=settings.USE_MOCK_AUTH,
        mock_llm=settings.USE_MOCK_LLM,
        timestamp=datetime.now(UTC),
    )


@router.post("/onboarding", response_model=UserProfileResponse, tags=["Onboarding"])
def save_onboarding(
    payload: OnboardingRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserProfileResponse:
    """Save student profile and external Google Form consent_ref_id (never raw consent text)."""
    user.full_name = payload.full_name.strip()
    if payload.email is not None:
        user.email = str(payload.email)
    user.consent_ref_id = payload.consent_ref_id
    db.add(user)
    db.commit()
    db.refresh(user)

    has_safety = (
        db.scalar(select(SafetyScreen.id).where(SafetyScreen.user_id == user.id))
        is not None
    )
    return _build_user_profile(user, has_safety_screen=has_safety)


@router.post(
    "/baseline",
    response_model=BaselineResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Baseline"],
)
def submit_baseline(
    payload: BaselineRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BaselineResponse:
    """Compute and store Set B baseline scores (PSS-10, I-PANAS-SF, PSQI)."""
    pss10_score = _score_pss10(payload.pss10_items)
    ipanas_pa_score = sum(payload.ipanas_pa_items)
    ipanas_na_score = sum(payload.ipanas_na_items)
    psqi_score = sum(payload.psqi_components)

    record = BaselineAssessment(
        user_id=user.id,
        pss10_score=pss10_score,
        ipanas_pa_score=ipanas_pa_score,
        ipanas_na_score=ipanas_na_score,
        psqi_score=psqi_score,
        raw_responses_json=payload.model_dump(),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return BaselineResponse.model_validate(record)


@router.post("/safety", response_model=SafetyScreenResponse, tags=["Safety"])
def upsert_safety_screen(
    payload: SafetyScreenRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SafetyScreenResponse:
    """Create or update the student's safety screen used by the fail-closed SafetyGate."""
    existing = db.scalar(
        select(SafetyScreen).where(SafetyScreen.user_id == user.id)
    )
    if existing is None:
        record = SafetyScreen(
            user_id=user.id,
            has_contraindications=payload.has_contraindications,
            high_risk_flag=payload.high_risk_flag,
            safety_notes=payload.safety_notes,
        )
        db.add(record)
    else:
        existing.has_contraindications = payload.has_contraindications
        existing.high_risk_flag = payload.high_risk_flag
        existing.safety_notes = payload.safety_notes
        record = existing

    db.commit()
    db.refresh(record)
    return SafetyScreenResponse.model_validate(record)


@router.post(
    "/checkins",
    response_model=CheckinPipelineResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Check-ins"],
)
def submit_daily_checkin(
    payload: DailyCheckinRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> CheckinPipelineResponse:
    """Store daily 1-5 check-in and run FeatureEngine -> MLEngine -> SafetyGate -> RagLlmService."""
    checkin = DailyCheckin(
        user_id=user.id,
        checkin_date=payload.checkin_date or date.today(),
        sleep_hours=payload.sleep_hours,
        sleep_quality=payload.sleep_quality,
        energy=payload.energy,
        focus=payload.focus,
        anxiety=payload.anxiety,
        notes=payload.notes,
    )
    db.add(checkin)
    db.commit()
    db.refresh(checkin)

    history = list(
        db.scalars(
            select(DailyCheckin)
            .where(DailyCheckin.user_id == user.id)
            .order_by(DailyCheckin.checkin_date.asc(), DailyCheckin.created_at.asc(), DailyCheckin.id.asc())
        )
    )
    latest_baseline = db.scalar(
        select(BaselineAssessment)
        .where(BaselineAssessment.user_id == user.id)
        .order_by(desc(BaselineAssessment.created_at), desc(BaselineAssessment.id))
    )
    safety_screen = db.scalar(
        select(SafetyScreen).where(SafetyScreen.user_id == user.id)
    )

    # 1. Feature Engineering (Pandas / NumPy)
    features = feature_engine.compute(checkins=history, baseline=latest_baseline)

    # 2. ML Pattern Classification & Attribution
    insight = ml_engine.predict(features=features)
    pattern = PatternResult(
        user_id=user.id,
        checkin_id=checkin.id,
        sleep_pattern=insight.sleep_pattern,
        stress_pattern=insight.stress_pattern,
        cognitive_pattern=insight.cognitive_pattern,
        primary_label=insight.primary_label,
        confidence=insight.confidence,
        shap_summary_json=insight.shap_summary,
    )
    db.add(pattern)
    db.commit()
    db.refresh(pattern)

    # 3. Deterministic Fail-Closed Safety Gate (always runs above GenAI)
    safety_result = safety_gate.evaluate(safety_screen=safety_screen, insight=insight)

    # 4. RAG / LLM Practice Selection & Explanation
    generated = rag_llm_service.generate(insight=insight, safety_result=safety_result)
    recommendation = Recommendation(
        user_id=user.id,
        pattern_id=pattern.id,
        safety_decision=safety_result.decision,
        safety_reason=safety_result.reason,
        practice_title=generated.practice_title,
        explanation_narrative=generated.explanation_narrative,
    )
    db.add(recommendation)
    db.commit()
    db.refresh(recommendation)

    dashboard = _build_dashboard(db=db, user=user)
    return CheckinPipelineResponse(
        checkin=DailyCheckinResponse.model_validate(checkin),
        pattern=PatternResultResponse.model_validate(pattern),
        recommendation=RecommendationResponse.model_validate(recommendation),
        dashboard=dashboard,
    )


@router.get("/dashboard", response_model=DashboardResponse, tags=["Dashboard"])
def get_dashboard(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DashboardResponse:
    """Return baseline scores, 7-day trend series, streak count, and latest insight."""
    return _build_dashboard(db=db, user=user)


@router.post(
    "/recommendations/{recommendation_id}/feedback",
    response_model=RecommendationResponse,
    tags=["Recommendations"],
)
def submit_recommendation_feedback(
    recommendation_id: int,
    payload: FeedbackRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RecommendationResponse:
    """Store student helpfulness rating (1..3) for a recommendation."""
    recommendation = db.scalar(
        select(Recommendation).where(
            Recommendation.id == recommendation_id,
            Recommendation.user_id == user.id,
        )
    )
    if recommendation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recommendation not found for current user.",
        )

    recommendation.user_feedback = payload.user_feedback
    db.commit()
    db.refresh(recommendation)
    return RecommendationResponse.model_validate(recommendation)
