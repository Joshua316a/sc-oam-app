# Backend Architecture — FastAPI

Overview of the backend architecture, designed for maintainability, testability, and database pluggability.

## 🏗️ High-Level Design

```
sc-oam-app Backend
┌─────────────────────────────────────────┐
│            FastAPI Application           │
│  (app.py + api/routes/ + api/models/)    │
├─────────────────────────────────────────┤
│          Database Abstraction Layer       │
│  (SQLAlchemy models + session management)│
├─────────────────────────────────────────┤
│              API Endpoints               │
│  (CRUD, crafting, warehouse, hangar)     │
├─────────────────────────────────────────┤
│             Configuration & Utilities     │
│  (.env, pyproject.toml, requirements)    │
└─────────────────────────────────────────┘
```

## 🐍 Python Package Structure

```
sc-oam-app/
├── app.py                          # FastAPI entry point
├── api/
│   ├── __init__.py                 # Package init, API router inclusion
│   ├── api.py                      # Route definitions (blueprints, crafting, etc.)
│   ├── models/                     # SQLAlchemy model definitions
│   │   ├── base.py                 # Base class, common columns
│   │   ├── blueprint.py            # Blueprint SQL model
│   │   ├── crafting.py             # Crafting result model
│   │   ├── warehouse.py            # Inventory item model
│   │   └── hangar.py               # Vessel model
│   ├── schemas/                    # Pydantic schemas (API input/output)
│   │   ├── blueprints.py           # Blueprint Pydantic models
│   │   ├── crafting.py             # Crafting Pydantic models
│   │   ├── warehouse.py            # Warehouse Pydantic models
│   │   └── hangar.py               # Hangar Pydantic models
│   └── routes/                     # FastAPI Router modules
│       ├── __init__.py             # Router inclusion in app
│       ├── blueprints.py           # Blueprint CRUD endpoints
│       └── crafting.py             # Crafting quality endpoints
├── core/                           # Core configuration
│   ├── config.py                   # Settings, environment variables
│   ├── security.py                 # JWT auth (planned)
│   └── database.py                 # SQLAlchemy engine & session
├── models/                         # SQLAlchemy ORM models
│   ├── __init__.py
│   ├── base.py                     # Base model with id, timestamps
│   ├── blueprint.py                # Blueprint table definition
│   ├── crafting.py                 # Crafting result table
│   ├── warehouse.py                # Inventory table
│   └── hangar.py                   # Fleet vessel table
├── tests/                          # Test suite
│   ├── api/
│   │   ├── test_blueprints.py
│   │   └── test_crafting.py
│   └── web/                        # (React component tests)
├── requirements.txt                # Runtime dependencies
├── requirements-dev.txt            # Dev dependencies (ruff, black, pytest)
└── pyproject.toml                  # Project config (ruff, black, pytest)
```

## 🗄️ Database Pluggability — SQLite → PostgreSQL

### Design Goal

The database layer is abstracted so the same API code works with **SQLite** (local development) or **PostgreSQL** (VPS/containers) without code changes.

### Implementation Approach

| Component | SQLite | PostgreSQL |
|-----------|--------|------------|
| **Engine Creation** | `create_engine("sqlite:///./database.db")` | `create_engine("postgresql://user:pass@host:port/db")` |
| **Session Local** | `sessionmaker(autocommit=False, autoflush=False, bind=engine)` | Same, different bind |
| **Models** | SQLAlchemy `Table` or `Mapper` | Same class definitions |
| **Migrations** | Alembic not needed (SQLite creates on startup) | **Alembic** for schema versioning |
| **Data Types** | `Integer`, `String`, `Float`, `Boolean` | Same + `UUID`, `JSONB`, `ARRAY` |
| **Connection Pool** | `NullPool` (SQLite) | `StaticPool` or `QueuePool` (PostgreSQL) |

### `core/database.py` — Core Module

