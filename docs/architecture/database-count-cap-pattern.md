# Database Count Cap & Pruning Pattern

**Version:** 1.0  
**Date:** 2026-12-05  
**Project:** sc-oam-app  
**Status:** Complete  
**Applies to:** `api/routes/agents.py` — database registration with `MAX_DATABASES` cap and `OAM_MAX_DATABASES` environment variable

---

## 1. Overview

The Database Count Cap pattern enforces a **maximum limit on the number of extracted databases** across all environments. When a new database is registered and the cap is exceeded, the **oldest database** (by `extracted_at`) is pruned to make room.

This prevents unbounded disk usage, since each extracted database can be hundreds of MBs to GBs in size.

**Default cap:** 10 databases (`OAM_MAX_DATABASES` environment variable)

---

## 2. Configuration

### Environment Variable

| Variable | Default | Description |
|----------|---------|-------------|
| `OAM_MAX_DATABASES` | `10` | Maximum databases across ALL environments |

### Code Constant

```python
# api/routes/agents.py line 114
MAX_DATABASES = int(os.getenv("OAM_MAX_DATABASES", "10"))
```

---

## 3. Pruning Logic

The pruning occurs during database registration (`POST /api/agents/builds/{build_number}/databases`):

### Step 1: Check for Existing Database

If a database with the same `database_tag` already exists:

| Existing DB State | Build Number Comparison | Action |
|-------------------|------------------------|--------|
| Exists, has rows | Existing build >= new build | Block re-extraction (return error) |
| Exists, empty (0 rows) | Any | Delete existing, allow re-extraction |
| Exists, has rows | New build > existing build | Allow re-extraction (fall through to cap check) |

### Step 2: Enforce Count Cap

```python
# api/routes/agents.py lines 2101–2108
total_dbs = db.query(ExtractionDatabase).count()
if total_dbs >= MAX_DATABASES:
    # Prune oldest database by extracted_at to make room
    oldest = db.query(ExtractionDatabase).order_by(
        ExtractionDatabase.extracted_at.asc()
    ).first()
    if oldest is not None:
        db.delete(oldest)
        db.commit()
```

**Pruning criteria:** The database with the oldest `extracted_at` timestamp is deleted, regardless of environment or build number.

### Step 3: Register New Database

The new `ExtractionDatabase` row is inserted with `enabled=True` by default.

---

## 4. Background Agent Pruning

Separate from the database count cap, a background thread prunes **stale agents** from the in-memory registry every 60 seconds:

```python
# api/routes/agents.py lines 356–387
def _prune_stale_agents() -> int:
    now = time.time()
    to_remove = []
    for agent_id, info in _agents.items():
        if info.status != "stale":
            continue
        if info.last_heartbeat is None:
            continue
        if now - info.last_heartbeat > STALE_PRUNE_THRESHOLD_SECONDS:
            to_remove.append(agent_id)
    for agent_id in to_remove:
        del _agents[agent_id]
        _save_registry()
    return len(to_remove)

_prune_thread = threading.Thread(target=_prune_loop, daemon=True)
_prune_thread.start()
```

**Stale threshold:** Agents with no heartbeat for `STALE_PRUNE_THRESHOLD_SECONDS` are removed from the registry.

---

## 5. Usage Flow

```
1. Agent registers Database #11 (cap = 10)
   │
   ▼
2. Count query: total_dbs = 10
   │
   ▼
3. 10 >= 10 → cap exceeded
   │
   ▼
4. Find oldest DB by extracted_at: Database #3 (extracted 3 days ago)
   │
   ▼
5. DELETE Database #3 from PostgreSQL
   │
   ▼
6. INSERT new Database #11
   │
   ▼
7. Return {status: "registered", ...}
```

---

## 6. Related Code

| File | Line(s) | Purpose |
|------|---------|---------|
| `api/routes/agents.py` | 114 | `MAX_DATABASES` constant |
| `api/routes/agents.py` | 2101–2108 | Cap enforcement + pruning during registration |
| `api/routes/agents.py` | 356–387 | `_prune_stale_agents` background function |
| `api/routes/agents.py` | 377–387 | `_prune_loop` background thread (60s interval) |
| `api/models/extraction_database.py` | — | `ExtractionDatabase` SQLAlchemy model |

---

## 7. Design Decisions

| Decision | Rationale |
|----------|-----------|
| Cap applies across ALL environments | Prevents total disk exhaustion regardless of environment mix |
| Prune by `extracted_at` (oldest first) | Removes least-recently-extracted data; keeps recent builds |
| Empty databases can be replaced | Allows re-extraction of failed/empty extractions without consuming a slot |
| Background thread for stale agents | Cleans up in-memory registry independently of database pruning |
| 60-second prune interval | Balances cleanup responsiveness with CPU overhead |

---

## 8. Failure Modes

| Scenario | Behavior |
|----------|----------|
| Cap = 0 or negative | All registrations prune everything; effectively no databases retained |
| Database deletion fails | Transaction rolls back; new registration also fails |
| `extracted_at` is NULL | NULL sorts first in ASC order → NULL-date DBs pruned first |
| Concurrent registrations | Database transaction serializes; one wins, others may see cap exceeded |

---

## 9. Related Documentation

- `docs/database/schema.md` — `extraction_databases` table schema, `extracted_at` field
- `docs/database/postgresql-access.md` — PostgreSQL access for remote Game Agents
- `docs/architecture/backend.md` — Agent registration, heartbeat, stale detection
- `docs/architecture/reference-db-multi-schema-pattern.md` — Multi-schema data access pattern
