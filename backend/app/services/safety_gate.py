from app.models.wellness import SafetyScreen
from app.schemas.wellness import SafetyGateResult, StructuredInsightVector

SUPPORT_CONTACTS: list[dict[str, str]] = [
    {
        "name": "HITAM Student Wellness & Counseling Cell",
        "channel": "On-campus Student Support Office (Mon–Sat, 9:00 AM–5:00 PM)",
        "details": "Reach out to your campus mentor or student wellness coordinator directly.",
    },
    {
        "name": "Tele-MANAS (National Student & Citizen Helpline, India)",
        "channel": "14416 or 1800-891-4416 (24/7 Toll-Free)",
        "details": "Free, confidential round-the-clock support in multiple languages.",
    },
    {
        "name": "International / Emergency Support",
        "channel": "Local emergency services or 988 (US/Canada) / 112 (EU/India)",
        "details": "If you feel unsafe or overwhelmed, please contact a trusted person or local emergency line immediately.",
    },
]


class SafetyGate:
    """Always-on, deterministic, fail-closed Safety Gate sitting above GenAI.

    Safety rules:
    1. Missing safety screen (`None`) -> FAIL CLOSED (`BLOCK`).
    2. `high_risk_flag` is True -> OVERRIDE ML/LLM (`ESCALATE`) with support contacts.
    3. `has_contraindications` is True -> Restrict to gentle, non-breath-hold practices (`CAUTION`).
    4. Verified clear safety screen -> `ALLOW`.
    """

    def evaluate(
        self,
        safety_screen: SafetyScreen | None,
        insight: StructuredInsightVector,  # noqa: ARG002 - kept in contract for future rule extensions
    ) -> SafetyGateResult:
        """Deterministically evaluate whether wellness recommendations may be released."""
        if safety_screen is None:
            return SafetyGateResult(
                decision="BLOCK",
                reason=(
                    "Safety screen record is missing. Complete the safety check "
                    "before personalized focus and wellness practices can be unlocked."
                ),
                allowed_practice_categories=[],
                support_contacts=[],
            )

        if safety_screen.high_risk_flag:
            return SafetyGateResult(
                decision="ESCALATE",
                reason=(
                    "High-risk safety flag is active. Automated wellness practices are "
                    "paused so you can connect directly with human support resources."
                ),
                allowed_practice_categories=[],
                support_contacts=SUPPORT_CONTACTS,
            )

        if safety_screen.has_contraindications:
            return SafetyGateResult(
                decision="CAUTION",
                reason=(
                    "Physical or breathwork contraindications reported. Breath-hold "
                    "exercises are excluded; only gentle grounding, focus hygiene, and "
                    "sleep hygiene practices are permitted."
                ),
                allowed_practice_categories=[
                    "gentle_grounding",
                    "focus_hygiene",
                    "sleep_hygiene",
                ],
                support_contacts=[],
            )

        return SafetyGateResult(
            decision="ALLOW",
            reason="Safety screen verified clear. All approved self-management practices available.",
            allowed_practice_categories=[
                "breath_pacing",
                "gentle_grounding",
                "focus_hygiene",
                "sleep_hygiene",
            ],
            support_contacts=[],
        )
