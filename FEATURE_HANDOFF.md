================================================================================
FEATURE HANDOFF: Pause/Resume Extraction + Phase Status + Table Browser
================================================================================
Project: sc-oam-app
Session: 2026-11-27
Status: IMPLEMENTED — ready for QA testing

================================================================================
1. CHANGES IMPLEMENTED
================================================================================

1.1 PAUSE/RESUME EXTRACTION (api/services/extraction.py)
-------------------------------------------------------
- Added `pause_at_transition: bool = False` parameter to `run_extraction_pipeline()`
- When enabled, pipeline checks for `.pause_extraction` flag file at each section boundary
- Create file to pause: `touch <state_dir>/.pause_extraction`
- Remove file to resume: `rm <state_dir>/.pause_extraction`
- Extraction waits (polls every 1s) until flag file is removed
- Default: False (no pause)

1.2 PHASE STATUS REPORT (always generated, regardless of pause setting)
-----------------------------------------------------------------------
- New `phase_status` table in each extracted SQLite database
- Records at every phase transition: `phase_1_metadata`, `phase_2_content`, `phase_error`
- Columns: id, phase_name, section_file, records_count, status, started_at, completed_at, details (JSON)
- Populated by `_record_phase_status()` helper called after each phase completes
- Returned in pipeline result dict as `phase_status` list
- Passed to Core when database is registered via `phase_status` field

API Endpoint:
  GET /api/agents/builds/{build_number}/databases/{database_name}/phase-status
  Returns: {build_number, database_name, database_path, phase_status: [...], total_entries: N}

Frontend:
  - "Phase Status" button in Reference DB Control toolbar (📊)
  - Table view: Phase | Section File | Records | Status | Completed
  - Select database from "Open Database" view first

1.3 DATABASE TABLE BROWSER (Read-Only)
---------------------------------------
- New API endpoints:
  GET /api/agents/builds/{build_number}/databases/{database_name}/tables
    → Lists all tables with row counts
  GET /api/agents/builds/{build_number}/databases/{database_name}/tables/{table_name}/rows
    → Paginated rows (default 50/page, max 500)
    → Returns: columns, rows, total_count, page, page_size, total_pages

- SQLite opened in read-only mode (`mode=ro&immutable=1`) — no writes possible
- Only SELECT queries executed
- Frontend: "Browse Tables" button in Reference DB Control toolbar (🔍)
- Paginated data grid with Prev/Next navigation

1.4 DOCKER COMPOSE RESTRUCTURE
-------------------------------
BEFORE (broken): docker-compose.qa.yml, dev.yml, prod.yml were standalone monoliths
  with `image: sc-oam-app-frontend:latest` (tried to pull from remote registry)

AFTER: Thin composition wrappers + agent-specific service files
  docker-compose.yml          → networks + volumes only (no services)
  docker-compose.qa.yml       → networks + volumes only (QA-specific)
  docker-compose.dev.yml      → networks + volumes only (dev-specific)
  docker-compose.prod.yml     → networks + volumes only (prod-specific)
  docker-compose.agent.core.yml → backend service
  docker-compose.agent.web.yml  → frontend (webui) service, build: ./web
  docker-compose.agent.db.yml   → database (PostgreSQL) service
  docker-compose.agent.game.yml → game-agent service

Core stack (all -core profiles): backend + frontend + database
Complete stack (-complete profiles): core stack + game agent

QA/PROD use PostgreSQL; Dev uses SQLite.

1.5 DETACH FIX (engine.py)
--------------------------
- Added `--detach` to `docker compose up` command
- Console returns immediately after containers start
- Works for ALL profiles (qa-core, qa-gameagent, dev-core, prod-core, etc.)

1.6 LOGGING (local storage + Core forwarding)
---------------------------------------------
- Game Agent container mounts host logs dir:
  ${HOME}/.config/sc-oam-app/logs → /root/.config/sc-oam-app/logs
- Local logs written by core_lib.logging_manager (JSON Lines format)
- Game Agent forwards logs to Core via POST /agents/{agent_id}/logs
- Core stores forwarded logs in its own log files (operations.log, errors.log, system.log)
- Core endpoint: POST /agents/{agent_id}/logs (new)

================================================================================
2. FILES MODIFIED
================================================================================

