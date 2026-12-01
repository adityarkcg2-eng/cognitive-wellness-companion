# Cognitive Focus & Wellness Companion
**Succeed International LLC × HITAM — Walking Skeleton & Baseline Foundation**

> **Non-Diagnostic Notice:** This application is a student cognitive focus and wellness self-management companion. It is **not** a medical device and does not provide medical diagnosis, clinical assessment, or treatment.

---

## Repository Structure

```text
cognitive-wellness-companion/
├── GEMINI.md               # Master AI & team engineering rules (stack, safety, boundaries)
├── README.md               # Windows setup & run guide
├── .gitignore
├── backend/                # FastAPI + SQLAlchemy 2.x + Alembic + ML/Safety/RAG pipeline
│   ├── alembic/            # Database migrations
│   ├── app/
│   │   ├── api/v1/         # Versioned REST endpoints (/api/v1/...)
│   │   ├── core/           # Settings, SQLAlchemy engine, Firebase/Mock auth
│   │   ├── models/         # PostgreSQL ORM models
│   │   ├── schemas/        # Pydantic v2 request/response contracts
│   │   └── services/       # FeatureEngine, MLEngine, SafetyGate, RagLlmService
│   ├── tests/              # Pytest verification suite
│   ├── .env.example
│   ├── .env                # Pre-configured local defaults (mock auth & mock LLM)
│   └── requirements.txt    # Python 3.13 pinned dependencies
├── frontend/               # Flutter 3.50.1 / Dart 3.14.0 (Web / Chrome first)
├── ml/                     # Offline training, SHAP analysis, PyMuPDF + pgvector scripts
└── docs/                   # Architecture docs & team runbooks
```

---

## Prerequisites (Locked Versions)
- **OS:** Windows 10/11 (PowerShell)
- **Python:** `3.13.2`
- **Database:** PostgreSQL `17` running on `localhost:5432`
- **Flutter:** Stable `3.50.1` / Dart `3.14.0` (for `/frontend` phase)

---

## Windows Quickstart — Backend (`/backend`)

### 1. Create the PostgreSQL 17 Database
Ensure the `postgresql-x64-17` Windows service is running, then create `wellness_companion_db` (skip if already created):

```powershell
# Using psql (adjust path if pgAdmin/PostgreSQL bin is not on PATH)
& "C:\Program Files\PostgreSQL\17\bin\psql.exe" -U postgres -h localhost -p 5432 -c "CREATE DATABASE wellness_companion_db;"
```

### 2. Create & Activate Python 3.13 Virtual Environment
From the repo root (`cognitive-wellness-companion`):

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 3. Verify Environment Variables
`backend/.env` is pre-configured for zero-key local execution:
- `USE_MOCK_AUTH=true` (authenticates as `demo_student_001`)
- `USE_MOCK_LLM=true` (uses deterministic safe practice generator)
- `DATABASE_URL=postgresql+psycopg://postgres:Serv%40r%23KRC2@localhost:5432/wellness_companion_db`

### 4. Run Alembic Database Migrations
```powershell
alembic upgrade head
```

### 5. Run the API Server
```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```
Open Swagger UI in Chrome: `http://localhost:8000/docs`  
Health check: `http://localhost:8000/api/v1/health`

### 6. Run the Pytest Verification Suite
```powershell
pytest -v
```

---

## End-to-End Smoke Flow (Mock Mode)
With `USE_MOCK_AUTH=true`, all protected endpoints accept requests without a Firebase token (or with any `Authorization: Bearer mock-token` header) and resolve to `demo_student_001`:
1. `GET /api/v1/health` — Verify API & DB connectivity
2. `POST /api/v1/onboarding` — Save student profile & external Google Form `consent_ref_id`
3. `POST /api/v1/baseline` — Submit Set B (`PSS-10`, `I-PANAS-SF`, `PSQI`) baseline responses
4. `POST /api/v1/safety` — Complete the wellness safety screen (required before recommendations unlock)
5. `POST /api/v1/checkins` — Log daily 1–5 sliders & run `FeatureEngine → MLEngine → SafetyGate → RagLlmService`
6. `GET /api/v1/dashboard` — Fetch baseline scores, 7-day trends, streak, latest pattern, and recommendation
7. `POST /api/v1/recommendations/{id}/feedback` — Submit helpfulness feedback (`1`–`3`)
