# sc-oam-app Architecture Overview

**Version:** 1.0  
**Date:** 2026-11-20  
**Status:** Complete  

---

## Overview

sc-oam-app (Star Citizen Organization Asset Manager) is a full-stack application for managing Star Citizen game assets, fleets, blueprints, extraction operations, and game data. The application consists of:

- **Frontend:** React + Vite + Tailwind CSS frontend
- **Backend:** FastAPI Python backend
- **Database:** PostgreSQL (production), SQLite (development)
* Database: PostgreSQL (production), SQLite (development)
* **Containerization:** Docker and Docker Compose
* **Authentication:** Local admin authentication, Google OAuth

## High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Client (Frontend)                        │
│  React + Vite + Tailwind CSS                                │
│  - MainCanvas (main layout container)                       │
│  • FeatureGrid (feature cards grid)                         │
│  • FeatureCard (individual feature cards)                   │
│  • ButtonGrid (3D button panel)                             │
│  • Header (branding, auth, settings)                        │
│  • Footer (status display, cycling info)                    │
│  • LogoCanvas (3D rotating planet logo)                     │
└─────────────────────────────────────────────────────────────┘
                            │
                            │ HTTP/JSON
                            ▼
┌─────────────────────────────────────────────────────────────┐
│                    Backend (FastAPI)                        │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────┐    │
│  │   Routes    │  │   Services  │  │   Core Lib     │    │
│  │   (API routes)│  │  (Business   │  │   (Core logic   │    │
│  │   endpoints   │  │   logic)    │  │   & models)       │    │
│  └─────────────┘  └─────────────┘  └─────────────────┘    │
│           │              │              │                    │
│           └─────────────┴─────────────────┴──────────────┘
│                           │
│                    ┌─────────────┐
│                    │   Database  │
│                    │   (PostgreSQL   │
│  ┌─────────────────────────────────────────────────────────────┐
│  │  Docker Compose (dev/qa/prod environments)                  │
│  └─────────────────────────────────────────────────────────────┘
```

## Core Components

### Backend (FastAPI)

| Component | Location | Purpose |
|-----------|----------|---------|
| API Routes | `api/routes/` | HTTP route handlers for all endpoints |
| Services | `api/services/` | Business logic layer |
| Core Lib | `core_lib/` | Core business logic and data models |
| Config | `config/` | Configuration settings |
| App Entry | `app.py` | FastAPI application factory |

### Frontend (React + Vite)

| Component | Location | Purpose |
|-----------|----------|---------|
| MainCanvas | `src/components/Layout/MainCanvas.tsx` | Main layout container |
| FeatureGrid | `web/src/components/FeatureGrid/FeatureGrid.tsx` | Feature cards grid |
| FeatureCard | `web/src/components/FeatureCard/FeatureCard.tsx` | Individual feature cards |
| ButtonGrid | `web/src/components/ButtonGrid/ButtonGrid.tsx` | 3D buttons panel |
| Header | `web/src/components/Layout/Header.tsx` | Header with branding and auth |
| Footer | `web/src/components/Layout/Footer.tsx` | Footer with cycling status |
| LogoCanvas | `web/src/components/LogoCanvas/LogoCanvas.tsx` | 3D rotating planet logo |
| SidebarPanel | `web/src/components/SidebarPanel/SidebarPanel.tsx` | Sidebar navigation |

### Database

| Component | Location | Purpose |
|-----------|----------|---------|
| PostgreSQL | `docker-compose.yml` | Production database (backend metadata + per-agent schemas) |
| SQLite | `web/` directory | Development database |
| SQLAlchemy | `api/core_lib/database.py` | Database models and ORM |
| Agent Schemas | `api/routes/agents.py` | Per-agent PostgreSQL schemas (`agent_<guid-suffix>`) |

**Per-Agent Database Tenancy:** Each Game Agent receives a dedicated PostgreSQL role (`agent_<guid-suffix>`) and schema (`agent_<guid-suffix>`) at registration. Credentials are deterministic (derived from machine_id + agent_id) and returned via `POST /api/agents/register` and `GET /api/agents/{agent_id}/config`. Other agents (Fleet Manager, Warehouse Manager) can query any Game Agent's schema directly via PostgreSQL.

---

## Reference DB UI (Control Pane — `/control`)

The Reference DB Control uses a **Control Menu layout** (hovering button + box menu popup) with database-focused commands:

| # | Command | Icon | Description |
|---|---------|------|-------------|
| 1 | Create Database | 🗄️ | Initiate extraction and populate a new reference database |
| 2 | Open Database | 📂 | Open an existing database for this session (read-only) |
| 3 | Close Database | 🔌 | Disconnect from the currently opened database |
| 4 | Enable/Disable Database | ⚡ | Manage database availability during Open |
| 5 | Delete Database | 🗑️ | Permanently delete database(s) |
| 6 | Backup | 💾 | Backup database to file |
| 7 | Restore | 📥 | Restore database from backup |
| 8 | Table Viewer | 🔍 | Browse table content of the open database |
| 9 | View Logs | 📋 | View extraction logs |
| 10 | Phase Status | 📊 | View extraction phase status log |

**Build Selection:** When an Environment is selected, the Build field is auto-populated as a read-only text box showing `{build_number} - {release_version} ({release_date})`. Each environment has exactly one build — no build dropdown needed.

**Agent Identification:** The Select Game Agent dropdown displays each agent as:
```
{short_name} • {host} ({deploy_env} v{version}) | machine: {machine_id[:8]}...
```
where `short_name` is `GameAgent-{last-8-chars-of-agent-GUID}`. This makes multiple Game Agents on different hosts distinguishable.

**Pause at Phase Transition:** Controlled via `PUT /api/agents/{agent_id}/config` with `pause_at_transition`. When enabled, the extraction pipeline pauses at each section boundary waiting for the `.pause_extraction` flag file to be removed. State persists in PostgreSQL (agent_configs table).

**Extraction Progress:** Jobs report progress via `POST /agents/jobs/{job_id}/status`:
- `progress` (0–100 percentage)
- `current_phase` (e.g., "Processing: Data.p4k")
- `files_processed` / `total_files`

The pipeline reports progress after each p4k file is committed to SQLite (every 10,000 records). The UI shows a real-time progress bar in the job log table.

---

## Key Design Decisions

### 1. Environment-Based Configuration

The application uses environment-specific configuration via `run.sh`:

- **Dev**: `./run.sh dev core --base-port 8000 --frontend-port 3000`
- **QA**: `./run.sh qa core --base-port 8000 --frontend-port 3000`
- **Prod**: `./run.sh prod core --base-port 8000 --frontend-port 3000`

Each environment uses a unique Docker compose project name (`sc-oam-app-dev`, `sc-oam-app-qa`, `sc-oam-app-prod`) to prevent container name conflicts.

### 2. Three-Tier Authentication

The application supports three authentication tiers:

1. **OS**: Operating system authentication
2. **Google**: Google OAuth authentication
3. **Local Admin**: Local admin username/password authentication

### 3. Feature-Based Architecture

Features are organized into categories:
- **Fleet**: Fleet management operations
- **Inventory**: Inventory management
- **Blueprints**: Blueprint management
- **Extraction**: Extraction operations

Each feature has its own endpoint and data model.

---

## Development Workflow

### Development Environment

```bash
# Start QA environment
./run.sh qa core --base-port 8000 --frontend-port 3000

# Access
# Backend: http://localhost:8000/health
# Frontend: http://localhost:3000/
# API Docs: http://localhost:8000/docs
```

### Production Environment

```bash
./run.sh prod core --base-port 8000 --frontend-port 3000
```

### Development Workflow

1. Make code changes
2. Run `npm run build` in `web/` directory
3. Restart environment with `./run.sh qa core --base-port 8000 --frontend-port 3000`
4. Test at `http://localhost:3000/`

---

## Code Style Guidelines

### Frontend (React + TypeScript)
- Functional components with hooks
- Tailwind CSS for styling
- TypeScript for type safety
- Feature-based component organization

### Backend (Python + FastAPI)
- Pydantic models for data validation
- SQLAlchemy for database ORM
- FastAPI for API routes
- Service layer for business logic

### Code Style
- TypeScript for frontend code
- Python 3.13+ for backend
- Type hints for all Python functions
- Docstrings for all public functions
- Type annotations for all function parameters and returns

---

## Security Considerations

- **Local Admin Authentication**: Vault storage for admin credentials
- **Google OAuth**: OAuth2 authentication flow
- **CORS**: Configured for localhost development
- **Environment Variables**: Sensitive values in `.env` file (not committed)
- **Database**: PostgreSQL for production, SQLite for development

---

## Testing

- Backend tests: `api/tests/`
- Frontend tests: `web/src/components/__tests__/`
- Run tests: `cd web && npm run test` or `cd api && pytest`

---

## Monitoring & Logging

- Backend logs: `docker logs sc-oam-app-qa-backend-1`
- Frontend logs: Browser console
- Docker logs: `docker compose logs -f`

---

## Migration Path

### SQLite → PostgreSQL

1. Set `DATABASE_URL` to PostgreSQL connection string
2. Run database migrations
3. Verify data integrity
4. Update environment configuration

### Development → Production

1. Build frontend: `cd web && npm run build`
2. Build Docker images: `docker compose -f docker-compose.yml -f docker-compose.prod.yml build`
3. Deploy: `docker compose -f docker-compose.yml -f docker-compose.prod.yml up -d`
4. Verify health: `curl http://localhost:8000/health`