# QA Environment Deployment

**Version:** 1.1  
**Date:** 2026-11-23  
**Project:** sc-oam-app  
**Status:** Complete  

---

## Overview

The QA environment is used for testing new features before production deployment. It uses Docker Compose for container orchestration and static port mapping for predictable access.

## Environment Configuration

| Component | URL | Port |
|-----------|-------|------|
| Backend API | http://localhost:8000 | 8000 |
| Frontend UI | http://localhost:3000 | 3000 |
| Database | PostgreSQL | 5432 (internal Docker network) |
| Database (LAN access) | PostgreSQL | 5432 (LAN IP `192.168.1.50`) |

## Database Access Management

> **Note:** Game Agents run on remote hosts on the LAN and connect directly to PostgreSQL for high-performance data ingestion. Access is controlled via `pg_hba.conf` and is fully configurable at runtime via the backend API.

See **[PostgreSQL Access Management](../database/postgresql-access.md)** for complete details on:
- Two access modes: **Standard (default)** allows any device on the LAN; **Advanced** restricts to specific IPs.
- Runtime API endpoints to add/remove allowed Game Agent IPs without restarting PostgreSQL.
- `pg_hba.conf` configuration, SSL/TLS requirements, and firewall rules.
- Game Agent connection strings.

## Agent Identity

Each Game Agent receives a dedicated PostgreSQL role and schema at registration:
- **Role:** `agent_<last-8-chars-of-agent-GUID>` with LOGIN + SHA-256 derived password
- **Schema:** `agent_<last-8-chars-of-agent-GUID>` owned by that role

Credentials are deterministic — same host/machine-id always gets the same role/schema/password. Returned in `POST /api/agents/{agent_id}/config` and `GET /api/agents/{agent_id}/config`.

## Agent Identity (UUID5 GUID)

Each Game Agent receives a stable, deterministic `agent_id` derived from:
1. **Explicit `agent_id` argument** to `OAMBaseAgent.__init__()` (highest priority)
2. **`OAM_AGENT_ID` environment variable**
3. **UUID5 GUID** derived from the host's machine-id + port:
   - Machine ID from `/etc/machine-id` (Linux) or `/var/db/dbus/machine-id` (FreeBSD)
   - Falls back to `~/.config/sc-oam-app/machine-id` (created on first run)
   - Falls back to container UUID from `$container_uuid` env var or `/run/host/container-uuid` file (systemd Container Interface spec)
   - Falls back to hostname
4. Port number appended to machine-id so multiple agents on the same host get distinct IDs

The UUID5 namespace is a project-specific UUID (`7c1f1b2a-3d4e-5f6a-7b8c-9d0e1f2a3b4c`).

## Agent Credentials

Each Game Agent receives a dedicated PostgreSQL role and schema at registration:
- **Role:** `agent_<last-8-chars-of-agent-GUID>` with LOGIN + SHA-256 derived password
- **Schema:** `agent_<last-8-chars-of-agent-GUID>` owned by that role

Credentials are deterministic — same host/machine-id always gets the same role/schema/password. Other agents (Fleet Manager, Warehouse Manager, etc.) can query any Game Agent's schema directly via PostgreSQL.

Credentials are returned in `POST /api/agents/{agent_id}/config` and `GET /api/agents/{agent_id}/config`:
```json
{
  "agent_id": "gameagnt-b5d876ca...",
  "short_name": "GameAgent-b5d876ca",
  "db_username": "agent_b5d876ca",
  "db_password": "239de6cdb5c72147ba12239185602a9c",
  "db_schema": "agent_b5d876ca",
  "pause_at_transition": false,
  "pause_requested": false,
  "auto_extract": {},
  "game_root_path": null
}
```


## Docker Compose Configuration

The QA environment uses `docker-compose.qa.yml` which defines:

- **backend**: FastAPI backend service
- **frontend**: Nginx frontend serving built React app (with custom nginx config for `/api` proxy and SPA fallback)
- **db**: PostgreSQL database

## Starting the QA Environment

```bash
cd /Users/colin/Development/sc-oam-app
./run.sh qa core --base-port 8000 --frontend-port 3000
```

## Stopping the QA Environment

```bash
cd /Users/colin/Development/sc-oam-app
docker compose -f docker-compose.yml -f docker-compose.qa.yml -f docker-compose.agent.core.yml down
```

