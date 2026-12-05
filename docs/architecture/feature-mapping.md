# OAM Feature Mapping — Frontend, Backend, and Containers

## Overview

This document maps the current OAM implemented features and aspirational concepts into three primary areas:
- **Frontend** — User-facing interfaces, APIs, and interaction points
- **Backend** — Core logic, orchestration, and infrastructure
- **Containers** — Deployable units, environments, and runtime configurations

The mapping is based on the v0.1.0 implementation and the aspirations tracker. Future aspirational items (from the aspirations tracker) are noted with 📝 status.

---

## 🌐 Frontend

### 1. API Layer
| Feature | Description | Status |
|---------|------------|--------|
| `app.py` — FastAPI application | Core HTTP service, version reporting, route inclusion | ✅ Implemented |
| API route definition | Blueprint CRUD endpoints (`/api/blueprints/*`) | ✅ Implemented (5/5 tests passing) |
| Health check endpoint | `/health` or similar status endpoint | ✅ Implemented |
| ENVIRONMENT-based route inclusion | `/dev/` routes included when `ENVIRONMENT != "production"` | 📝 Planned (F5 early adoption) |
| Discord bot slash commands | `/oam-request`, `/oam-status`, `/oam-help`, `/oam-deploy`, `/oam-info` | 📝 Planned (I1: Discord Integration) |

### 2. User Interfaces
| Feature | Description | Status |
|---------|------------|--------|
| Public landing page | Landing page with overview, links to guides/docs | ✅ Part of deployment doc |
| Development section | `/dev/` route prefix with prototype features | 📝 Planned (F5 + Dev UI workflow) |
| Single-feature-per-page design | One feature UI per page (per QA workflow) | ✅ Implemented (ReferenceDbControl landing page with card buttons) |
| RefDb component pattern | Modular component decomposition with `RefDb*` prefix | ✅ Implemented (RefDbComponentPattern template) |
| Style guide & theming | Color palette, typography, button styles, accessibility | 📝 Planned (F6: UI Style Guide) |
| Discord bot interface | Chat-based interaction via slash commands | 📝 Planned (I1: Discord Integration) |

### 3. Interaction Points
| Feature | Description | Status |
|---------|------------|--------|
| `/run.sh` unified entry point | `./run.sh [dev|qa|prod] [core|gameagnt|web]` | ✅ Implemented |
| `--base-port` / `--frontend-port` flags | Custom port overrides for all profiles | ✅ Implemented |
| Port scheme display | Default ports: dev 8001/3001, qa 8002/3002, prod 8000/3000 | ✅ Implemented |
| Status channel logging | Logging to `#📊-status` equivalent | 📝 Planned (part of I1) |

---

## ⚙️ Backend

### 1. Core Logic & Orchestration
| Feature | Description | Status |
|---------|------------|--------|
| `_version.py` — Single source of truth | Version `0.1.0`, imported by `app.py`, `run.sh`, `pyproject.toml` | ✅ Implemented |
| `pyproject.toml` — Version sync | Synchronized with `_version.py` | ✅ Implemented |
| Unified entry point (`run.sh`) | Environment/agent/port argument parsing | ✅ Implemented |
| Profile-based configuration | dev=+1, qa=+2, prod=+0 offsets for base/frontend ports | ✅ Implemented |
| Docker compose orchestration | 7 compose files: base + dev/qa/prod + agent profiles | ✅ Implemented |
| Entrypoint scripts | `dev_entrypoint.sh`, `game_entrypoint.sh`, `prod_entrypoint.sh` | ✅ Implemented |
| Gap register priorities | P0-P2 priorities, 5 P0 correctness gates | ✅ Implemented (gap-register.md) |
| Conformance verification | Test suite: `python -m pytest tests/ -k "conformance"` | ✅ Implemented |

### 2. Data & Metadata
| Feature | Description | Status |
|---------|------------|--------|
| OAM identification catalog | REQ-ID (GUID-first join), REQ-CLS (154 Type / 96 SubType taxonomy), REQ-USE (interaction markers) | ✅ Incorporated (spec-oam-identification-catalog.md) |
| DCB entry & identifier flow | Game2.dcb extraction, CDataCoreLoader::InitializeBinary, 50+ exports | ✅ Incorporated (spec-dcb-entry-and-identifier-flow.md) |
| Data.p4k access layer | OpenPack → CDR parse → FOpen dispatcher → FindP4KFileEntry_Internal | ✅ Incorporated (spec-data-p4k-access.md) |
| Client-server interface | Three-layer gRPC stack, 5-service channel order, wire identifiers | ✅ Incorporated (spec-client-server-interface.md) |
| Inventory UI OCR integration | OCR pipeline (confidence ≥80%), icon matching (pHash ≥85%), DataCore cross-ref | ✅ Incorporated (spec-inventory-ui-ocr-integration.md) |

### 3. Infrastructure & Deployment
| Feature | Description | Status |
|---------|------------|--------|
| Docker compose profiles | dev/qa/prod/agent configurations with source mounts/builds/artifacts | ✅ Implemented |
| Port profile offsets | dev:+1, qa:+2, prod:+0 added to base/frontend ports | ✅ Implemented |
| Container naming | `sc-oam-dev-core-1`, `sc-oam-qa-core-1`, `sc-oam-prod-core-1` etc. | ✅ Implemented |
| Profile-based source mounts | dev: mounted host directory (`./:/app:ro`), qa/prod: built artifacts only | ✅ Implemented |
| Game extraction agent configs | `docker-compose.agent.core.yml`, `.game.yml`, `.web.yml` | ✅ Implemented |
| Base-port scheme | `SERVICE_BASE_PORT`/`SERVICE_FRONTEND_PORT` env vars | ✅ Implemented |
| Custom port overrides | `--base-port N` and `--frontend-port M` flags in `run.sh` | ✅ Implemented |

