# Reference DB Multi-Schema Data Access Pattern

**Version:** 1.0  
**Date:** 2026-12-05  
**Project:** sc-oam-app  
**Status:** Complete  
**Applies to:** Table Viewer, Game Agent data ingestion, cross-agent data queries

---

## 1. Overview

sc-oam-app uses a **multi-schema PostgreSQL architecture** where each Game Agent receives a dedicated schema for direct, high-performance data ingestion. The Table Viewer (frontend) reads extracted data back from these tables via the Core API. This document explains:

- Why table names can exist in multiple schemas
- How `information_schema.columns` queries must be schema-filtered
- The distinction between `extraction_databases` (tracking registry) and actual RefDb data tables
- How to safely query across agent schemas
- Design patterns for maintaining this architecture

---

## 2. Multi-Schema Architecture

### 2.1 One Schema Per Game Agent

When a Game Agent registers with Core, `_create_agent_db_credentials()` in `api/routes/agents.py` creates:

| Resource | Naming Pattern | Owner | Purpose |
|----------|---------------|-------|---------|
| PostgreSQL Role | `agent_<last-8-chars-of-agent-GUID>` | Core (admin) | Login role with derived password |
| PostgreSQL Schema | `agent_<last-8-chars-of-agent-GUID>` | The role above | Isolated namespace for agent's tables |

**Example:**
```json
{
  "agent_id": "gameagnt-b5d876ca...",
  "short_name": "GameAgent-b5d876ca",
  "db_username": "agent_b5d876ca",
  "db_schema": "agent_b5d876ca",
  "db_password": "239de6cdb5c72147ba12239185602a9c"
}
```

Same host/machine-id → same UUID5 → same role/schema/password (deterministic).

### 2.2 Tables Are Physically Separate Per Schema

Each agent schema contains its own physical copies of:

- `raw_entries` — extracted file metadata from `.p4k` archives
- `parsed_content` — parsed XML/socpak content
- `oam_records` — DataCore records from `Game2.dcb`

These are **not views** into a shared table. They are completely separate physical tables that happen to share the same name across schemas:

```
public.raw_entries              ← Core canonical (if populated)
agent_b5d876ca.raw_entries      ← Game Agent 1's data
agent_def45678.raw_entries      ← Game Agent 2's data
```

### 2.3 The `public` Schema

`public` is PostgreSQL's default schema and serves as Core's "master" namespace:

- Contains `extraction_databases` — Core's tracking/registry table
- Contains `agents`, `agent_configs`, `extraction_jobs`, `users`, `sessions`
- May contain canonical copies of RefDb tables if created by migrations without an explicit schema

---

## 3. Data Separation Model

| Concern | Mechanism | Scope |
|---------|-----------|-------|
| Per-Agent isolation | PostgreSQL **schemas** | Separate physical tables per agent |
| Per-Environment isolation | `job_id` in composite PK | Same table, different rows |
| Per-Run isolation | `job_id` in composite PK | Same table, different rows |
| Database metadata | `extraction_databases` table in `public` | Core's tracking/registry |

### Multiple Extraction Runs in Same Environment (Same Agent)

Multiple runs in the same environment (same agent) coexist in the same physical table, distinguished by `job_id`:

| file_path | source_file | job_id |
|-----------|-------------|--------|
| `/Data.p4k/xyz` | `Data.p4k` | `extract-001` |
| `/Data.p4k/xyz` | `Data.p4k` | `extract-002` |

The Table Viewer filters by `job_id` when loading rows:

```sql
WHERE COALESCE(job_id, database_tag) = :job_id
```

This means **one extraction run at a time** is shown in the viewer, even though all runs are in the same table.

### Different Agents, Same Environment

They write to **different schemas** (e.g., `agent_abc123.raw_entries` vs `agent_def456.raw_entries`), completely isolated. Core's `extraction_databases` table in `public` tracks which agent schema holds which database's metadata.

---

## 4. `extraction_databases` vs Actual RefDb Data Tables

### `extraction_databases` — Core's Tracking Registry

**This is NOT an actual RefDb data table.** It lives in Core's `public` schema and stores **metadata** about each extracted database:

| Column | Purpose |
|--------|---------|
| `build_number`, `database_name` | Identifies build + database |
| `environment` | LIVE, OLD, PTU, etc. |
| `database_tag` | `{release_version}-{environment}-{build_number}` |
| `job_id` | Links to the extraction job that built it |
| `loaded_at` / `enabled` | Whether database is currently open/active |
| `record_counts` | JSON dict of rows per category |
| `database_type` | `reference`, `profile`, `log_analysis`, `game_config`, `management` |
| `is_read_only` | Reference DBs are read-only |
| `locked_by_agent_id` | Which agent has it open |

### Actual RefDb Data Tables

`raw_entries`, `parsed_content`, `oam_records` live in agent schemas (`agent_<suffix>`) or potentially `public`. These contain the actual extracted data rows.

---

## 5. The Duplicate Columns Bug (Root Cause)

### The Problem

`get_database_table_rows` in `api/routes/agents.py` queried `information_schema.columns` **without filtering by schema**:

```sql
-- Before (buggy): scans ALL schemas
SELECT column_name, data_type 
FROM information_schema.columns 
WHERE table_name = :table_name 
ORDER BY ordinal_position
```

