# Development Environment Deployment

**Version:** 1.0  
**Date:** 2026-11-20  
**Project:** sc-oam-app  
**Status:** Complete  

---

## Overview

The Development environment is used for local development with edit-on-the-fly capability. Source code is mounted into containers for hot-reload.

## Environment Configuration

| Component | URL | Port |
|-----------|-------|------|
| Backend API | http://localhost:8001 | 8001 |
| Frontend UI | http://localhost:3001 | 3001 |
| Database | PostgreSQL | 5432 (internal) |

## Agent Identity

Each Game Agent receives a stable, deterministic `agent_id` derived from:
1. **Explicit `agent_id` argument** to `OAMBaseAgent.__init__()` (highest priority)
2. **`OAM_AGENT_ID` environment variable**
3. **UUID5 GUID** derived from the host's machine-id + port:
   - Machine ID from `/etc/machine-id` (Linux) or `/var/db/dbus/machine-id` (FreeBSD)
   - Falls back to `~/.config/sc-oam-app/machine-id` (created on first run)
   - Falls back to container UUID from `$container_uuid` env var or `/run/host/container-uuid` file
   - Falls back to hostname
4. Port number appended to machine-id so multiple agents on the same host get distinct IDs

The UUID5 namespace is a project-specific UUID (`7c1f1b2a-3d4e-5f6a-7b8c-9d0e1f2a3b4c`).

## Agent Credentials

Each Game Agent receives a dedicated PostgreSQL role and schema at registration:
- **Role:** `agent_<last-8-chars-of-agent-GUID>` with LOGIN
- **Schema:** `agent_<last-8-chars-of-GUID>` owned by that role
- **Password:** SHA-256 derived from `machine_id:agent_id`

Credentials are returned in `POST /api/agents/{agent_id}/config` and `GET /api/agents/{agent_id}/config`.

## Starting Development Environment

```bash
cd /Users/colin/Development/sc-oam-app
./run.sh dev core --base-port 8001 --frontend-port 3001
```

## Stopping Development Environment

```bash
cd /Users/colin/Development/sc-oam-app
docker compose -f docker-compose.yml -f docker-compose.dev.yml -f docker-compose.agent.core.yml down
```

## Development Workflow

### Making Frontend Changes

1. Edit source files in `web/src/`
2. Vite dev server hot-reloads automatically
3. Changes visible immediately at `http://localhost:3000/`

### Making Backend Changes

1. Edit source files in `api/` or `core_lib/`
2. Backend auto-reloads (dev_entrypoint.sh uses `--reload`)
3. Changes visible immediately at `http://localhost:8000/`

### Running Backend Tests

```bash
cd /Users/colin/Development/sc-oam-app/api
pytest tests/
```

### Running Frontend Tests

```bash
cd /Users/colin/Development/sc-oam-app/web
npm test
```

---

## Development Environment Configuration

| Variable | Default | Description |
|----------|---------|-------------|
| SERVICE_BASE_PORT | 8001 | Backend port |
| SERVICE_FRONTEND_PORT | 3001 | Frontend port |
| ENVIRONMENT | dev | Environment name |
| VITE_API_BASE | http://localhost:8001/api | Frontend API URL |
| DATABASE_URL | sqlite:///./database.db | Database URL |

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Frontend not hot-reloading | Check that source files are being modified |
| Backend not reloading | Check dev_entrypoint.sh uses --reload flag |
| Database locked | Delete db.sqlite file and restart |
| Port already in use | Change --base-port or --frontend-port |

## DEV → QA Promotion Workflow

Changes to the sc-oam-app codebase should follow this workflow when promoting from Development to QA:

### 1. Develop in DEV (ports 8001/3001)

- Make code changes in `api/`, `core_lib/`, `agents/`, or `web/src/`
- Test the changes against the DEV environment at `http://localhost:8001/api` and `http://localhost:3001/`
- Verify the feature works end-to-end (e.g., extraction pipeline, pause/resume, progress reporting)

### 2. Validate in DEV before touching QA

- Run the frontend build: `cd web && npm run build`
- Verify the built bundle contains the expected changes
- Confirm all API endpoints return expected responses
- Check Docker container logs for errors

### 3. Promote to QA (ports 8000/3000) — only when DEV is validated

**⚠️ Important:** Do **not** restart or rebuild the QA environment while it is processing an active extraction.

1. Deploy the same code changes to QA: `./run.sh qa core --base-port 8000 --frontend-port 3000`
2. If the QA backend container needs rebuilding: `docker compose -f docker-compose.yml -f docker-compose.qa.yml -f docker-compose.agent.core.yml up -d --build backend`
3. If the QA frontend needs rebuilding: `docker compose -f docker-compose.yml -f docker-compose.qa.yml -f docker-compose.agent.web.yml up -d --build frontend`
4. Verify QA health: `curl http://localhost:8000/api/status`
5. Confirm the Game Agent is registered and heartbeating
6. Re-test the feature in QA to confirm it works under QA conditions

### 4. Port Summary

| Environment | Backend | Frontend | Use Case |
|-------------|---------|----------|----------|
| **DEV** | 8001 | 3001 | Development, debugging, proving changes |
| **QA** | 8000 | 3000 | QA testing, release validation |

---

**Last Updated:** 2026-11-28