**⚠️ Do not restart or rebuild QA while it is processing an active extraction.** If a Game Agent is mid-extraction (job status `running`), wait for the job to complete or fail before stopping/rebuilding containers. Stopping mid-extraction can leave orphaned jobs and inconsistent state.

## Rebuilding Frontend

After making frontend changes (validated first in DEV):

```bash
cd /Users/colin/Development/sc-oam-app/web
npm run build
cd ..
docker compose -f docker-compose.yml -f docker-compose.qa.yml -f docker-compose.agent.core.yml up -d --build frontend
```

## Rebuilding Backend

After making backend changes (validated first in DEV):

```bash
cd /Users/colin/Development/sc-oam-app
docker compose -f docker-compose.yml -f docker-compose.qa.yml -f docker-compose.agent.core.yml up -d --build backend
```

## DEV → QA Promotion Workflow

All code changes should be **proven in DEV first** (ports 8001/3001) before being promoted to QA (ports 8000/3000). See `docs/deployment/dev.md` §DEV → QA Promotion Workflow for the full process.


## Verification Checklist

- [ ] Backend health: `curl http://localhost:8000/health`
- [ ] Frontend UI: `curl -s -o /dev/null -w '%{http_code}' http://localhost:3000/` returns 200
- [ ] No JS errors: Frontend loads without ReferenceError/Cannot access
- [ ] Auth status: `curl -s http://localhost:8000/api/auth/status`
- [ ] Google OAuth login: `curl -sv http://localhost:8000/api/auth/google/login` returns 307 redirect
- [ ] Local admin login: `curl -s -X POST http://localhost:8000/api/auth/local_admin/login -H "Content-Type: application/json" -d '{"username":"OAMadmin","password":"0AM@dm1n"}'`
- [ ] Credentials endpoint: `curl -s http://localhost:3000/api/auth/config/google-credentials` (via nginx proxy)
- [ ] Callback redirect: `curl -sv http://localhost:8000/api/auth/google/callback?code=test` returns 307 redirect to frontend
- [ ] Agent registration: `curl -s -X POST http://localhost:8000/api/agents/register -H "Content-Type: application/json" -d '{"agent_id":"test","agent_type":"test","agent_role":"test","deploy_env":"qa","host":"test","port":8000}'`
- [ ] Agent list: `curl -s http://localhost:8000/api/agents/list` returns registered agents
- [ ] Agent heartbeat: `curl -s -X PUT http://localhost:8000/api/agents/{agent_id}/heartbeat` returns ok
- [ ] Agent deregister: `curl -s -X DELETE http://localhost:8000/api/agents/{agent_id}` returns deregistered

## System Reset (QA Only)

**⚠️ Destructive Operation:** This clears ALL OAM application state. Use only on QA/development environments.

### Endpoint

```bash
curl -sk -X DELETE http://localhost:8000/api/agents/system/reset
```

### What Gets Cleared

| Data Type | Cleared |
|-----------|---------|
| Agents | All registered agents |
| Game Builds | All registered builds |
| Extracted Databases | All SQLite reference databases |
| Extraction Jobs | All pending/running/completed jobs |
| Agent GUIDs | All known agent machine-ID mappings |
| Build Extraction Sources | All build→agent assignments |
| Extraction Locks | All serial extraction locks |

### Example Response

```json
{
    "status": "reset",
    "message": "System reset complete - all data cleared",
    "agents_cleared": 1,
    "builds_cleared": 2,
    "databases_cleared": 3,
    "jobs_cleared": 0,
    "guids_cleared": 1,
    "sources_cleared": 0,
    "locks_cleared": 0,
    "timestamp": 1795694048.4798222
}
```

### UI Access

Available in the Extraction Control pane (`/control`) as the **"🗑️ Reset Entire System"** button with confirmation dialog.

---


## Troubleshooting

| Issue | Solution |
|-------|----------|
| Frontend returns 403 | Docker container not rebuilt after build. Run `docker compose up -d --build frontend` |
| Backend not reachable | Backend container not running. Run `docker compose up -d backend` |
| Container name conflict | Use unique project name: `docker compose --project-name sc-oam-app-qa ...` |
| Features not loading | Backend not running or features not in database |
| Logo not loading | Logo file missing from `web/public/logos/` |
| 404 on auth callback | Nginx config not mounted. Check `docker-compose.qa.yml` volume mount for `nginx/qa.conf` |
| Quirks Mode warning | Backend callback returning non-HTML response. Backend now redirects to frontend instead |
| API calls fail from frontend | Nginx `/api/` proxy not configured. Check nginx config in running container |