```python
"""
Database layer — pluggable SQLite ↔ PostgreSQL.

Default: SQLite for local development.
Production: Configure DATABASE_URL via .env to use PostgreSQL.
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from pydantic import BaseModel
from typing import Generator

# ── Environment ─────────────────────────────────────────────
# Read from .env: DATABASE_URL="sqlite:///./database.db"
#             or DATABASE_URL="postgresql://user:pass@host:port/db"
import os
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./database.db")

# ── Engine ──────────────────────────────────────────────────
# SQLite uses connect_args for thread safety; PostgreSQL uses pool
if DATABASE_URL.startswith("sqlite"):
    engine = create_engine(
        DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=None,  # NullPool for SQLite
    )
else:
    engine = create_engine(
        DATABASE_URL,
        pool_size=5,
        max_overflow=10,
        echo=False,  # Set True for SQL debugging
    )

# ── Session ────────────────────────────────────────────────
SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)

# ── ORM Base ────────────────────────────────────────────────
Base = declarative_base()

# ── Dependency ────────────────────────────────────────────────
def get_db() -> Generator:
    """FastAPI dependency that yields a DB session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

### SQLAlchemy Models Example

```python
# models/blueprint.py
from datetime import datetime
from core.database import Base

class Blueprint(Base):
    __tablename__ = "blueprints"

    id = Column(Integer, primary_key=True, index=True)
    blueprint_id = Column(String, unique=True, index=True, nullable=False)
    bp_name = Column(String, nullable=False)
    category = Column(String, nullable=False)
    subcategory = Column(String, index=True)
    craft_type = Column(String, nullable=False)
    output_item_name = Column(String, nullable=False)
    quality_min = Column(Float, nullable=False, default=0.0)
    quality_max = Column(Float, nullable=False, default=0.0)
    craft_time_seconds = Column(Float, nullable=False, default=0.0)
    ilg_label = Column(String, nullable=False)
    owner_handle = Column(String, nullable=True)
    acquired_date = Column(String, nullable=True)  # ISO format date string
    is_learned = Column(Boolean, nullable=False, default=False)
    notes = Column(String, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
```

### Pydantic Schemas (API)

```python
# schemas/blueprints.py
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime

class BlueprintBase(BaseModel):
    blueprint_id: str = Field(..., min_length=1, max_length=50)
    bp_name: str = Field(..., min_length=1, max_length=100)
    category: str = Field(..., min_length=1, max_length=50)
    subcategory: str = Field(default="uncategorized", max_length=50)
    craft_type: str = Field(..., min_length=1, max_length=50)
    output_item_name: str = Field(..., min_length=1, max_length=100)
    quality_min: float = Field(ge=0, le=1000)
    quality_max: float = Field(ge=0, le=1000, gt="quality_min")
    craft_time_seconds: float = Field(ge=0)
    ilg_label: str = Field(..., min_length=1, max_length=100)

    class Config:
        from_attributes = True  # Enable ORM mode


class BlueprintCreate(BlueprintBase):
    """Fields required for CREATE operation."""
    owner_handle: Optional[str] = Field(default="", max_length=50)
    acquired_date: Optional[str] = Field(default="", max_length=20)  # ISO format
    is_learned: bool = Field(default=False)
    notes: Optional[str] = Field(default=None, max_length=500)


class BlueprintUpdate(BaseModel):
    """Fields for UPDATE operation — all optional."""
    bp_name: Optional[str] = Field(default=None, max_length=100)
    quality_min: Optional[float] = Field(default=None, ge=0, le=1000)
    quality_max: Optional[float] = Field(default=None, gt="quality_min", le=1000)
    notes: Optional[str] = Field(default=None, max_length=500)
    is_learned: Optional[bool] = Field(default=None)


class BlueprintResponse(BlueprintCreate):
    """Full response including database-generated fields."""
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
```

### API Route Using Dependency

```python
# api/routes/blueprints.py
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from core.database import get_db, Base, Blueprint as BlueprintModel
from schemas.blueprints import BlueprintCreate, BlueprintUpdate, BlueprintResponse

router = APIRouter(prefix="/blueprints", tags=["blueprints"])


@router.post("/", response_model=BlueprintResponse, status_code=201)
async def create_blueprint(
    blueprint_in: BlueprintCreate,
    db: Session = Depends(get_db),
) -> BlueprintResponse:
    """Create a new blueprint entry."""
    # Check for duplicate blueprint_id
    existing = db.query(BlueprintModel).filter(
        BlueprintModel.blueprint_id == blueprint_in.blueprint_id
    ).first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Blueprint with id '{blueprint_in.blueprint_id}' already exists",
        )

    # Build ORM model from Pydantic schema
    blueprint_dict = blueprint_in.model_dump(exclude_unset=False)
    db_blueprint = BlueprintModel(**blueprint_dict)

    # Persist to database
    db.add(db_blueprint)
    db.commit()
    db.refresh(db_blueprint)

    return db_blueprint