Python:
  api/services/extraction.py        — pause_at_transition param, phase_status table,
                                       _record_phase_status(), _read_phase_status()
  api/routes/agents.py              — phase_status field on DB models, /phase-status GET,
                                       /agents/{agent_id}/logs POST, _write_log_entry import
  agents/game_agent/game_agent.py   — pause_at_transition config, phase_status pass-through,
                                       _forward_logs_to_core(), run loop integration,
                                       read_logs import
  engine.py                         --detach flag, DATABASE_URL for qa/prod, env vars→str

Docker Compose:
  docker-compose.yml                — networks/volumes only (no services)
  docker-compose.qa.yml             — thin wrapper (networks/volumes only)
  docker-compose.dev.yml            — thin wrapper (networks/volumes only)
  docker-compose.prod.yml           — thin wrapper (networks/volumes only)
  docker-compose.agent.core.yml     → backend service (build: ., entrypoint, ports, env)
  docker-compose.agent.web.yml      → webui service (build: ./web, fixed environment dup)
  docker-compose.agent.db.yml       → db service (PostgreSQL)
  docker-compose.agent.game.yml     → game-agent service (+logs volume mount)

Profiles:
  profiles/qa-core.json             → game-agent active: false (core-only)
  profiles/qa-gameagent.json        → core active: false (game-agent only)
  profiles/oam-complete.json        → both active (all-in-one)
  profiles/oam-qa-complete.json     → both active (all-in-one)

Documentation:
  docs/features/extraction.md       — pause/resume, phase status, table browser sections

================================================================================
3. HOW TO RUN
================================================================================

QA Core (Backend + Frontend + PostgreSQL):
  ./run.sh --profile qa-core
  → http://localhost:8000/api (Backend)
  → http://localhost:3000/ (Frontend)

QA Game Agent (standalone, runs on same host):
  ./run.sh --profile qa-gameagent
  → Connects to Core at http://backend:8000/api via shared oam-net

Dev Core:
  ./run.sh --profile dev-core

Complete (Core + Game Agent):
  ./run.sh --profile oam-complete
  ./run.sh --profile oam-qa-complete

All profiles now run with --detach (console returns immediately).

Stop:
  docker compose -f docker-compose.yml -f docker-compose.qa.yml \
    -f docker-compose.agent.core.yml -f docker-compose.agent.web.yml \
    -f docker-compose.agent.db.yml --project-name sc-oam-app-qa-core down

================================================================================
4. PAUSE/RESUME WORKFLOW
================================================================================

Enable before extraction:
  PUT /api/agents/{agent_id}/config  { "pause_at_transition": true }

Pause during extraction:
  touch ~/.config/sc-oam-app/agents/<agent_id>-core-config/.pause_extraction
  (or the state_dir used by the extraction)

Resume:
  rm ~/.config/sc-oam-app/agents/<agent_id>-core-config/.pause_extraction

View phase status:
  GET /api/agents/builds/{build_number}/databases/{database_name}/phase-status

================================================================================
5. LOGGING
================================================================================

Local logs (host): ~/.config/sc-oam-app/logs/
  - operations.log
  - errors.log
  - system.log

Game Agent forwards logs to Core every 30s loop iteration via:
  POST /agents/{agent_id}/logs  { "entries": [...] }

Core stores forwarded logs in its own log files.
Frontend can query logs via:
  GET /agents/logs/summary
  POST /agents/logs/query

================================================================================
6. KNOWN ISSUES / PENDING ENHANCEMENTS
================================================================================

- WebUI nginx upstream DNS on first start ("host not found in upstream backend")
  → Works on container restart; nginx starts before backend is ready
  → Consider adding depends_on/healthcheck dependency

- Backend DATABASE_URL default: was SQLite for qa/prod, now set to PostgreSQL via engine.py
  → Verify .env doesn't override DATABASE_URL for qa/prod

- Game Agent OOM during full extraction — pause/resume helps mitigate

- Frontend build assets: web/dist/ must exist (run `cd web && npm run build` first)

- Docker socket permissions may require sudo on some hosts

== REFERENCE DB UI WORK (THIS SESSION) ==

