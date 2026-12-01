from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utc_now() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(UTC)


class User(Base):
    """Student or facilitator account linked to Firebase UID and external consent ID."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    firebase_uid: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    # Store ONLY external Google Form reference ID; never raw consent text.
    consent_ref_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    role: Mapped[str] = mapped_column(String(32), default="student", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    baselines: Mapped[list["BaselineAssessment"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    checkins: Mapped[list["DailyCheckin"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    safety_screen: Mapped["SafetyScreen | None"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    patterns: Mapped[list["PatternResult"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    recommendations: Mapped[list["Recommendation"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class BaselineAssessment(Base):
    """Set B self-reflection baseline scores: PSS-10, I-PANAS-SF, and PSQI."""

    __tablename__ = "baseline_assessments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    pss10_score: Mapped[int] = mapped_column(Integer, nullable=False)
    ipanas_pa_score: Mapped[int] = mapped_column(Integer, nullable=False)
    ipanas_na_score: Mapped[int] = mapped_column(Integer, nullable=False)
    psqi_score: Mapped[int] = mapped_column(Integer, nullable=False)
    raw_responses_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    user: Mapped["User"] = relationship(back_populates="baselines")


class DailyCheckin(Base):
    """Daily 5-metric student wellness self-check-in (each strictly 1..5)."""

    __tablename__ = "daily_checkins"
    __table_args__ = (
        CheckConstraint("sleep_hours BETWEEN 1 AND 5", name="ck_checkin_sleep_hours_range"),
        CheckConstraint("sleep_quality BETWEEN 1 AND 5", name="ck_checkin_sleep_quality_range"),
        CheckConstraint("energy BETWEEN 1 AND 5", name="ck_checkin_energy_range"),
        CheckConstraint("focus BETWEEN 1 AND 5", name="ck_checkin_focus_range"),
        CheckConstraint("anxiety BETWEEN 1 AND 5", name="ck_checkin_anxiety_range"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    checkin_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
    sleep_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    sleep_quality: Mapped[int] = mapped_column(Integer, nullable=False)
    energy: Mapped[int] = mapped_column(Integer, nullable=False)
    focus: Mapped[int] = mapped_column(Integer, nullable=False)
    anxiety: Mapped[int] = mapped_column(Integer, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    user: Mapped["User"] = relationship(back_populates="checkins")
    pattern_result: Mapped["PatternResult | None"] = relationship(
        back_populates="checkin", uselist=False, cascade="all, delete-orphan"
    )


class SafetyScreen(Base):
    """Safety screening flags gating all wellness practice recommendations."""

    __tablename__ = "safety_screens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    has_contraindications: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    high_risk_flag: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    safety_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    user: Mapped["User"] = relationship(back_populates="safety_screen")


class PatternResult(Base):
    """Structured pattern classification produced from daily check-in & baseline context."""

    __tablename__ = "pattern_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    checkin_id: Mapped[int] = mapped_column(
        ForeignKey("daily_checkins.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    sleep_pattern: Mapped[str] = mapped_column(String(64), nullable=False)
    stress_pattern: Mapped[str] = mapped_column(String(64), nullable=False)
    cognitive_pattern: Mapped[str] = mapped_column(String(64), nullable=False)
    primary_label: Mapped[str] = mapped_column(String(128), nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    shap_summary_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    user: Mapped["User"] = relationship(back_populates="patterns")
    checkin: Mapped["DailyCheckin"] = relationship(back_populates="pattern_result")
    recommendation: Mapped["Recommendation | None"] = relationship(
        back_populates="pattern", uselist=False, cascade="all, delete-orphan"
    )


class Recommendation(Base):
    """Safety-gated wellness practice recommendation and optional student feedback."""

    __tablename__ = "recommendations"
    __table_args__ = (
        CheckConstraint(
            "user_feedback IS NULL OR user_feedback BETWEEN 1 AND 3",
            name="ck_recommendation_feedback_range",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    pattern_id: Mapped[int] = mapped_column(
        ForeignKey("pattern_results.id", ondelete="CASCADE"), unique=True, index=True, nullable=False
    )
    safety_decision: Mapped[str] = mapped_column(String(32), nullable=False)
    safety_reason: Mapped[str] = mapped_column(String(512), nullable=False)
    practice_title: Mapped[str] = mapped_column(String(255), nullable=False)
    explanation_narrative: Mapped[str] = mapped_column(Text, nullable=False)
    user_feedback: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    user: Mapped["User"] = relationship(back_populates="recommendations")
    pattern: Mapped["PatternResult"] = relationship(back_populates="recommendation")