```

### Switching from SQLite to PostgreSQL

#### Step 1: Update `.env`

```env
# Before (SQLite - default)
DATABASE_URL="sqlite:///./database.db"

# After (PostgreSQL)
DATABASE_URL="postgresql://oam_user:secret_password@db-host.example.com:5432/sc_oam_db"
```

#### Step 2: Ensure PostgreSQL is Running

```bash
# Docker Compose (if using)
docker-compose up -d db

# Or start PostgreSQL directly
# brew services start postgresql (macOS)
# sudo service postgresql start (Ubuntu)
# pg_ctlcluster 15 main start (Ubuntu 20.04+)
```

#### Step 3: Create Database

```bash
# Using psql
createdb sc_oam_db

# Or via SQL
psql -c "CREATE DATABASE sc_oam_db OWNER oam_user;"
```

#### Step 4: Run Migrations (Alembic)

```bash
# Initialize Alembic (one-time)
alembic init migrations

# Create initial migration
alembic init

# Generate migration from models
alembic revision --autogenerate -m "Initial schema"

# Apply migration
alembic upgrade head

# Or using FastAPI startup (auto-create for SQLite, manual for PostgreSQL)
```

#### Step 5: Verify

```bash
# Health check should work
curl http://127.0.0.1:8000/api/health

# API endpoints should function with PostgreSQL data
curl http://127.0.0.1:8000/api/blueprints/
```

## 🔒 Security Considerations

| Area | Best Practice |
|------|--------------|
| **Secret Management** | Never hardcode secrets — use `.env` + `.gitignore` |
| **CORS** | Restrict `BACKEND_CORS_ORIGINS` for production |
| **HTTPS** | Use a reverse proxy (nginx, Traefik) in production |
| **Database Auth** | Use strong passwords, limit user permissions |
| **Input Validation** | Rely on Pydantic schemas for all API input |
| **Error Handling** | Don't expose stack traces to clients (`debug=False` in prod) |
| **Dependency Scanning** | Dependabot alerts → update promptly |

### Authentication Endpoints

The backend implements three-tier authentication:

| Tier | Method | Endpoints |
|------|--------|-----------|
| **User** | Google OAuth | `GET /api/auth/google/login`, `GET /api/auth/google/callback` |
| **Admin** | Internal OS account | `POST /api/auth/local_admin/login` (default: `OAMadmin` / `0AM@dm1n`) |
| **RSI** | Google OAuth or Username/Password | `GET /api/auth/rsi/login`, `GET /api/auth/rsi/callback`, `POST /api/auth/rsi/login`, `POST /api/auth/rsi/logout` |

Additional auth endpoints:
- `GET /api/auth/status` — Check auth status across all tiers
- `GET /api/auth/config/google-credentials` — Get masked OAuth credentials
- `POST /api/auth/config/google-credentials` — Store OAuth credentials in vault
- `POST /api/auth/config/rsi-credentials` — Store RSI credentials in vault
- `GET /api/auth/rsi/hangar` — Get RSI pledge hangar data

**Google OAuth credentials** are configured via environment variables (`GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`) or stored in the encrypted TokenVault via the Settings UI. The vault takes priority over `.env` values.

**Redirect URI:** Must match exactly what's registered in Google Cloud Console. Default is `http://localhost:8000/api/auth/google/callback`.

