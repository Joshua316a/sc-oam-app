# API Reference

**Version:** 1.0  
**Date:** 2026-11-20  
**Project:** sc-oam-app  

---

## Overview

The sc-oam-app backend is a FastAPI application that provides RESTful API endpoints for managing game data, features, authentication, and configuration. All API endpoints return JSON responses.

**Base URL:** `http://localhost:8000`  
**API Base Path:** `/api`  
**API Documentation:** `http://localhost:8000/docs` (Swagger UI)  
**Alternative Docs:** `http://localhost:8000/redoc` (ReDoc)

---

## Authentication Endpoints

### POST /api/auth/local_admin/login

Authenticate as a local admin user.

**Request Body:**
```json
{
  "username": "string",
  "password": "string"
}
```

**Response (Success):**
```json
{
  "status": "success",
  "message": "Local admin login successful (demo account)",
  "auth_tier": "local_admin",
  "username": "admin"
}
```

**Response (Error):**
```json
{
  "status": "error",
  "message": "Invalid username or password"
}
```

---

## Feature Endpoints

### GET /api/features

Retrieve all available features.

**Response:**
```json
{
  "features": [
    {
      "id": "fleet",
      "name": "Fleet",
      "description": "Operations endpoint for Fleet",
      "route": "/dev/fleet",
      "icon": "🚢"
    },
    {
      "id": "inventory",
      "name": "Inventory",
      "description": "Operations endpoint for Inventory",
      "icon": "📦",
      "route": "/dev/inventory"
    },
    {
      "id": "blueprints",
      "name": "Blueprints",
      "description": "Operations endpoint for Blueprints",
      "icon": "📐",
      "route": "/dev/blueprints"
    },
    {
      "id": "extraction",
      "name": "Extraction",
      "description": "Operations endpoint for Extraction",
      "icon": "⛏️",
      "route": "/dev/extraction"
    }
  ]
}
```

---

## Feature Endpoints (Feature-Specific)

Each feature has its own endpoint under `/dev/{feature-id}`:

| Feature | Endpoint | Description |
|---------|----------|-------------|
| Fleet | `GET /dev/fleet` | Fleet management operations |
| Inventory | `GET /dev/inventory` | Inventory management |
| Blueprints | `GET /dev/blueprints` | Blueprint management |
| Extraction | `GET /dev/extraction` | Extraction operations |

---

## Authentication Tiers

The application supports three authentication tiers:

| Tier | Description | Endpoint |
|------|-------------|----------|
| OS | Operating system authentication | Not yet implemented |
| Google | Google OAuth authentication | `GET /api/auth/google/login` |
| Local Admin | Local admin username/password | `POST /api/auth/local_admin/login` |

### Auth Status

**GET /api/auth/status**

Returns the current authentication status for all tiers:

```json
{
  "authenticated": false,
  "auth_tier": null,
  "user": null,
  "tiers": {
    "os": {
      "active": false
    },
    "google": {
      "active": false,
      "user": {},
      "since": null
    },
    "rsi": {
      "active": false,
      "since": null
    },
    "local_admin": {
      "active": false,
      "since": null
    }
  }
}
```

---

## Error Handling

All API endpoints return standard HTTP status codes:

| Status Code | Meaning |
|-------------|---------|
| 200 | Success |
| 400 | Bad Request - Invalid request parameters |
| 401 | Unauthorized - Authentication required |
| 403 | Forbidden - Insufficient permissions |
| 404 | Not Found - Resource not found |
| 500 | Internal Server Error - Server error |

Error responses follow this format:

```json
{
  "status": "error",
  "message": "Error description"
}
```

---

## Agent Registration & Discovery Endpoints

### POST /api/agents/register

Register an agent with the Core backend for autodiscovery. Called by agents on startup via `OAMBaseAgent`.

**Request Body:**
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

**Response (Success):**
```json
{
  "status": "registered",
  "agent_id": "monitoring-01",
  "message": "Agent 'monitoring-01' (monitoring) registered"
}
```

---

### GET /api/agents/list

Return all registered agents with their current status. Used by the frontend Settings UI to display discovered agents.

