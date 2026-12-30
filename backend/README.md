# 🚆 RailOpt AI Backend

### Decision Support System for Real-Time Railway Traffic Control

[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0+-D71F00?style=flat&logo=sqlalchemy&logoColor=white)](https://www.sqlalchemy.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15+-4169E1?style=flat&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Alembic](https://img.shields.io/badge/Alembic-1.13+-red?style=flat)](https://alembic.sqlalchemy.org/)

---

## 📌 Architectural Overview

The **RailOpt AI Backend** is an advisory Decision Support System (DSS) engineered for railway traffic management and operations dispatch rooms.

> [!IMPORTANT]
> **Advisory-Only Safety Directive**  
> This system is strictly advisory. It computes heuristic precedence recommendations, evaluates downstream what-if timetable impacts, and displays synthetic delay predictions. **It never issues direct signalling, interlocking, or automated train-control commands.** Every intervention requires human traffic controller validation (`ACCEPT`, `MODIFY`, or `OVERRIDE`).

---

## Windows setup from the Git root

Install Python 3.12 and use its executable below. The recorded environment uses 3.12.6. Use a new environment on a fresh checkout. Keep existing local environments intact.

~~~powershell
Set-Location backend
python -m venv .venv312
.\.venv312\Scripts\Activate.ps1
python -m pip install -r requirements-dev.lock
python -m pytest -q
~~~

Use requirements.lock for runtime only. The current workspace environment was created with uv. To synchronize it use uv pip install --python .venv312/Scripts/python.exe -r requirements-dev.lock. Keep both lockfiles synchronized with requirements.txt and requirements-dev.txt.

## Start a new local dataset

Use a new database path. Do not overwrite an existing .env. Explicit relative SQLite paths are relative to the working directory. Startup no longer creates schema implicitly.

~~~powershell
$env:DATABASE_URL = 'sqlite:///./development.sqlite'
python -m alembic upgrade head
python seed.py
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
~~~

Each seed.py run appends a new scenario without generating legacy recommendations or decisions. Alternatively log in and POST /api/v1/scenarios. See [scenario schema](../docs/SCENARIO_SCHEMA.md). The current dashboard remains on the historical dataset. Never run historical downgrade scripts against application data.

## 🔍 Verification & Health Check Endpoints

| Endpoint | Method | Description |
| :--- | :--- | :--- |
| **`GET /api/health`** | `GET` | Centralized system health & database probe |
| **`GET /health`** | `GET` | Root health check |
| **`GET /docs`** | `GET` | Interactive Swagger UI API documentation |
| **`GET /redoc`** | `GET` | ReDoc API specification |
| **`WS /ws`** | `WebSocket` | Real-time telemetry & conflict broadcast socket |

---

## Controller access

Register a new controller in development. Public registration is disabled in production. Use a separately provisioned controller account there. Set ENVIRONMENT=production and supply an independent random JWT_SECRET of at least 32 characters. Development generates an ephemeral key when the configured key is missing or rejected.

The reserved legacy demo login is disabled by default. Only explicit development mode with ENABLE_DEMO=true and a private DEMO_PASSWORD of 12 to 72 bytes permits demo provisioning. Existing account hashes are never overwritten. Keep credentials out of browser code and version control.

## 🧪 Running Automated Test Suites

Inside `backend/` with the virtual environment activated:

```bash
# 1. REST API & WebSocket integration contract tests
python test_api.py

# 2. NetworkX conflict detection unit tests
python test_conflicts.py

# 3. Optimization heuristic validation tests
python test_optimizer.py

# 4. What-if simulation engine tests
python test_simulation.py
```

