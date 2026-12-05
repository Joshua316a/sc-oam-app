# Serial Extraction Lock Pattern

**Version:** 1.0  
**Date:** 2026-12-05  
**Project:** sc-oam-app  
**Status:** Complete  
**Applies to:** `api/routes/agents.py` — `acquire_extraction_lock` / `release_extraction_lock` endpoints

---

## 1. Overview

The Serial Extraction Lock pattern ensures **only one Game Agent can extract a given build at a time**. This prevents parallel extraction of the same build by multiple agents, which would cause:

- Duplicate database registrations
- I/O contention on the host's `.p4k` archives
- Corrupt or interleaved extraction state

The lock is keyed by `build_number` and held by a specific `agent_id`. Only the lock holder can extract that build; other agents are rejected with a `locked=false` response indicating who holds the lock.

---

## 2. API Endpoints

### Acquire Lock

```
POST /api/agents/builds/{build_number}/extraction-lock
```

**Request body:**
```json
{
  "agent_id": "gameagnt-b5d876ca..."
}
```

**Response (lock acquired):**
```json
{
  "locked": true,
  "build_number": 12913470,
  "agent_id": "gameagnt-b5d876ca...",
  "held_by": "gameagnt-b5d876ca...",
  "message": "Lock acquired by gameagnt-b5d876ca...",
  "expires_at": "2026-12-05T14:30:00.000000"
}
```

**Response (lock held by another agent):**
```json
{
  "locked": false,
  "build_number": 12913470,
  "agent_id": "gameagnt-def45678...",
  "held_by": "gameagnt-b5d876ca...",
  "message": "Lock held by gameagnt-b5d876ca...",
  "expires_at": "2026-12-05T14:30:00.000000"
}
```

### Release Lock

```
DELETE /api/agents/builds/{build_number}/extraction-lock
```

**Request body:**
```json
{
  "agent_id": "gameagnt-b5d876ca..."
}
```

**Response:**
```json
{
  "status": "released",
  "build_number": 12913470,
  "agent_id": "gameagnt-b5d876ca...",
  "message": "Lock released by gameagnt-b5d876ca..."
}
```

---

## 3. Implementation Details

### Persistence

Locks are persisted to PostgreSQL via the `ExtractionLock` SQLAlchemy model for reliability across sessions and restarts:

| Column | Type | Description |
|--------|------|-------------|
| `build_number` | INTEGER | Primary key, identifies the build |
| `agent_id` | STRING | ID of the agent holding the lock |
| `acquired_at` | DATETIME | When the lock was acquired |
| `expires_at` | DATETIME | Auto-expiry timestamp (24 hours) |
| `reason` | STRING | Why the lock was acquired (`manual`, `extraction`) |

**Auto-expiry:** Locks expire after 24 hours if not manually released. This prevents orphaned locks from blocking extraction forever if an agent crashes or goes offline.

### Concurrency Safety

An in-memory `threading.RLock` (`_build_extraction_lock_lock`) guards the in-memory dict (`_build_extraction_lock`) for fast lookups, while PostgreSQL serves as the durable source of truth.

### Lock Acquisition Logic

1. Query PostgreSQL for an existing lock on the `build_number`
2. If a lock exists and is held by a **different** agent → reject with `locked=false`
3. If a lock exists and is held by the **same** agent → renew (update `acquired_at` and `expires_at`)
4. If no lock exists → create a new lock row

---

## 4. Usage Flow

```
Agent A                              Agent B
  │                                      │
  │  POST /builds/12913470/extraction-lock │
  │  {agent_id: "agent-A"}                │
  │                                      │
  │  ← {locked: true, held_by: "agent-A"} │
  │                                      │
  │  [Agent A extracts build]             │
  │                                      │
  │                                      │  POST /builds/12913470/extraction-lock
  │                                      │  {agent_id: "agent-B"}
  │                                      │
  │                                      │  ← {locked: false, held_by: "agent-A"}
  │                                      │  [Agent B is rejected]
  │                                      │
  │  DELETE /builds/12913470/extraction-lock │
  │  {agent_id: "agent-A"}                │
  │                                      │
  │  ← {status: "released"}               │
  │                                      │
  │                                      │  POST /builds/12913470/extraction-lock
  │                                      │  {agent_id: "agent-B"}
  │                                      │
  │                                      │  ← {locked: true, held_by: "agent-B"}
```

---

## 5. Related Code

| File | Line(s) | Purpose |
|------|---------|---------|
| `api/routes/agents.py` | 1704–1785 | `acquire_extraction_lock` endpoint |
| `api/routes/agents.py` | 1788–1840 | `release_extraction_lock` endpoint |
| `api/models/extraction_lock.py` | — | SQLAlchemy model for lock persistence |
| `api/routes/agents.py` | 118 | `_build_extraction_lock` in-memory dict |
| `api/routes/agents.py` | 120 | `_build_extraction_lock_lock` threading lock |

---

## 6. Design Decisions

| Decision | Rationale |
|----------|-----------|
| PostgreSQL persistence | Survives agent restarts; survives container rebuilds |
| 24-hour auto-expiry | Prevents orphaned locks from blocking forever |
| Same-agent renewal | Allows an agent to re-acquire without releasing first |
| Only lock holder can release | Prevents agents from stealing each other's locks |
| In-memory cache + durable store | Fast lookups + crash safety |

---

## 7. Failure Modes

| Scenario | Behavior |
|----------|----------|
| Agent crashes while holding lock | Lock auto-expires after 24 hours |
| Agent goes offline | Lock auto-expires after 24 hours |
| Two agents race to acquire | PostgreSQL serializes; one wins, one gets `locked=false` |
| Lock holder releases twice | Second release returns `not_held` |
| Non-holder tries to release | Returns `denied` with `held_by` |

---

## 8. Related Documentation

- `docs/database/schema.md` — `extraction_databases` table, database registration
- `docs/architecture/backend.md` — Agent registration, extraction job progress tracking
- `docs/architecture/reference-db-multi-schema-pattern.md` — Multi-schema data access pattern
