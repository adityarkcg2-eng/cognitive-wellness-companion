# GEMINI.md — Master Engineering & AI Coding Rules
**Project:** Cognitive Focus & Wellness Companion (Succeed International LLC × HITAM)  
**Purpose:** Version-locked walking skeleton & coding governance for the 16-member engineering team.

---

## 1. Non-Diagnostic & Safety Guardrails (NON-NEGOTIABLE)
1. **Non-Diagnostic Scope:** This application is a **student cognitive focus & wellness self-management companion**. It is **NOT** a medical device, clinical assessment, diagnostic tool, or treatment system.
   - **Never** use diagnostic, clinical, or curative claims (e.g., "diagnose", "treat", "cure", "prescribe", "disorder", "therapy") in code, comments, docstrings, LLM prompts, or UI copy.
   - Frame all outputs as **self-reflection, focus habits, sleep hygiene, and wellness routines**.
2. **Fail-Closed Safety Gate:**
   - The deterministic Python `SafetyGate` (`backend/app/services/safety_gate.py`) **always** runs *before* any recommendation is released to the user.
   - If a student's `safety_screens` record is missing (`None`), the gate **must fail closed** (`BLOCK`) and prompt the student to complete the safety screen.
   - If `high_risk_flag` is `True`, the gate **must override** ML/LLM output and return verified campus/national support contacts.
   - If `has_contraindications` is `True`, restrict practice selection to gentle, non-breath-hold, low-intensity practices only (`CAUTION`).
3. **Consent Privacy:**
   - Store **only** the external Google Form `consent_ref_id` in `users.consent_ref_id`. Never store raw consent form text or sensitive clinical narratives in the database.

---

## 2. Locked Environment & Tech Stack
Do **not** introduce unapproved frameworks, ORMs, or runtime versions without Team Lead approval.

| Layer | Locked Versions & Tools |
| :--- | :--- |
| **OS / Python** | Windows 11/10, Python `3.13.2` |
| **Database** | PostgreSQL `17` (`localhost:5432`, db: `wellness_companion_db`) |
| **Backend** | FastAPI, Uvicorn, Pydantic v2, SQLAlchemy `2.x` (mapped_column style), Alembic, Psycopg (`v3`), Firebase Admin SDK, Pytest, HTTPX |
| **AI / ML** | Pandas, NumPy, Scikit-learn, XGBoost, SHAP, PyMuPDF (`fitz`) — with modular interfaces for `pgvector` RAG & Claude/Gemini APIs |
| **Frontend** | Flutter Stable `3.50.1` / Dart `3.14.0` (Flutter Web / Chrome target first), `go_router`, `flutter_riverpod`, `dio`, `fl_chart`, `flutter_secure_storage`, `shared_preferences` |

---

## 3. Repository Folder Boundaries
All contributors and AI assistants must respect strict directory ownership:

- `/backend` — FastAPI app, SQLAlchemy 2.x models, Alembic migrations, Pydantic v2 schemas, deterministic services (`feature_engine`, `ml_engine`, `safety_gate`, `rag_llm_service`), and Pytest suite.
  - **Rule:** No Flutter/Dart code or raw ML training notebooks inside `/backend`.
- `/frontend` — Flutter Web / Mobile client (Riverpod state, GoRouter navigation, Dio API client).
  - **Rule:** Never bypass `/api/v1/...` or embed database credentials/LLM API keys in Flutter.
- `/ml` — Offline model training scripts, SHAP evaluation, PDF ingestion (`PyMuPDF`), and `pgvector` indexing pipelines.
  - **Rule:** Exported artifacts/interfaces must conform to `StructuredInsightVector` in `backend/app/schemas/wellness.py`.
- `/docs` — Architecture decision records (ADRs), API specs, and onboarding runbooks.

---

## 4. API Contract & Version-Sync Policy
1. **Versioned Routes:** Every backend endpoint lives under `/api/v1/...`. Never make breaking changes to existing v1 request/response schemas; add optional fields or bump to `/api/v2/...` after coordinating with Frontend.
2. **Schema-First Validation:**
   - All 5 daily check-in metrics (`sleep_hours`, `sleep_quality`, `energy`, `focus`, `anxiety`) are strictly validated as integers **`1` to `5`**.
   - Feedback ratings (`user_feedback`) are strictly validated as integers **`1` to `3`**.
3. **Auth & Mock Mode Parity:**
   - Local development runs with `USE_MOCK_AUTH=true` (resolving to `demo_student_001`) and `USE_MOCK_LLM=true`.
   - Production/staging flips `USE_MOCK_AUTH=false` and `USE_MOCK_LLM=false` via `.env` without modifying business logic.
4. **Dependency Sync:**
   - Any change to `backend/requirements.txt` must remain compatible with Python `3.13.2` and be verified with `pytest` before merging.
   - Any model change in `backend/app/models/` requires a corresponding Alembic migration in `backend/alembic/versions/`.

---

## 5. Code Quality Standards for AI Assistants & Teammates
- Keep functions small, typed (Python 3.13 type hints), and single-purpose.
- Never duplicate safety logic or bypass `SafetyGate`.
- Never commit `.env` files, Firebase service account JSON keys, or real API keys.
- Every PR touching `/backend` must pass `pytest` cleanly.