## Nginx Configuration

The frontend container uses a custom nginx config (`nginx/qa.conf`) mounted at `/etc/nginx/conf.d/default.conf`. It provides:

1. **`/api/` proxy** — Routes API requests from frontend (port 3000) to backend (port 8000)
2. **SPA fallback** — `try_files $uri $uri/ /index.html` ensures React Router routes work
3. **Cache disabled** — `no-cache, no-store, must-revalidate` for QA

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| SERVICE_BASE_PORT | 8000 | Backend port |
| SERVICE_FRONTEND_PORT | 3000 | Frontend port |
| VITE_API_BASE | http://localhost:8000/api | Frontend API URL |
| DEPLOY_ENV | qa | Deployment environment |
| GOOGLE_CLIENT_ID | — | Google OAuth Client ID |
| GOOGLE_CLIENT_SECRET | — | Google OAuth Client Secret |
| GOOGLE_REDIRECT_URI | http://localhost:8000/api/auth/google/callback | Google OAuth redirect URI |
| SC_OAM_TOKEN_KEY | — | Fernet key for token vault encryption |

## Auth Flow

```
1. User clicks "Sign In" → popup → selects "Google OAuth"
2. Frontend redirects to backend: /api/auth/google/login?login_hint=email
3. Backend redirects to Google OAuth consent screen
4. User selects account, grants permission
5. Google redirects back to backend: /api/auth/google/callback?code=XXX
6. Backend exchanges code for tokens, fetches user profile
7. Backend redirects to frontend: /auth/callback?auth_tier=google&user=...
8. Frontend parses auth data, stores session in localStorage, redirects to /
```

## Local Admin Credentials

| Field | Value |
|-------|-------|
| Username | OAMadmin |
| Password | 0AM@dm1n |

## Network Services & Agent Integration

The Network Services tab (Settings → Core Agent → Network Services) integrates with the agent autodiscovery system:

| Feature | Description |
|---------|-------------|
| **Agent Matrix** | Select Environment + Agent Type to auto-resolve host:port instead of manual entry |
| **Discovered Agents** | Agents registered via autodiscovery appear as "Add from Discovered Agents" buttons |
| **Live Heartbeat** | Services linked to discovered agents show live status (running/stale/disconnected) from agent heartbeats |
| **Agent Link** | Table shows `agent_type/deploy_env` for services linked to discovered agents |

**Using the Agent Matrix:**
1. Open Settings → Core Agent → Network Services
2. Select an Environment (dev/qa/prod) from the dropdown
3. Select an Agent Type filtered for that environment
4. The resolved host:port is shown — click "Add from Matrix" to create the service

**Using Discovered Agents:**
1. Agents register automatically via `OAMBaseAgent` on startup
2. They appear in Settings → Agents with live status
3. In Network Services, click "Add from Discovered Agents" to add any agent as a tracked service
4. Linked services update their status from agent heartbeats automatically


Agents self-register with the Core backend on startup. The monitoring agent is provided as a working example:

| Component | Details |
|-----------|---------|
| **Example agent** | `agents/monitoring/my_agent.py` (`ExampleMonitoringAgent`) |
| **Agent type** | `monitoring` |
| **Agent role** | `monitor` |
| **Docker image** | `sc-oam-app-agent:latest` (built from `Dockerfile.agent`) |
| **Compose file** | `docker-compose.agent.monitoring.yml` |
| **Heartbeat interval** | 10 seconds (configurable via `OAM_HEARTBEAT_INTERVAL`) |
| **Settings UI** | Settings → Agents tab shows all discovered agents |

**Start the monitoring agent with QA:**

```bash
# Build the agent image
docker build -f Dockerfile.agent -t sc-oam-app-agent:latest .

# Run the monitoring agent on the QA network
docker run -d \
  --name sc-oam-app-qa-monitoring-01 \
  --network sc-oam-app-qa_oam-net \
  -e AGENT_MODULE=my_agent \
  -e AGENT_CLASS=ExampleMonitoringAgent \
  -e OAM_AGENT=monitoring \
  -e OAM_ROLE=monitor \
  -e DEPLOY_ENV=qa \
  -e OAM_AGENT_HOST=monitoring-01 \
  -e OAM_AGENT_PORT=8000 \
  -e OAM_CORE_BACKEND_URL=http://backend:8000/api \
  -e OAM_HEARTBEAT_INTERVAL=10 \
  -e PYTHONUNBUFFERED=1 \
  -p 18000:8000 \
  sc-oam-app-agent:latest
```

