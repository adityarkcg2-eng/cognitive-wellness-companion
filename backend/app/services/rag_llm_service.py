import logging
from dataclasses import dataclass

import httpx

from app.core.config import settings
from app.schemas.wellness import SafetyGateResult, StructuredInsightVector

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ApprovedPractice:
    """Curated, non-diagnostic student wellness practice."""

    id: str
    title: str
    category: str
    target_labels: tuple[str, ...]
    duration_minutes: int
    steps: tuple[str, ...]


APPROVED_PRACTICE_LIBRARY: tuple[ApprovedPractice, ...] = (
    ApprovedPractice(
        id="prac_box_breath_01",
        title="4-4-4-4 Box Breathing Reset",
        category="breath_pacing",
        target_labels=("high_tension_recovery_needed", "balanced_daily_rhythm"),
        duration_minutes=4,
        steps=(
            "Sit upright with relaxed shoulders and feet flat on the floor.",
            "Inhale gently through your nose for 4 seconds.",
            "Pause comfortably for 4 seconds, then exhale slowly for 4 seconds.",
            "Rest for 4 seconds before the next cycle and repeat for 6 rounds.",
        ),
    ),
    ApprovedPractice(
        id="prac_sensory_ground_02",
        title="5-4-3-2-1 Desk Grounding Pause",
        category="gentle_grounding",
        target_labels=("high_tension_recovery_needed", "mental_energy_recharge"),
        duration_minutes=3,
        steps=(
            "Notice 5 neutral objects on or around your study desk.",
            "Feel 4 physical sensations (chair support, feet on floor, air temperature).",
            "Listen for 3 distinct ambient sounds without judging them.",
            "Take 2 unhurried breaths and choose 1 small next study step.",
        ),
    ),
    ApprovedPractice(
        id="prac_pomodoro_anchor_03",
        title="25-5 Single-Task Focus Sprint",
        category="focus_hygiene",
        target_labels=("mental_energy_recharge", "optimal_focus_momentum", "balanced_daily_rhythm"),
        duration_minutes=25,
        steps=(
            "Close extra browser tabs and keep only one study artifact open.",
            "Write a single concrete 25-minute goal on paper.",
            "Work steadily for 25 minutes, then stand and stretch away from screens for 5 minutes.",
        ),
    ),
    ApprovedPractice(
        id="prac_wind_down_04",
        title="30-Minute Screen-Dim Sleep Wind-Down",
        category="sleep_hygiene",
        target_labels=("sleep_recovery_priority", "balanced_daily_rhythm"),
        duration_minutes=15,
        steps=(
            "Dim overhead lights and switch devices to warm/night mode 30 minutes before bed.",
            "Jot down tomorrow's top 2 study tasks so your mind can park them overnight.",
            "Keep your sleep space cool, quiet, and consistent with yesterday's bedtime.",
        ),
    ),
    ApprovedPractice(
        id="prac_micro_walk_05",
        title="5-Minute Daylight & Posture Reset",
        category="gentle_grounding",
        target_labels=("mental_energy_recharge", "sleep_recovery_priority", "optimal_focus_momentum"),
        duration_minutes=5,
        steps=(
            "Step away from your desk and look at a distant horizon or natural light source.",
            "Roll your shoulders back and hydrate with a glass of water.",
            "Return to your study block with one clear priority.",
        ),
    ),
)


@dataclass(frozen=True)
class GeneratedRecommendation:
    """Output produced by RagLlmService after SafetyGate enforcement."""

    practice_title: str
    explanation_narrative: str