---

## 📦 Containers (Deployable Units)

### 1. Environment Containers
| Container | Profile | Key Characteristics | Status |
|-----------|---------|--------------------|--------|
| **sc-oam-dev-** | dev | Source code mounts (`./:/app:ro`), `uvicorn --reload`, Vite HMR, ports 8001/3001 | ✅ Implemented |
| **sc-oam-qa-** | qa | Built artifacts only, PostgreSQL, ports 8002/3002 | ✅ Implemented |
| **sc-oam-prod-** | prod | Self-contained, no mounts, ports 8000/3000 | ✅ Implemented |

### 2. Agent Containers
| Container | Agent Type | Purpose | Status |
|-----------|-----------|---------|--------|
| **sc-oam-core-** | core | Core OAMv2 agent, primary service | ✅ Implemented |
| **sc-oam-gameagnt-** | gameagnt | Game extraction agent, extraction pipeline | ✅ Implemented |
| **sc-oam-web-** | web | Web UI agent, user interface | ✅ Implemented |

### 3. Infrastructure Containers
| Container | Purpose | Status |
|-----------|---------|--------|
| PostgreSQL | QA profile database dependency | ✅ Implemented |
| Network | Shared networks across all profiles | ✅ Implemented |
| Volumes | Source code mounts (dev only), named volumes for data | ✅ Implemented |

### 4. Runtime Environments
| Environment | Trigger | Characteristics | Status |
|-----------|---------|----------------|--------|
| `./run.sh dev core` | Manual invocation | Dev profile, core agent, source mounts, auto-reload | ✅ Implemented |
| `./run.sh qa core` | Manual invocation | QA profile, core agent, built artifacts, PostgreSQL | ✅ Implemented |
| `./run.sh prod core` | Manual invocation | Prod profile, core agent, self-contained | ✅ Implemented |
| `./run.sh dev gameagnt` | Manual invocation | Dev profile, game extraction agent | ✅ Implemented |
| `./run.sh dev web` | Manual invocation | Dev profile, web UI (starts with core) | ✅ Implemented |

---

## 📋 Feature Summary by Area

| **Area** | **Features Implemented** | **Features Planned** | **Total** |
|----------|----------------------|---------------------|-----------|
| **Frontend** | 7 | 8 | 15 |
| **Backend** | 13 | 0 | 13 |
| **Containers** | 18 | 0 | 18 |
| **Grand Total** | **38** | **8** | **46** |

### Implemented Breakdown
- **Frontend**: API layer (4), UI elements (2), interaction points (1) = 7
- **Backend**: Core logic (7), data & metadata (5), infrastructure (1) = 13
- **Containers**: Environment (3), agent (3), infrastructure (4), runtime (5) = 18

### Planned Breakdown (from aspirations tracker)
- **Frontend**: Discord integration (I1), style guide (F6), Dev UI section, Discord bot interface = 4+ items
- **Backend**: Extraction pipeline enhancement (F1), quality calculator (F2), blueprint import/export (F3), user account system (F4) = 4 items
- **Containers**: None directly, but F5 (modular code organization) would affect all areas

---

## 🔗 Cross-Area Dependencies

| Dependency | From → To | Description |
|-----------|-----------|-------------|
| Port scheme | Backend → Frontend | `SERVICE_BASE_PORT`/`SERVICE_FRONTEND_PORT` vars flow from `run.sh` to FastAPI app |
| Docker profiles | Containers → Backend | Profile offsets (dev=+1, qa=+2, prod=+0) determine port assignments |
| Gap register | Backend → All | P0-P2 priorities guide backend development order |
| Aspiration F5 | Backend → Frontend/Containers | 500-line cap affects all source files across areas |
| Discord integration | Frontend → Containers | Bot commands reference `run.sh` port scheme and docker compose profiles |
| Version management | Backend → All | `_version.py` v0.1.0 imported by `app.py`, `run.sh`, `pyproject.toml` |

---

## 💡 Discussion Points for Refinement

1. **Frontend/Backend boundary** — Where does the FastAPI app end and the docker compose configurations begin? Should `/dev/` routes be considered "frontend" or "backend"?

2. **Container granularity** — Current 3 environment containers (dev/qa/prod) + 3 agent containers. Should there be more granularity (e.g., dev-core, dev-web, dev-gameagnt as separate concerns)?

3. **Discord integration placement** — I1 (Discord) spans Frontend (bot commands) and Containers (bot deployment via docker compose). Should it be its own area?

4. **Aspiration F5 (500-line cap)** — Modular code organization would split features across more files, potentially changing how areas are defined.

5. **Profile vs. agent distinction** — Current setup has profile (dev/qa/prod) as primary container category, with agent (core/gameagnt/web) as secondary. Should agent be primary with profile as modifier?

6. **Future-proofing** — How would new features (F1-F4 from aspirations) map to these areas? What new areas might emerge?

---

## 📊 Next Steps for Refinement

1. **Validate the mapping** — Review with team; confirm feature categorization is correct
2. **Identify gaps** — Any implemented features not captured in the mapping?
3. **Prioritize planned items** — Which of the 8 planned frontend features should be tackled first?
4. **Flesh out containers** — Decide on container naming conventions and granularity
5. **Map aspirational features** — Add F1-F4, A1, A2 to the framework when ready

---

*This mapping is a living document for discussion and refinement. It is based on the v0.1.0 implementation and will be updated as new features are implemented or aspirational items are adopted.*

*Last updated: November 2026*