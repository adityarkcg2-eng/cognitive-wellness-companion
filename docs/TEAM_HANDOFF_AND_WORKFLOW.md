# Team Handoff & Engineering Workflow Guide
**Project:** Cognitive Focus & Wellness Companion (**Succeed International LLC × HITAM**)  
**Audience:** 15-Member Student Engineering Team (AI/ML/DS, Backend, Frontend/UI, DevOps/QA)

> **Non-Diagnostic Guardrail (Read First):** This app is a **student cognitive focus & wellness self-management companion**. It is **not** a medical device, clinical assessment, diagnostic tool, or treatment system. Never use terms like *diagnose, treat, cure, prescribe, disorder,* or *therapy* in code, prompts, comments, or UI.

---

## 1. Clone & Verify Locked Environment (Windows)

### Locked Stack Versions
| Tool | Locked Version | Verification Command |
| :--- | :--- | :--- |
| **OS** | Windows 10 / 11 (PowerShell) | `winver` |
| **Python** | `3.13.2` | `python --version` |
| **PostgreSQL** | `17` (`localhost:5432`) | `Get-Service postgresql-x64-17` |
| **Flutter / Dart** | `3.50.1` / `3.14.0` | `flutter --version` |

### Clone the Repository
```powershell
git clone <YOUR_REPO_URL> cognitive-wellness-companion
cd cognitive-wellness-companion
```

---

## 2. Run PostgreSQL + FastAPI + Flutter Web in 5 Minutes

### Step 1 — Ensure PostgreSQL 17 Database Exists
Confirm `postgresql-x64-17` is running, then create `wellness_companion_db` (once):
```powershell
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -h localhost -p 5432 -c "CREATE DATABASE wellness_companion_db;"
```

### Step 2 — Setup & Start FastAPI Backend (Terminal 1)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env   # Skip if backend/.env already exists
alembic upgrade head
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
- Swagger UI: `http://localhost:8000/docs`
- Health Check: `http://localhost:8000/api/v1/health`
- Run backend tests anytime: `pytest -v`

### Step 3 — Start Flutter Web in Chrome (Terminal 2)
*(If Flutter is installed at `C:\src\flutter\flutter\bin` and not on your global `PATH`, prepend it first.)*
```powershell
$env:Path = "C:\src\flutter\flutter\bin;" + $env:Path
cd frontend
flutter pub get
flutter analyze
flutter run -d chrome --web-port=8080
```
- Click **"Continue as Demo Student (`demo_student_001`)"** on `/login` (`USE_MOCK_AUTH=true` & `USE_MOCK_LLM=true` work with zero external keys).

### Step 4 — Run Starter ML Pipeline (Optional, Terminal 3)
```powershell
backend\.venv\Scripts\python.exe ml\generate_synthetic_data.py
backend\.venv\Scripts\python.exe ml\train_baseline_model.py
```

---

## 3. Sub-Team Module Ownership & Next Tasks

Keep strict folder boundaries per [GEMINI.md](../GEMINI.md):

### 1) AI / ML / Data Science Team (`/ml` + `backend/app/services/`)
- **Owned Files:** `ml/*`, `backend/app/services/feature_engine.py`, `ml_engine.py`, `rag_llm_service.py`
- **Next Tasks:**
  1. Expand `ml/generate_synthetic_data.py` with additional exam-cycle & weekend recovery scenarios.
  2. Train XGBoost + SHAP models in `/ml` and wire the exported artifact into `MLEngine.predict` while keeping the `StructuredInsightVector` Pydantic contract unchanged.
  3. Build the `PyMuPDF` (`fitz`) + `pgvector` ingestion script in `/ml` to index vetted student wellness PDFs into PostgreSQL and replace the placeholder hook in `RagLlmService.retrieve_practice_context`.
  4. **Rule:** Never touch or bypass `SafetyGate` (`backend/app/services/safety_gate.py`).

### 2) Backend Team (`/backend`)
- **Owned Files:** `backend/app/api/`, `backend/app/core/`, `backend/app/models/`, `backend/app/schemas/`, `backend/alembic/`, `backend/tests/`
- **Next Tasks:**
  1. Add `/api/v1/checkins/history` (paginated) and `/api/v1/profile` read endpoints without breaking existing v1 schemas.
  2. Test real Firebase Admin SDK token verification by toggling `USE_MOCK_AUTH=false` with a local (git-ignored) service account JSON.
  3. Test live Gemini / Claude narrative generation with `USE_MOCK_LLM=false` and verify non-diagnostic output guardrails.
  4. **Rule:** Every model change requires a new `alembic revision --autogenerate` migration and `pytest -v` must pass 100%.

### 3) Frontend / UI Team (`/frontend`)
- **Owned Files:** `frontend/lib/*`, `frontend/test/*`, `frontend/web/*`
- **Next Tasks:**
  1. Write Flutter widget & unit tests in `frontend/test/` (slider bounds, offline cache fallback, safety-blocked recommendation UI).
  2. Wire `firebase_auth` in `LoginScreen` when Team Lead enables Firebase project config (`USE_MOCK_AUTH=false`).
  3. Polish responsive tablet/mobile layouts, accessibility labels, and `fl_chart` interactive tooltips on `DashboardScreen`.
  4. **Rule:** Always call `/api/v1/...` via `WellnessApiClient` — never embed DB credentials or LLM keys in Dart.

### 4) DevOps & QA Team (`/docs` + Root Config + CI)
- **Owned Files:** `.github/workflows/`, `docs/`, verification & environment checklists
- **Next Tasks:**
  1. Add GitHub Actions CI running `pytest -v` (`/backend`) and `flutter analyze` + `flutter build web` (`/frontend`) on every PR to `dev`.
  2. Document `pgvector` extension setup on PostgreSQL 17 and team `.env` onboarding checklist in `/docs`.
  3. Run end-to-end smoke tests across all 6 screens + PostgreSQL persistence before each sprint demo.

---

## 4. Git Branching & PR Workflow (`main → dev → feature/*`)

1. **Protected Branches:**
   - `main` — Demo-ready, Team Lead merge only.
   - `dev` — Integration branch; PRs merge here after review & passing checks.
2. **Feature Branch Naming:**
   ```powershell
   git checkout dev
   git pull origin dev
   git checkout -b feature/<subteam>-<short-task>
   # Examples:
   # feature/ml-xgboost-shap
   # feature/backend-history-endpoint
   # feature/frontend-widget-tests
   # feature/devops-ci-workflow
   ```
3. **Before Opening a PR:**
   - Never commit `.env`, `*.json` Firebase keys, or API tokens (`git status` check).
   - Backend changes: run `pytest -v` and `alembic upgrade head`.
   - Frontend changes: run `flutter analyze` (`0 issues`) and `flutter build web`.

---

## 5. Antigravity & AI Assistant Prompting Rules

Every teammate using Antigravity or another AI coding assistant **must** enforce [GEMINI.md](../GEMINI.md):
1. **Start prompts with context & boundaries:** e.g. *"Follow `GEMINI.md`. Work only inside `/frontend`. Do not alter `/api/v1` request schemas."*
2. **Non-diagnostic framing:** Reject any generated copy containing clinical/diagnostic claims.
3. **Fail-closed safety:** Never ask an AI to skip, mock out, or weaken `SafetyGate`.
4. **Verify after every AI edit:** Always run `pytest -v` (backend) or `flutter analyze` (frontend) before committing.