**Callback flow:** On successful OAuth, the backend redirects to `http://localhost:3000/auth/callback?auth_tier=<tier>&user=<json-encoded>`, where the frontend parses the auth data and stores the session in `localStorage`.

## 🤖 Agent Registration & Autodiscovery

The backend implements an agent registry that enables agents (core, gameagnt, web, and custom types) to self-register and be discovered by the Core backend and frontend Settings UI.

### How Autodiscovery Works

1. **Agent starts** → `OAMBaseAgent.start()` calls `_register_with_core()`
2. **POSTs to Core** → `POST /api/agents/register` with agent details (type, role, host, port, capabilities)
3. **Core stores** → Agent info kept in memory + persisted to disk (`~/.config/sc-oam-app/agents/registry.json`)
4. **Heartbeats** → Agent sends periodic heartbeats via `PUT /api/agents/{agent_id}/heartbeat` (default every 30s)
5. **Frontend discovers** → Settings UI calls `GET /api/agents/list` to display all discovered agents
6. **Stale detection** → Agents that stop heartbeating for >90s show as "stale" in the list

### Agent Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `POST /api/agents/register` | POST | Agent self-registers with Core backend |
| `GET /api/agents/list` | GET | List all registered agents with status |
| `GET /api/agents/{agent_id}` | GET | Get details of a specific agent |
| `PUT /api/agents/{agent_id}/heartbeat` | PUT | Agent keep-alive heartbeat |
| `DELETE /api/agents/{agent_id}` | DELETE | Deregister an agent (called on shutdown) |
| `GET /api/agents/discover` | GET | Manual discovery scan with active/stale counts |

### Agent Registration Request Body

```json
{
  "agent_id": "monitoring-01",
  "agent_type": "monitoring",
  "agent_role": "monitor",
  "deploy_env": "qa",
  "host": "127.0.0.1",
  "port": 8000,
  "version": "0.1.0",
  "status": "running",
  "capabilities": ["monitoring", "health-checks"],
  "metadata": {}
}
```

### Agent List Response

```json
{
  "agents": [
    {
      "agent_id": "monitoring-01",
      "agent_type": "monitoring",
      "agent_role": "monitor",
      "deploy_env": "qa",
      "host": "monitoring-agent",
      "port": 8000,
      "version": "0.1.0",
      "status": "running",
      "capabilities": ["monitoring", "health-checks"],
      "metadata": {},
      "registered_at": 1795506189.9409022,
      "last_heartbeat": 1795506189.9409032,
      "machine_id": "abc123def456",
      "short_name": "GameAgent-def45678",
      "db_username": "agent_def45678",
      "db_password": "239de6cdb5c72147ba12239185602a9c",
      "db_schema": "agent_def45678"
    }
  ],
  "total": 1
}

### Agent Database Credentials (PostgreSQL Multi-Tenancy)

Each Game Agent receives a dedicated PostgreSQL role and schema at registration, enabling cross-agent data consumption (e.g., Fleet Manager and Warehouse Manager querying a Game Agent's extracted data directly via PostgreSQL).

#### Credential Creation

On `POST /api/agents/register`, Core:
1. Derives a short suffix from the agent's UUID5 GUID (last 8 characters)
2. Creates a PostgreSQL role: `agent_<suffix>` with LOGIN + derived password
3. Creates a PostgreSQL schema: `agent_<suffix>` owned by that role
4. Returns `db_username`, `db_password`, and `db_schema` in the registration response

**Credential format:**
| Field | Example | Description |
|-------|---------|-------------|
| `db_username` | `agent_def45678` | PostgreSQL role name |
| `db_password` | `239de6cdb5c72147ba12239185602a9c` | SHA-256 derived (machine_id + agent_id) |
| `db_schema` | `agent_def45678` | Schema owned by the role |

**Deterministic:** Same host/machine-id always generates the same role/schema/password. Agent can still operate via HTTP API even if DB credential creation fails.

#### Accessing Agent Data from Other Agents

Fleet Manager, Warehouse Manager, and other agents can query a Game Agent's schema directly:
```sql
-- Connect as the target agent's role
SET ROLE agent_def45678;
SET search_path TO agent_def45678;