**Response:**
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
      "last_heartbeat": 1795506189.9409032
    }
  ],
  "total": 1
}
```

---

### GET /api/agents/{agent_id}

Return details for a single registered agent.

**Response:** Same agent object as in the list response.

**Error (404):**
```json
{
  "detail": "Agent 'monitoring-01' not found"
}
```

---

### PUT /api/agents/{agent_id}/heartbeat

Update an agent's heartbeat timestamp to keep it registered. Agents call this periodically (default every 30s). If an agent misses heartbeats for longer than 90 seconds, its status shows as "stale" in the agent list.

**Request Body:**
```json
{
  "agent_id": "monitoring-01",
  "status": "running",
  "capabilities": ["monitoring", "health-checks"],
  "metadata": {}
}
```

**Response:**
```json
{
  "status": "ok",
  "agent_id": "monitoring-01",
  "heartbeat_at": 1795506189.9409032
}
```

---

### DELETE /api/agents/{agent_id}

Remove an agent from the registry. Called on graceful agent shutdown.

**Response:**
```json
{
  "status": "deregistered",
  "agent_id": "monitoring-01"
}
```

---

### GET /api/agents/discover

Trigger a manual discovery scan. Returns all currently registered agents with active/stale counts.

**Response:**
```json
{
  "discovered": 2,
  "active": 1,
  "stale": 1,
  "agents": [...]
}
```

### GET /api/agents/{agent_id}/config

Get configuration for a specific agent (pause_at_transition, auto_extract, game_root_path, and DB credentials).

**Response:**
```json
{
  "agent_id": "gameagnt-579243f6-e9cc-58a0-8140-b5d876ca0390",
  "pause_at_transition": false,
  "auto_extract": {},
  "game_root_path": null,
  "db_username": "agent_b5d876ca",
  "db_password": "239de6cdb5c72147ba12239185602a9c",
  "db_schema": "agent_b5d876ca"
}
```

**Error (404):**
```json
{
  "detail": "Agent 'gameagnt-...' not found"
}
```

### PUT /api/agents/{agent_id}/config

Update configuration for a specific agent (pause_at_transition, auto_extract, game_root_path).

**Request Body:**
```json
{
  "pause_at_transition": true,
  "auto_extract": {"LIVE": {"build_number": 12913470, "enabled": true}},
  "game_root_path": "/game/data"
}
```

**Response:**
```json
{
  "status": "ok",
  "agent_id": "gameagnt-...",
  "config": {
    "pause_at_transition": true,
    "auto_extract": {...},
    "game_root_path": "/game/data"
  },
  "message": "Configuration updated for agent 'gameagnt-...'"
}
```

### POST /api/agents/{agent_id}/extract

Request extraction on a specific Game Agent. Optional body field `pause_at_transition` (bool) overrides the agent-level config for this job only.

**Request Body:**
```json
{
  "environment": "LIVE",
  "build_number": 12913470,
  "force": false,
  "pause_at_transition": true
}
```

**Response:**
```json
{
  "status": "accepted",
  "job_id": "extract-2d82d5e1f38c",
  "agent_id": "gameagnt-...",
  "environment": "LIVE",
  "build_number": 12913470,
  "pause_at_transition": true,
  "message": "Extraction job extract-2d82d5e1f38c created for agent gameagnt-... on LIVE"
}
```

**Error (404):**
```json
{
  "detail": "Agent 'gameagnt-...' not found"
}
```

**Error (400):**
```json
{
  "detail": "Agent 'gameagnt-...' is not a Game Agent (type: web)"
}
```

### GET /api/agents/jobs

List all extraction jobs tracked by Core. Used by the Control Pane UI to display job status and progress.

**Response:**
```json
{
  "jobs": [
    {
      "job_id": "extract-2d82d5e1f38c",
      "agent_id": "gameagnt-...",
      "agent_type": "gameagnt",
      "environment": "LIVE",
      "build_number": 12913470,
      "status": "running",
      "requested_by": "frontend",
      "requested_at": 1795806210.5112257,
      "started_at": 1795806210.5149033,
      "completed_at": null,
      "error_message": null,
      "progress": 42.5,
      "current_phase": "Processing: Data.p4k",
      "files_processed": 42,
      "total_files": 99,
      "databases_created": [],
      "record_counts": {}
    }
  ],
  "total": 1
}
```

### GET /api/agents/jobs/{job_id}

Get details of a specific extraction job.

**Response:** Same job object as in the list response.

**Error (404):**
```json
{
  "detail": "Extraction job 'extract-...' not found"
}
```

### GET /{agent_id}/extract-pending

Check if there's a pending extraction request for this agent (called by Game Agent polling).

**Response:**
```json
{
  "pending": true,
  "jobs": [...],
  "count": 1
}
```

### POST /jobs/{job_id}/status

Update extraction job status (called by Game Agent to report progress and completion).

**Request Body:**
```json
{
  "status": "running",
  "started_at": 1795806210.5149033,
  "progress": 42.5,
  "current_phase": "Processing: Data.p4k",
  "files_processed": 42,
  "total_files": 99
}
```

**Response:**
```json
{
  "status": "ok",
  "job_id": "extract-...",
  "updated_status": "running",
  "progress": 42.5
}
```

**Error (404):**
```json
{
  "detail": "Extraction job 'extract-...' not found"
}
```



## Rate Limiting

Currently, there is no rate limiting implemented. All endpoints can be called without rate limits.

---

## CORS

CORS is configured to allow requests from `http://localhost:3000` (frontend development server).

---

## Version History

| Version | Date | Changes |
|---------|------|---------|
| 1.0 | 2026-11-20 | Initial API specification |
| 1.1 | 2026-11-24 | Added Agent Registration & Discovery endpoints (/api/agents/*) |
| 1.2 | 2026-11-27 | Reference DB + Agent DB Credentials: GET/PUT /api/agents/{agent_id}/config (pause_at_transition, auto_extract, game_root_path, db credentials), GET/POST /api/agents/jobs and /api/agents/jobs/{job_id} (extraction job progress), GET /{agent_id}/extract-pending, POST /jobs/{job_id}/status |
