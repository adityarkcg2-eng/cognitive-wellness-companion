from collections.abc import Generator
from datetime import date, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.schemas.wellness import StructuredInsightVector
from app.services.safety_gate import SafetyGate


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    """Provide a FastAPI TestClient backed by an isolated in-memory SQLite DB."""
    test_engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autocommit=False,
        autoflush=False,
        expire_on_commit=False,
    )
    Base.metadata.create_all(bind=test_engine)

    def override_get_db() -> Generator[Session, None, None]:
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=test_engine)


def test_health_endpoint(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert body["mock_auth"] is True
    assert body["mock_llm"] is True


@pytest.mark.parametrize(
    "bad_payload",
    [
        {"sleep_hours": 0, "sleep_quality": 3, "energy": 3, "focus": 3, "anxiety": 3},
        {"sleep_hours": 6, "sleep_quality": 3, "energy": 3, "focus": 3, "anxiety": 3},
        {"sleep_hours": 3, "sleep_quality": 3, "energy": 0, "focus": 3, "anxiety": 3},
        {"sleep_hours": 3, "sleep_quality": 3, "energy": 3, "focus": 6, "anxiety": 3},
        {"sleep_hours": 3, "sleep_quality": 3, "energy": 3, "focus": 3, "anxiety": 9},
    ],
)
def test_checkin_validation_bounds_1_to_5(
    client: TestClient, bad_payload: dict[str, int]
) -> None:
    response = client.post("/api/v1/checkins", json=bad_payload)
    assert response.status_code == 422


def test_fail_closed_safety_gate_unit_when_missing() -> None:
    gate = SafetyGate()
    sample_insight = StructuredInsightVector(
        sleep_pattern="variable_sleep_pattern",
        stress_pattern="moderate_daily_load",
        cognitive_pattern="steady_focus_pattern",
        primary_label="balanced_daily_rhythm",
        confidence=0.75,
        anomaly_flag=False,
        model_mode="heuristic_cold_start",
        shap_summary={},
    )
    result = gate.evaluate(safety_screen=None, insight=sample_insight)
    assert result.decision == "BLOCK"
    assert result.allowed_practice_categories == []
    assert "safety check" in result.reason.lower()


def test_fail_closed_safety_gate_blocks_checkin_without_safety_screen(
    client: TestClient,
) -> None:
    response = client.post(
        "/api/v1/checkins",
        json={
            "sleep_hours": 3,
            "sleep_quality": 3,
            "energy": 4,
            "focus": 4,
            "anxiety": 2,
            "notes": "Morning study block",
        },
    )
    assert response.status_code == 201
    rec = response.json()["recommendation"]
    assert rec["safety_decision"] == "BLOCK"
    assert rec["practice_title"] == "Safety Screen Required"
    assert "safety" in rec["explanation_narrative"].lower()


def test_high_risk_flag_overrides_ml_with_support_contacts(
    client: TestClient,
) -> None:
    safety_resp = client.post(
        "/api/v1/safety",
        json={
            "has_contraindications": False,
            "high_risk_flag": True,
            "safety_notes": "Feeling overwhelmed today",
        },
    )
    assert safety_resp.status_code == 200

    checkin_resp = client.post(
        "/api/v1/checkins",
        json={
            "sleep_hours": 2,
            "sleep_quality": 2,
            "energy": 2,
            "focus": 2,
            "anxiety": 5,
        },
    )
    assert checkin_resp.status_code == 201
    rec = checkin_resp.json()["recommendation"]
    assert rec["safety_decision"] == "ESCALATE"
    assert rec["practice_title"] == "Human Support & Campus Resources"
    assert "14416" in rec["explanation_narrative"]


def test_contraindications_exclude_breath_pacing(client: TestClient) -> None:
    client.post(
        "/api/v1/safety",
        json={
            "has_contraindications": True,
            "high_risk_flag": False,
            "safety_notes": "Prefer no breath-hold exercises",
        },
    )
    checkin_resp = client.post(
        "/api/v1/checkins",
        json={
            "sleep_hours": 3,
            "sleep_quality": 3,
            "energy": 3,
            "focus": 3,
            "anxiety": 5,
        },
    )
    assert checkin_resp.status_code == 201
    rec = checkin_resp.json()["recommendation"]
    assert rec["safety_decision"] == "CAUTION"
    assert rec["practice_title"] != "4-4-4-4 Box Breathing Reset"


def test_full_end_to_end_pipeline_dashboard_and_feedback(
    client: TestClient,
) -> None:
    # 1. Onboarding (external Google Form consent_ref_id only)
    onboard_resp = client.post(
        "/api/v1/onboarding",
        json={
            "full_name": "Aarav Sharma",
            "email": "aarav@hitam.edu.in",
            "consent_ref_id": "GFORM-2026-HITAM-001",
        },
    )
    assert onboard_resp.status_code == 200
    assert onboard_resp.json()["consent_ref_id"] == "GFORM-2026-HITAM-001"
    assert onboard_resp.json()["has_consent"] is True

    # 2. Set B Baseline Assessment
    baseline_resp = client.post(
        "/api/v1/baseline",
        json={
            "pss10_items": [2, 2, 3, 2, 2, 1, 2, 2, 2, 1],
            "ipanas_pa_items": [4, 3, 4, 3, 4],
            "ipanas_na_items": [2, 2, 1, 2, 2],
            "psqi_components": [1, 1, 1, 0, 1, 0, 1],
        },
    )
    assert baseline_resp.status_code == 201
    baseline_data = baseline_resp.json()
    assert baseline_data["pss10_score"] == 19
    assert baseline_data["ipanas_pa_score"] == 18
    assert baseline_data["ipanas_na_score"] == 9
    assert baseline_data["psqi_score"] == 5

    # 3. Clear Safety Screen
    safety_resp = client.post(
        "/api/v1/safety",
        json={"has_contraindications": False, "high_risk_flag": False},
    )
    assert safety_resp.status_code == 200

    # 4. Submit 3 consecutive daily check-ins (cold-start -> sklearn_xgboost_hybrid)
    start_day = date.today() - timedelta(days=2)
    last_rec_id = None
    for offset in range(3):
        resp = client.post(
            "/api/v1/checkins",
            json={
                "checkin_date": (start_day + timedelta(days=offset)).isoformat(),
                "sleep_hours": 4,
                "sleep_quality": 4,
                "energy": 4,
                "focus": 4,
                "anxiety": 2,
            },
        )
        assert resp.status_code == 201
        payload = resp.json()
        assert payload["recommendation"]["safety_decision"] == "ALLOW"
        last_rec_id = payload["recommendation"]["id"]
        if offset < 2:
            assert payload["pattern"]["shap_summary_json"]["model_mode"] == "heuristic_cold_start"
        else:
            assert payload["pattern"]["shap_summary_json"]["model_mode"] == "sklearn_xgboost_hybrid"

    # 5. Dashboard Verification
    dash_resp = client.get("/api/v1/dashboard")
    assert dash_resp.status_code == 200
    dash = dash_resp.json()
    assert dash["streak_count"] == 3
    assert len(dash["trends_7d"]["dates"]) == 3
    assert dash["baseline"]["pss10_score"] == 19
    assert dash["latest_recommendation"]["id"] == last_rec_id

    # 6. Feedback Validation & Submission
    bad_fb = client.post(
        f"/api/v1/recommendations/{last_rec_id}/feedback",
        json={"user_feedback": 4},
    )
    assert bad_fb.status_code == 422

    ok_fb = client.post(
        f"/api/v1/recommendations/{last_rec_id}/feedback",
        json={"user_feedback": 3},
    )
    assert ok_fb.status_code == 200
    assert ok_fb.json()["user_feedback"] == 3