-- Query extracted data
SELECT * FROM raw_entries LIMIT 100;
SELECT * FROM parsed_content WHERE content_type = 'xml' LIMIT 50;
```

#### Safe Identifier Quoting

Role names and schema names cannot be parameterized in psycopg2. The backend uses `psycopg2.sql` for safe identifier quoting:
```python
from psycopg2 import sql
cur.execute(
    sql.SQL('CREATE SCHEMA IF NOT EXISTS {} AUTHORIZATION {}').format(
        sql.Identifier(schema_name),
        sql.Identifier(username)
    )
)
```

### Extraction Job Progress Tracking

Extraction jobs report real-time progress back to Core via `POST /agents/jobs/{job_id}/status`, called by the Game Agent during extraction:

| Field | Type | Description |
|-------|------|-------------|
| `progress` | float (0-100) | Overall extraction percentage |
| `current_phase` | string | Current phase (e.g., "Processing: Data.p4k") |
| `files_processed` | int | Number of p4k files completed |
| `total_files` | int | Total p4k files to process |
| `databases_created` | list | Database paths created |
| `record_counts` | dict | Records per category |

**Progress reporting flow:**
1. Frontend creates extraction job via `POST /api/agents/{agent_id}/extract` → job status = `pending`
2. Game Agent polls `GET /{agent_id}/extract-pending` → discovers pending job
3. Agent marks job as `running` with `progress: 0`
4. Pipeline reports progress after each p4k file is committed (every 10,000 records) → `POST /agents/jobs/{job_id}/status`
5. UI job log table shows real-time progress bar with percentage and current phase
6. Agent marks job as `completed` or `failed` with final `record_counts`

**Pipeline intra-file logging** (visible in container logs):
```
📦 Processing Data.p4k: 10000/1500000 entries (0.7% overall)
📦 Processing Data.p4k: 20000/1500000 entries (1.3% overall)
```

**Pause at Phase Transition:** Controlled via `PUT /api/agents/{agent_id}/config` with `pause_at_transition`. When enabled, the pipeline pauses at each section boundary waiting for the `.pause_extraction` flag file to be removed. State persists in PostgreSQL (`agent_configs` table).

### Game Agent Registration Stability & Job Recovery

#### Problem

The Game Agent was intermittently losing registration with Core (heartbeat 404 every ~30 seconds, causing constant re-registration loops). Root cause was inconsistent state in Core's in-memory `_agents` registry — jobs stuck in `"running"` status after agent crashes were never retried because the agent only queries for `"pending"` jobs.

#### Fixes

| Fix | Location | Description |
|-----|----------|-------------|
| **Core debug logging** | `api/routes/agents.py` | Added logging to `_save_registry()`, `_load_registry()`, `_prune_stale_agents()`, `register_agent()`, `agent_heartbeat()`, `deregister_agent()`, `system_reset()` to track agent state changes |
| **Job auto-recovery** | `agents/game_agent/game_agent.py` | On startup, transitions `running` jobs older than 30 minutes back to `pending` for retry |
| **Stale lock cleanup** | `agents/game_agent/game_agent.py` | On startup, releases extraction locks where `released_at IS NULL` and `expires_at` has passed |
| **Stale job watcher** | `agents/game_agent/game_agent.py` | Every 30 seconds in run loop, fails `running` jobs older than 60 minutes with no progress update |
| **Job timeout** | `agents/game_agent/game_agent.py` | Stalled jobs marked `failed` with `error_message: "Job stalled for 3600s with no progress update"` |

#### Game Agent Startup Recovery Flow

1. `_recover_stuck_jobs(stale_seconds=1800)` — queries `extraction_jobs` for `status='running'` jobs older than 30 min, transitions them to `pending`
2. `_cleanup_stale_locks()` — queries `extraction_locks` for held-but-expired locks, releases them
3. `super().start()` — registers with Core via autodiscovery

#### Current State

The Game Agent maintains stable registration with heartbeats succeeding every 15 seconds with zero 404s.

#### API Endpoints for Job Recovery

| Endpoint | Method | Description |
|----------|--------|-------------|
| `POST /api/agents/{agent_id}/extract` | POST | Request extraction; response includes `database_exists`, `validate_correct` per phase |
| `DELETE /api/agents/jobs/{job_id}` | DELETE | Cancel a pending/running job; releases extraction lock if running |
| `PUT /api/agents/{agent_id}/config` | PUT | Set `pause_requested: true` to pause at next phase transition |
| `POST /api/agents/{agent_id}/resume` | POST | Clear pause flag, resume extraction |

---

### `.env` Template (continued)

```env
# Agent Configuration
OAM_AGENT=core                    # core, gameagnt, web, or custom
OAM_ROLE=primary                  # primary, extraction, frontend, or custom
OAM_AGENT_ID=                     # Unique ID (auto-generated if not set)
OAM_AGENT_HOST=                   # Auto-detected if not set
OAM_AGENT_PORT=8000               # Port agent listens on
OAM_CORE_BACKEND_URL=http://backend:8000/api
OAM_HEARTBEAT_INTERVAL=30         # Seconds between heartbeats