Since `raw_entries` exists in `public` AND every agent schema, the query returned the column list **once per schema**:

| Schema | raw_entries columns returned |
|--------|-----------------------------|
| `public` | job_id, database_tag, file_path, compressed_size, file_size, source_file |
| `agent_b5d876ca` | job_id, database_tag, file_path, compressed_size, file_size, source_file |
| `agent_def45678` | job_id, database_tag, file_path, compressed_size, file_size, source_file |

**Result:** 3× duplicate columns in the Table Viewer for `raw_entries` and `oam_records`.

### Why `extraction_databases` Was Not Affected

`extraction_databases` only exists in `public` (it's Core's metadata table, not agent data). The unfiltered query returned its columns exactly once.

### The Fix

Added `AND table_schema = 'public'` to restrict to Core's canonical schema:

```sql
-- After (fixed): only public schema
SELECT column_name, data_type 
FROM information_schema.columns 
WHERE table_name = :table_name 
  AND table_schema = 'public'
ORDER BY ordinal_position
```

**File:** `api/routes/agents.py` — `get_database_table_rows` function

---

## 6. Cross-Agent Data Queries

Other agents (Fleet Manager, Warehouse Manager) can query any Game Agent's schema directly via PostgreSQL:

```sql
-- Connect as the target agent's role
PGPASSWORD=<agent_password> psql \
  -U <agent_username> -d sc_oam_qa

SET search_path TO agent_b5d876ca;

-- Query extracted data
SELECT * FROM raw_entries LIMIT 100;
SELECT * FROM parsed_content WHERE content_type = 'xml' LIMIT 50;
```

### Safe Identifier Quoting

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

When writing to agent schemas from Python:

```python
pg_sql.SQL("INSERT INTO {}.raw_entries (...) VALUES (%s, ...)").format(
    pg_sql.Identifier(self.db_schema) if self.db_schema else pg_sql.Identifier("public")
)
```

---

## 7. Table Viewer Data Flow

### Opening a Database

1. User opens Database A in the Reference DB Control UI
2. Frontend sets `openedDatabase = {build_number: N, databaseName: "db_name"}`
3. Frontend sets `loaded_at = True` on DB A and `loaded_at = False` on all others
4. Table Viewer queries tables via Core API:
   - `GET /api/agents/builds/{build_number}/databases/{database_name}/tables` — list tables
   - `GET /api/agents/builds/{build_number}/databases/{database_name}/tables/{table_name}/rows` — paginated rows (filtered by `job_id`)

### Switching Databases

1. User opens Database B
2. Frontend sets `loaded_at = True` on DB B, `loaded_at = False` on DB A
3. Table Viewer queries Database B's data only

**Key rule:** Only one database can have `loaded_at = True` at any time. Only one database can be "open" in the frontend at a time.

---

## 8. Design Patterns for Developers

### Pattern 1: Schema-Filtered Metadata Queries

When querying `information_schema.columns`, `information_schema.tables`, or similar metadata views, **always filter by `table_schema`** unless you intentionally want cross-schema results:

```sql
-- Correct: schema-filtered
SELECT column_name, data_type 
FROM information_schema.columns 
WHERE table_name = :table_name 
  AND table_schema = 'public'

-- Incorrect: scans all schemas (causes duplicates)
SELECT column_name, data_type 
FROM information_schema.columns 
WHERE table_name = :table_name
```

### Pattern 2: Per-Agent Schema Writes

Game Agents write to their own schema using `self.db_schema` (set once from config at registration):

```python
# All environments and runs use the same agent schema
pg_sql.Identifier(self.db_schema) if self.db_schema else pg_sql.Identifier("public")
```

Environment separation is handled by `job_id` at the row level, NOT by separate schemas or tables.

### Pattern 3: Table Viewer Row Filtering

When loading table rows, filter by the specific database's `job_id` (or `database_tag` for backward compatibility):

```sql
WHERE COALESCE(job_id, database_tag) = :job_id
```

This ensures only one extraction run's data is displayed at a time.

### Pattern 4: Deterministic Agent Identity

Agent role/schema names are deterministic — same host/machine-id always generates the same UUID5 GUID → same suffix → same role/schema/password. This enables:
- Stable agent identity across container rebuilds
- Cross-agent queries without credential discovery
- No orphan agents cluttering the registry

---

## 9. Files Changed for This Fix

| File | Change |
|------|--------|
| `api/routes/agents.py` | Added `AND table_schema = 'public'` to columns query in `get_database_table_rows` |
| `web/src/components/Layout/ReferenceDbControl.tsx` | Restored Table Viewer state declarations + `DatabaseBrowserControl` component |
| `web/src/components/Layout/RefDbTableViewerControl.tsx` | Fixed malformed JSX block; renamed export to `RefDbTableViewerControl` |

---

## 10. Related Documentation

- `docs/database/schema.md` — Database schema, per-agent schemas, Table Viewer filtering by `database_tag`
- `docs/database/postgresql-access.md` — PostgreSQL access management (LAN vs Advanced mode, pg_hba.conf)
- `docs/architecture/backend.md` — Agent registration, per-agent schemas, extraction job progress tracking
- `docs/architecture/overview.md` — High-level architecture, Reference DB UI commands