Command Menu (Control Pane / /control)
- Replaced Catalogue+Filter Sidebar layout (SidebarPanel.tsx) with Control Menu layout (CommandPanel)
- Database-focused commands: Create Database, Open Database, Close Database, Enable/Disable Database,
  Delete Database, Backup, Restore, Table Viewer, View Logs, Phase Status
- Build dropdown replaced with read-only text box (auto-populated when Environment selected)
- Agent dropdown shows short_name (GameAgent-<last-8-of-GUID>) + host + machine_id prefix

Agent Database Credentials (PostgreSQL Multi-Tenancy)
- Each Game Agent gets dedicated PostgreSQL role + schema at registration:
  - Role: agent_<last-8-of-GUID> with LOGIN + SHA-256 derived password
  - Schema: agent_<last-8-of-GUID> owned by that role
- Credentials deterministic — same host/machine-id always gets same role/schema/password
- Returned in POST /api/agents/register response and GET /api/agents/{agent_id}/config
- Other agents (Fleet Manager, Warehouse Manager) can query any Game Agent's schema via PostgreSQL
- psycopg2.sql used for safe identifier quoting (role/schema names can't be parameterized)

Agent Identity (UUID5 GUID)
- Each Game Agent receives a stable, deterministic `agent_id` derived from:
  1. Explicit `agent_id` argument to `OAMBaseAgent.__init__()` (highest priority)
  2. `OAM_AGENT_ID` environment variable
  3. UUID5 GUID derived from the host's machine-id + port:
     - Machine ID from `/etc/machine-id` (Linux) or `/var/db/dbus/machine-id` (FreeBSD)
     - Falls back to `~/.config/sc-oam-app/machine-id` (created on first run if missing)
     - Falls back to container UUID from `$container_uuid` env var or `/run/host/container-uuid` file (systemd Container Interface spec)
     - Falls back to hostname (unstable in containers, better than nothing)
  4. Port number appended to machine-id so multiple agents on the same host get distinct IDs

The UUID5 namespace is a project-specific UUID (`7c1f1b2a-3d4e-5f6a-7b8c-9d0e1f2a3b4c`) — not the general UUID5 DNS namespace — to avoid collisions with other applications using the same machine-id.

**Why:** Without a stable ID, every container restart generates a new random UUID, creating duplicate agents in Core's registry and causing each agent to re-extract and re-register databases for the same game build. With a stable ID, each physical host maps to exactly one Game Agent identity.

PostgreSQL-Backed State (replaced JSON file stores)
- agent_configs table: pause_at_transition, auto_extract, game_root_path per agent
- extraction_jobs table: job status, progress (0-100), current_phase, files_processed/total_files
- raw_entries table: extracted file metadata (available for cross-agent queries)
- parsed_content table: parsed XML/socpak content (available for cross-agent queries)
- GET/PUT /api/agents/{agent_id}/config endpoints for pause_at_transition etc.

Extraction Progress Visibility
- run_extraction_pipeline accepts progress_callback (per-file percentage + filename)
- run_extraction_pipeline accepts postgres_sync_callback (syncs SQLite → PostgreSQL per file)
- Pipeline logs "📦 Processing Data.p4k: N/M entries (X.X% overall)" to container stdout
- Game Agent reports progress via POST /agents/jobs/{job_id}/status
- UI job log table shows real-time progress bar + current phase

Backend Logging
- prod_entrypoint.sh: uvicorn --log-level changed from warning to info
- app.py: Added HTTP request logging middleware (logs method, path, status, duration)
- core_lib/oam_agent_base.py: Added setup_logging() call in OAMBaseAgent.__init__()
- Docker health checks fixed (db: pg_isready -d POSTGRES_DB; backend: python urllib instead of curl)

== NEXT STEPS FOR NEW SESSION ==

1. Test QA environment: ./run.sh --profile qa-core, verify http://localhost:3000/
2. Test Game Agent: ./run.sh --profile qa-gameagent (on same or different host)
3. Test pause/resume: enable pause_at_transition, trigger extraction, pause, verify, resume
4. Test phase status: check GET /phase-status endpoint returns entries
5. Test table browser: browse raw_entries and parsed_content tables
6. Test log forwarding: verify agent logs appear in Core's log query
7. Fix nginx upstream DNS timing issue if desired
8. Consider adding depends_on with condition: service_healthy for webui→backend

================================================================================
END OF HANDOFF DOCUMENTATION
================================================================================