### `.env` Template (never commit)

```env
# ⚠️ This file is in .gitignore — never commit real values!
# Copy .env.example → .env and fill in real values

# Application
APP_NAME="sc-oam-app"
APP_VERSION="0.1.0"
DEBUG=False  # True for dev, False for prod

# Database
DATABASE_URL="postgresql://user:password@host:port/db"
# DEFAULT: "sqlite:///./database.db" (development only)

# Security
SECRET_KEY="your-256-bit-secret-here-must-be-32-chars"
ALGORITHM="HS256"
ACCESS_TOKEN_EXPIRE_MINUTES=30

# CORS
BACKEND_CORS_ORIGINS="http://localhost:3000,http://127.0.0.1:3000"
```
```


## 📦 Deployment Pipeline

| Stage | Tool/Service | Description |
|-------|--------------|-------------|
| **Local Dev** | `uvicorn`, `npm run dev` | FastAPI + Vite dev servers |
| **Docker** | `docker build`, `docker run` | Multi-stage container |
| **CI/CD** | GitHub Actions (`ci.yml`) | Lint + test on every PR |
| **Staging** | Docker Compose + test DB | Pre-production testing |
| **Production** | Docker + PostgreSQL + reverse proxy | Live deployment |

### GitHub Actions CI (Existing)

The `.github/workflows/ci.yml` already configured runs:

1. **Python lint/test** — ruff, black, isort, pytest on Python 3.10/3.11/3.12
2. **Node lint/test** — npm install, eslint, vitest on Node 20
3. **Build artifacts** — Python package build upload

### Release Process (Planned)

1. Feature complete on `develop`
2. Create release branch `release/vX.Y.Z`
3. Bump version in `pyproject.toml`
4. Run full test suite
5. `git tag -a vX.Y.Z -m "vX.Y.Z: summary"`
6. `git push origin release/vX.Y.Z && git push origin vX.Y.Z`
7. GitHub Action creates release (future enhancement)

## 🧪 Testing Strategy

| Level | Tool | Scope |
|-------|------|-------|
| **Unit** | pytest | Individual functions, model methods |
| **Integration** | pytest + TestClient | API endpoints with database |
| **API** | FastAPI TestClient | `/docs` auto-generated tests |
| **Frontend** | vitest + React Testing Library | Component rendering, user interactions |
| **E2E** | (planned) | Full user flows (Cypress/Playwright) |

### Sample API Test

```python
# tests/api/test_blueprints.py
from fastapi.testclient import TestClient
from main import app