The agent will register with Core backend and appear in Settings → Agents within ~10 seconds.

## Game Agent (Extraction Agent)

The Game Agent is a standalone extraction agent that discovers the local Star Citizen
installation, registers with Core via network broadcast autodiscovery, and runs the
extraction pipeline on discovered game data.

| Component | Details |
|-----------|---------|
| **Agent** | `agents/game_agent/game_agent.py` (`GameAgent`) |
| **Agent type** | `gameagnt` |
| **Agent role** | `extraction` |
| **Docker image** | `sc-oam-app-agent:latest` (built from `Dockerfile.agent`) |
| **Compose file** | `docker-compose.agent.game_agent.yml` |
| **Heartbeat interval** | 15 seconds (configurable via `OAM_HEARTBEAT_INTERVAL`) |
| **Extraction cooldown** | 3600 seconds (1 hour, configurable by Core) |
| **Settings UI** | Settings → Agents tab shows all discovered agents |

**Start the Game Agent with QA:**

```bash
# Build the agent image
docker build -f Dockerfile.agent -t sc-oam-app-agent:latest .

# Run the Game Agent on the QA network
# No OAM_CORE_BACKEND_URL needed — agent broadcasts "Hello, I am a gameagnt Agent"
# on UDP port 37020 and Core picks it up automatically
docker run -d \
  --name sc-oam-app-qa-game-agent-01 \
  --network sc-oam-app-qa_oam-net \
  -e AGENT_MODULE=game_agent \
  -e AGENT_CLASS=GameAgent \
  -e OAM_AGENT=gameagnt \
  -e OAM_ROLE=extraction \
  -e DEPLOY_ENV=qa \
  -e OAM_AGENT_HOST=game-agent-01 \
  -e OAM_AGENT_PORT=8000 \
  -e OAM_HEARTBEAT_INTERVAL=15 \
  -e GAME_ROOT_PATH=/path/to/StarCitizen/LIVE \
  -e PYTHONUNBUFFERED=1 \
  -p 18001:8000 \
  sc-oam-app-agent:latest
```

The Game Agent will:
1. Broadcast `"Hello, I am a gameagnt Agent"` on UDP port 37020
2. Core backend hears the broadcast and registers the agent
3. Appear in Settings → Agents within ~5 seconds
4. Send heartbeats every 15s
5. Run extraction on .p4k archives after the cooldown period
6. Save results to `~/.config/sc-oam-app/agents/{agent_id}-extraction-results.json`

## Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| SERVICE_BASE_PORT | 8000 | Backend port |
| SERVICE_FRONTEND_PORT | 3000 | Frontend port |
| VITE_API_BASE | http://localhost:8000/api | Frontend API URL |
| DEPLOY_ENV | qa | Deployment environment |
| GOOGLE_CLIENT_ID | — | Google OAuth Client ID |
| GOOGLE_CLIENT_SECRET | — | Google OAuth Client Secret |
| GOOGLE_REDIRECT_URI | http://localhost:8000/api/auth/google/callback | Google OAuth redirect URI |
| SC_OAM_TOKEN_KEY | — | Fernet key for token vault encryption |
| OAM_AGENT | core | Agent type (core, gameagnt, web, monitoring, custom) |
| OAM_ROLE | primary | Agent role (primary, extraction, frontend, monitor, custom) |
| OAM_AGENT_ID | — | Unique agent ID (auto-generated if not set) |
| OAM_AGENT_HOST | — | Auto-detected if not set |
| OAM_AGENT_PORT | 8000 | Port agent listens on |
| OAM_CORE_BACKEND_URL | http://backend:8000/api | Core backend base URL (fallback only; broadcast is primary) |
| OAM_HEARTBEAT_INTERVAL | 30 | Seconds between heartbeats |
| OAM_DISCOVERY_PORT | 37020 | UDP broadcast port for autodiscovery |
| STALE_PRUNE_THRESHOLD_SECONDS | 3600 | Seconds before a stale agent is pruned from registry (default: 1 hour) |

**Last Updated:** 2026-11-23