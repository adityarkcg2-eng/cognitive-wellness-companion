"""Initial Cognitive Focus & Wellness Companion schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-11-30 20:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("firebase_uid", sa.String(length=128), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("full_name", sa.String(length=255), nullable=False),
        sa.Column("consent_ref_id", sa.String(length=128), nullable=True),
        sa.Column("role", sa.String(length=32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_users_firebase_uid"), "users", ["firebase_uid"], unique=True)

    op.create_table(
        "baseline_assessments",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("pss10_score", sa.Integer(), nullable=False),
        sa.Column("ipanas_pa_score", sa.Integer(), nullable=False),
        sa.Column("ipanas_na_score", sa.Integer(), nullable=False),
        sa.Column("psqi_score", sa.Integer(), nullable=False),
        sa.Column("raw_responses_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_baseline_assessments_user_id"), "baseline_assessments", ["user_id"], unique=False
    )

    op.create_table(
        "daily_checkins",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("checkin_date", sa.Date(), nullable=False),
        sa.Column("sleep_hours", sa.Integer(), nullable=False),
        sa.Column("sleep_quality", sa.Integer(), nullable=False),
        sa.Column("energy", sa.Integer(), nullable=False),
        sa.Column("focus", sa.Integer(), nullable=False),
        sa.Column("anxiety", sa.Integer(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("sleep_hours BETWEEN 1 AND 5", name="ck_checkin_sleep_hours_range"),
        sa.CheckConstraint("sleep_quality BETWEEN 1 AND 5", name="ck_checkin_sleep_quality_range"),
        sa.CheckConstraint("energy BETWEEN 1 AND 5", name="ck_checkin_energy_range"),
        sa.CheckConstraint("focus BETWEEN 1 AND 5", name="ck_checkin_focus_range"),
        sa.CheckConstraint("anxiety BETWEEN 1 AND 5", name="ck_checkin_anxiety_range"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_daily_checkins_checkin_date"), "daily_checkins", ["checkin_date"], unique=False)
    op.create_index(op.f("ix_daily_checkins_user_id"), "daily_checkins", ["user_id"], unique=False)

    op.create_table(
        "safety_screens",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("has_contraindications", sa.Boolean(), nullable=False),
        sa.Column("high_risk_flag", sa.Boolean(), nullable=False),
        sa.Column("safety_notes", sa.Text(), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_safety_screens_user_id"), "safety_screens", ["user_id"], unique=True)

    op.create_table(
        "pattern_results",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("checkin_id", sa.Integer(), nullable=False),
        sa.Column("sleep_pattern", sa.String(length=64), nullable=False),
        sa.Column("stress_pattern", sa.String(length=64), nullable=False),
        sa.Column("cognitive_pattern", sa.String(length=64), nullable=False),
        sa.Column("primary_label", sa.String(length=128), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("shap_summary_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["checkin_id"], ["daily_checkins.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_pattern_results_checkin_id"), "pattern_results", ["checkin_id"], unique=True)
    op.create_index(op.f("ix_pattern_results_user_id"), "pattern_results", ["user_id"], unique=False)

    op.create_table(
        "recommendations",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("pattern_id", sa.Integer(), nullable=False),
        sa.Column("safety_decision", sa.String(length=32), nullable=False),
        sa.Column("safety_reason", sa.String(length=512), nullable=False),
        sa.Column("practice_title", sa.String(length=255), nullable=False),
        sa.Column("explanation_narrative", sa.Text(), nullable=False),
        sa.Column("user_feedback", sa.Integer(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint(
            "user_feedback IS NULL OR user_feedback BETWEEN 1 AND 3",
            name="ck_recommendation_feedback_range",
        ),
        sa.ForeignKeyConstraint(["pattern_id"], ["pattern_results.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_recommendations_pattern_id"), "recommendations", ["pattern_id"], unique=True)
    op.create_index(op.f("ix_recommendations_user_id"), "recommendations", ["user_id"], unique=False)


def downgrade() -> None:
    op.drop_index(op.f("ix_recommendations_user_id"), table_name="recommendations")
    op.drop_index(op.f("ix_recommendations_pattern_id"), table_name="recommendations")
    op.drop_table("recommendations")
    op.drop_index(op.f("ix_pattern_results_user_id"), table_name="pattern_results")
    op.drop_index(op.f("ix_pattern_results_checkin_id"), table_name="pattern_results")
    op.drop_table("pattern_results")
    op.drop_index(op.f("ix_safety_screens_user_id"), table_name="safety_screens")
    op.drop_table("safety_screens")
    op.drop_index(op.f("ix_daily_checkins_user_id"), table_name="daily_checkins")
    op.drop_index(op.f("ix_daily_checkins_checkin_date"), table_name="daily_checkins")
    op.drop_table("daily_checkins")
    op.drop_index(op.f("ix_baseline_assessments_user_id"), table_name="baseline_assessments")
    op.drop_table("baseline_assessments")
    op.drop_index(op.f("ix_users_firebase_uid"), table_name="users")
    op.drop_table("users")