def test_crud_lifecycle():
    client = TestClient(app)

    # Create
    bp = {
        "blueprint_id": "bp_test_001",
        "bp_name": "Test Blueprint",
        "category": "weapons",
        "subcategory": "missiles",
        "craft_type": "missile",
        "output_item_name": "missile",
        "quality_min": 500.0,
        "quality_max": 800.0,
        "craft_time_seconds": 30.0,
        "ilg_label": "Weapons/Missiles",
    }
    response = client.post("/api/blueprints/", json=bp)
    assert response.status_code == 201
    created = response.json()
    assert created["bp_name"] == "Test Blueprint"
    assert created["blueprint_id"] == "bp_test_001"
    bp_id = created["id"]

    # Read
    response = client.get(f"/api/blueprints/{bp_id}")
    assert response.status_code == 200
    assert response.json()["bp_name"] == "Test Blueprint"

    # Update
    response = client.put(
        f"/api/blueprints/{bp_id}",
        json={"quality_min": 600.0},
    )
    assert response.status_code == 200
    updated = response.json()
    assert updated["quality_min"] == 600.0

    # Delete
    response = client.delete(f"/api/blueprints/{bp_id}")
    assert response.status_code == 204

    # Verify deleted
    response = client.get(f"/api/blueprints/{bp_id}")
    assert response.status_code == 404
```

---

## PostgreSQL Access Management

Game Agents connect **directly** to PostgreSQL for high-performance data ingestion (millions of rows per build). Access is controlled via `pg_hba.conf` and can be managed at runtime via the backend API without restarting PostgreSQL.

### Modes

| Mode | Description | Use Case |
|------|-------------|----------|
| **Standard (Default)** | Any device on the LAN subnet (`192.168.1.0/24`) can connect | Simple trusted LAN |
| **Advanced** | Only specific IP addresses can connect | Higher security, known Game Agent IPs |

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `GET /api/database/config` | GET | Get current PostgreSQL access configuration |
| `POST /api/database/config` | POST | Set access mode and allowed IPs |
| `POST /api/database/reload` | POST | Signal PostgreSQL to reload `pg_hba.conf` |
| `POST /api/database/access-ips` | POST | Add a single IP to the allowed list |
| `DELETE /api/database/access-ips/{ip}` | DELETE | Remove a single IP from the allowed list |

### Example Usage

```bash
# Get current config
curl http://localhost:8000/api/database/config

# Switch to advanced mode with specific IPs
curl -X POST http://localhost:8000/api/database/config \
  -H "Content-Type: application/json" \
  -d '{"access_mode": "advanced", "allowed_ips": ["192.168.1.10", "192.168.1.11"]}'

# Reload PostgreSQL to apply
curl -X POST http://localhost:8000/api/database/reload

# Add another IP
curl -X POST http://localhost:8000/api/database/access-ips \
  -H "Content-Type: application/json" \
  -d '{"ip": "192.168.1.15"}'

# Remove an IP
curl -X DELETE http://localhost:8000/api/database/access-ips/192.168.1.11

# Reload again
curl -X POST http://localhost:8000/api/database/reload
```

For complete documentation, see **[PostgreSQL Access Management](../database/postgresql-access.md)**.