class RagLlmService:
    """Approved practice selector + narrative generator (Mock / Gemini / Claude).

    Note: Ready for future pgvector PDF retrieval via `retrieve_practice_context`.
    """

    def retrieve_practice_context(
        self,
        insight: StructuredInsightVector,
        allowed_categories: list[str],
    ) -> ApprovedPractice:
        """Select the best matching practice from the safety-approved library.

        Placeholder hook for future pgvector semantic retrieval over vetted PDFs.
        """
        candidates = [
            practice
            for practice in APPROVED_PRACTICE_LIBRARY
            if practice.category in allowed_categories
        ]
        if not candidates:
            candidates = [
                practice
                for practice in APPROVED_PRACTICE_LIBRARY
                if practice.category == "gentle_grounding"
            ]

        for practice in candidates:
            if insight.primary_label in practice.target_labels:
                return practice
        return candidates[0]

    @staticmethod
    def _format_mock_narrative(
        practice: ApprovedPractice,
        insight: StructuredInsightVector,
        safety_result: SafetyGateResult,
    ) -> str:
        top_drivers = insight.shap_summary.get("top_drivers", [])
        driver_text = ", ".join(
            f"{d['feature']} ({d['contribution']:+.2f})" for d in top_drivers
        ) or "recent daily metrics"
        steps_formatted = " ".join(
            f"{idx}. {step}" for idx, step in enumerate(practice.steps, start=1)
        )
        caution_prefix = (
            "[Safety Caution Applied: gentle non-breath-hold option selected] "
            if safety_result.decision == "CAUTION"
            else ""
        )
        return (
            f"{caution_prefix}Based on your recent check-in pattern "
            f"({insight.primary_label.replace('_', ' ')} — driven by {driver_text}), "
            f"try '{practice.title}' (~{practice.duration_minutes} min). "
            f"Steps: {steps_formatted} "
            "Reminder: This is a self-management wellness habit, not a medical recommendation."
        )

    def _call_external_llm(
        self,
        practice: ApprovedPractice,
        insight: StructuredInsightVector,
    ) -> str | None:
        """Call Gemini or Claude API when USE_MOCK_LLM=false; returns None on fallback."""
        prompt = (
            "You are a non-diagnostic student cognitive focus & wellness companion. "
            "Never use medical, clinical, diagnostic, or treatment language. "
            f"Observed pattern: {insight.primary_label} "
            f"(sleep={insight.sleep_pattern}, stress={insight.stress_pattern}, "
            f"cognitive={insight.cognitive_pattern}). "
            f"Approved practice: {practice.title} ({practice.duration_minutes} min). "
            f"Steps: {'; '.join(practice.steps)}. "
            "Write 3 concise, encouraging sentences explaining why this habit fits today's check-in."
        )

        if settings.LLM_PROVIDER == "gemini" and settings.GEMINI_API_KEY.strip():
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{settings.LLM_MODEL_NAME}:generateContent"
            )
            try:
                with httpx.Client(timeout=10.0) as client:
                    resp = client.post(
                        url,
                        params={"key": settings.GEMINI_API_KEY.strip()},
                        json={"contents": [{"parts": [{"text": prompt}]}]},
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    return data["candidates"][0]["content"]["parts"][0]["text"].strip()
            except Exception as exc:
                logger.warning("Gemini API call failed, falling back to deterministic template: %s", exc)
                return None

        if settings.LLM_PROVIDER == "claude" and settings.ANTHROPIC_API_KEY.strip():
            try:
                with httpx.Client(timeout=10.0) as client:
                    resp = client.post(
                        "https://api.anthropic.com/v1/messages",
                        headers={
                            "x-api-key": settings.ANTHROPIC_API_KEY.strip(),
                            "anthropic-version": "2023-06-01",
                            "content-type": "application/json",
                        },
                        json={
                            "model": settings.LLM_MODEL_NAME,
                            "max_tokens": 250,
                            "messages": [{"role": "user", "content": prompt}],
                        },
                    )
                    resp.raise_for_status()
                    data = resp.json()
                    return data["content"][0]["text"].strip()
            except Exception as exc:
                logger.warning("Claude API call failed, falling back to deterministic template: %s", exc)
                return None

        return None

    def generate(
        self,
        insight: StructuredInsightVector,
        safety_result: SafetyGateResult,
    ) -> GeneratedRecommendation:
        """Produce a safety-gated practice recommendation and explanation narrative."""
        if safety_result.decision == "BLOCK":
            return GeneratedRecommendation(
                practice_title="Safety Screen Required",
                explanation_narrative=(
                    f"{safety_result.reason} "
                    "Please submit your safety check via POST /api/v1/safety to unlock "
                    "personalized focus and wellness routines."
                ),
            )

        if safety_result.decision == "ESCALATE":
            contacts_text = " | ".join(
                f"{c['name']}: {c['channel']}" for c in safety_result.support_contacts
            )
            return GeneratedRecommendation(
                practice_title="Human Support & Campus Resources",
                explanation_narrative=(
                    f"{safety_result.reason} Available support contacts: {contacts_text}."
                ),
            )

        practice = self.retrieve_practice_context(
            insight=insight,
            allowed_categories=safety_result.allowed_practice_categories,
        )

        if not settings.USE_MOCK_LLM:
            llm_text = self._call_external_llm(practice=practice, insight=insight)
            if llm_text:
                return GeneratedRecommendation(
                    practice_title=practice.title,
                    explanation_narrative=llm_text,
                )

        return GeneratedRecommendation(
            practice_title=practice.title,
            explanation_narrative=self._format_mock_narrative(
                practice=practice,
                insight=insight,
                safety_result=safety_result,
            ),
        )
