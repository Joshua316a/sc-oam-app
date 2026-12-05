# Agent Identity & Credentials Pattern

**Version:** 1.0  
**Date:** 2026-12-05  
**Project:** sc-oam-app  
**Status:** Complete  
**Applies to:** `api/routes/agents.py` — agent registration; `agents/game_agent/game_agent.py` — Game Agent startup

---

## 1. Overview

The Agent Identity & Credentials pattern provides **stable, deterministic agent identity** across container rebuilds and restarts. Each Game Agent receives:

- A stable `agent_id` (UUID5 GUID derived from machine-id)
- A dedicated PostgreSQL role (`agent_<suffix>`)
- A dedicated PostgreSQL schema (`agent_<suffix>`)
- A deterministic password (SHA-256 derived from machine_id + agent_id)

This prevents duplicate agents in Core's registry and ensures the same host always gets the same credentials.

---

## 2. Agent ID Resolution

The `agent_id` is resolved in priority order:

| Priority | Source | Stability |
|----------|--------|-----------|
| 1 | Explicit `agent_id` argument to `OAMBaseAgent.__init__()` | Highest |
| 2 | `OAM_AGENT_ID` environment variable | High |
| 3 | UUID5 GUID from machine-id + port | Stable (default) |
| 4 | Container UUID | Moderate |
| 5 | Hostname | Unstable (fallback) |

### UUID5 Namespace

The UUID5 namespace is a **project-specific UUID** (`7c1f1b2a-3d4e-5f6a-7b8c-9d0e1f2a3b4c`), not the general UUID5 DNS namespace, to avoid collisions with other applications using the same machine-id.

### Machine ID Sources

| Source | OS | Stability |
|--------|----|-----------|
| `/etc/machine-id` | Linux | Stable (generated at OS install) |
| `/var/db/dbus/machine-id` | FreeBSD | Stable |
| `~/.config/sc-oam-app/machine-id` | Any (created on first run) | Stable |
| `$container_uuid` env var | Container | Moderate |
| `/run/host/container-uuid` file | Container (systemd) | Moderate |
| Hostname | Any | Unstable (fallback) |

Port number is appended to machine-id so multiple agents on the same host get distinct IDs.

---

## 3. Database Credentials

### Credential Creation (`_create_agent_db_credentials`)

On `POST /api/agents/register`, Core:

1. Derives a short suffix from the agent's UUID5 GUID (last 8 characters)
2. Creates a PostgreSQL role: `agent_<suffix>` with LOGIN + derived password
3. Creates a PostgreSQL schema: `agent_<suffix>` owned by that role
4. Returns `db_username`, `db_password`, and `db_schema` in the registration response

### Credential Format

| Field | Example | Description |
|-------|---------|-------------|
| `db_username` | `agent_b5d876ca` | PostgreSQL role name |
| `db_password` | `239de6cdb5c72147ba12239185602a9c` | SHA-256 derived (machine_id + agent_id) |
| `db_schema` | `agent_b5d876ca` | Schema owned by the role |

### Deterministic Password

```python
# api/routes/agents.py line 141
def _derive_agent_db_password(machine_id: str, agent_id: str) -> str:
    password_input = f"{machine_id}:{agent_id}"
    return hashlib.sha256(password_input.encode()).hexdigest()[:32]
```

Same host/machine-id always generates the same role/schema/password.

---

## 4. Registration Response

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

Credentials are also available via `GET /api/agents/{agent_id}/config`.

---

## 5. Game Agent Startup Behavior

### No Game Installation → No Registration

If the Game Agent starts without a valid Star Citizen installation at `GAME_ROOT_PATH`:

1. Logs: `"No Star Citizen installation found on this host. Game Agent will NOT register with Core..."`
2. Does NOT register with Core backend
3. Stops immediately (calls `self.stop()`)
4. Deregistration attempt is skipped gracefully (404 not found handled silently)

This prevents orphan agents with no environments from cluttering the Core registry.

### Required Startup Order

1. **Core environment first** (backend API + frontend + PostgreSQL)
2. **Game Agent second** (connects to Core backend via `OAM_CORE_BACKEND_URL`)

The Game Agent needs the backend API to be reachable before it can register.

---

## 6. Related Code

| File | Line(s) | Purpose |
|------|---------|---------|
| `api/routes/agents.py` | 134–144 | `_derive_agent_db_suffix`, `_derive_agent_db_password` |
| `api/routes/agents.py` | 158–227 | `_create_agent_db_credentials` |
| `api/routes/agents.py` | 520–560 | `POST /api/agents/register` endpoint |
| `api/routes/agents.py` | 2502–2558 | `GET`/`PUT /api/agents/{agent_id}/config` |
| `agents/game_agent/game_agent.py` | 136 | `self.db_schema` field |
| `agents/game_agent/game_agent.py` | 1414–1421 | Reading `db_schema` from config |
| `api/models/agent_config.py` | 11–30 | `AgentConfig` SQLAlchemy model |

---

## 7. Design Decisions

| Decision | Rationale |
|----------|-----------|
| UUID5 from machine-id | Stable across container rebuilds; same host = same agent |
| Project-specific UUID namespace | Avoids collisions with other applications |
| Port appended to machine-id | Multiple agents on same host get distinct IDs |
| SHA-256 password derivation | Deterministic; no password storage needed |
| Schema per agent | Isolates agent data; enables cross-agent queries |
| No game → no registration | Prevents orphan agents in registry |

---

## 8. Failure Modes

| Scenario | Behavior |
|----------|-----------|
| DB credential creation fails | Agent can still operate via HTTP API; `db_schema` is `None` |
| Machine-id file missing | Falls back to `~/.config/sc-oam-app/machine-id`, then container UUID, then hostname |
| Core backend unreachable | Game Agent cannot register; stops immediately |
| Duplicate agent_id | Core updates existing registration (upsert behavior) |

---

## 9. Related Documentation

- `docs/database/schema.md` — Per-agent database schemas, cross-agent query examples
- `docs/database/postgresql-access.md` — PostgreSQL access management for remote Game Agents
- `docs/architecture/backend.md` — Agent registration, autodiscovery, heartbeat
- `docs/architecture/reference-db-multi-schema-pattern.md` — Multi-schema data access pattern
- `AGENTS.md` — Game Agent Identity & Extraction Architecture
