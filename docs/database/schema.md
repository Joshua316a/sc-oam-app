# Database Schema Documentation

**Version:** 1.0  
**Date:** 2026-11-27  
**Project:** sc-oam-app  
**Status:** Complete  

---

## Overview

The sc-oam-app uses two database systems depending on the environment:

- **Development:** SQLite (file-based, zero-configuration)
- **Production/QA:** PostgreSQL (client-server, production-ready)

Both databases use the same schema via SQLAlchemy ORM.

---

## Database Configuration

### Development (SQLite)

```ini
# .env file
DATABASE_URL=sqlite:///./database.db
```

The SQLite database file is stored in the `web/` directory.

### Production/QA (PostgreSQL)

```ini
# .env file
DATABASE_URL=postgresql://oam_user:oam_pass@db:5432/sc_oam_db
```

The PostgreSQL database runs in a Docker container and is accessed via Docker networking.

---

## Database Access Management

**⚠️ Important:** For production/QA deployments where Game Agents run on remote hosts on the LAN, PostgreSQL must be accessible from remote hosts while maintaining security. See **[PostgreSQL Access Management](postgresql-access.md)** for complete details on:

- Configuring PostgreSQL to listen on LAN interfaces
- `pg_hba.conf` access control with two modes (Standard/LAN-wide and Advanced/IP-specific)
- Runtime API endpoints to add/remove allowed IPs without restarting PostgreSQL
- SSL/TLS encryption requirements
- Game Agent connection strings
- Firewall configuration

The two modes are:

| Mode | Description | Use Case |
|------|-------------|----------|
| **Standard (Default)** | Any device on the LAN subnet can connect | Simple trusted LAN |
| **Advanced** | Only specific IP addresses can connect | Higher security, known Game Agent IPs |

---

## Database Schema

### Tables

Currently, the database stores:

| Table | Type | Constraints | Description |
|--------|------|-------------|-------------|
| **features** | TABLE | PRIMARY KEY, AUTOINCREMENT | Feature definitions (name, description, route, icon) |
| **agents** | TABLE | PRIMARY KEY, AUTOINCREMENT | Registered agents (agent_id, short_name, machine_id, host, port, etc.) |
| **agent_configs** | TABLE | PRIMARY KEY, agent_id | Per-agent config (pause_at_transition, pause_requested, auto_extract, game_root_path) |
| **extraction_jobs** | TABLE | PRIMARY KEY, agent_id | Extraction job tracking (status, progress, files_processed/total_files) |
| **users** | TABLE | PRIMARY KEY, AUTOINCREMENT | User accounts and authentication |
| **sessions** | TABLE | PRIMARY KEY, AUTOINCREMENT | User session data |

### Features Table

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| id | INTEGER | PRIMARY KEY, AUTOINCREMENT | Unique feature identifier |
| name | VARCHAR(100) | NOT NULL | Feature display name |
| description | TEXT | NULLABLE | Feature description |
| route | VARCHAR(200) | NOT NULL | API route endpoint |
| icon | VARCHAR(50) | NULLABLE | Emoji or icon identifier |

### Sample Data

| id | name | description | route | icon |
|------|------|-------------|-------|------|
| fleet | Fleet | Operations endpoint for Fleet | /dev/fleet | 🚢 |
| inventory | Inventory | Operations endpoint for Inventory | /dev/inventory | 📦 |
| blueprints | Blueprints | Operations endpoint for Blueprints | /dev/blueprints | 📐 |
| extraction | Extraction | Operations endpoint for Extraction | /dev/extraction | ⛏️ |

### Agent Configs Table

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| agent_id | STRING | PRIMARY KEY | Unique agent identifier |
| pause_at_transition | BOOLEAN | DEFAULT FALSE | Pause extraction at phase transitions |
| pause_requested | BOOLEAN | DEFAULT FALSE | Pause requested at next transition (resumable) |
| auto_extract | JSONB | DEFAULT {} | Auto-extract configuration per environment |
| game_root_path | STRING | NULLABLE | Configured game root path |
| created_at | DATETIME | NOT NULL | Record creation timestamp |
| updated_at | DATETIME | NOT NULL | Last update timestamp |

### Extraction Jobs Table

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| job_id | STRING | PRIMARY KEY | Unique job identifier |
| agent_id | STRING | INDEXED, NOT NULL | Target Game Agent ID |
| agent_type | STRING | DEFAULT "gameagnt" | Agent type |
| environment | STRING | NOT NULL | Game environment being extracted |
| build_number | INTEGER | NULLABLE | Build number being extracted |
| status | STRING | DEFAULT "pending" | pending \| running \| completed \| failed \| cancelled |
| requested_by | STRING | DEFAULT "frontend" | Who requested the extraction |
| requested_at | FLOAT | NOT NULL | Request timestamp (epoch) |
| started_at | FLOAT | NULLABLE | Start timestamp |
| completed_at | FLOAT | NULLABLE | Completion timestamp |
| error_message | STRING | NULLABLE | Error message if failed |
| progress | FLOAT | DEFAULT 0.0 | Extraction progress percentage (0-100) |
| current_phase | STRING | NULLABLE | Current extraction phase |
| files_processed | INTEGER | DEFAULT 0 | Number of p4k files processed |
| total_files | INTEGER | DEFAULT 0 | Total p4k files to process |
| databases_created | STRING | NULLABLE | JSON array of database paths created |
| record_counts | STRING | NULLABLE | JSON dict of records per category |
| pause_at_transition | BOOLEAN | DEFAULT FALSE | Per-job pause override (takes precedence over agent config for this job) |
| phase_config | STRING | NULLABLE | JSON string of phase config dict: {"phase_0_dcb": true, "phase_1_metadata": true, "phase_2_content": false} |
| completed_phases | STRING | NULLABLE | JSON string of list of completed phase names: ["phase_0_dcb", "phase_1_metadata"] |
| content_filter | STRING | NULLABLE | JSON string of content filter dict for Phase 2 cherry-picking: {"sub_phases": [{"name": "...", "path_patterns": [...], "record_types": [...]}]} |
| validate_correct | STRING | NULLABLE | JSON string of {phase: True/False} for validate/correct mode on already-completed phases |
| created_at | DATETIME | NOT NULL | Record creation timestamp |
| updated_at | DATETIME | NOT NULL | Last update timestamp |

### Database Type System

Each extracted database is classified by type, which determines its read/write permissions:

| Type | Read/Write | Description |
|------|-----------|-------------|
| `reference` | Read-only | Built from Star Citizen Game Data (p4k archives). Immutable reference data. |
| `profile` | Read-write | Per-player or per-organisation data for Pledges/Hangar/Cargo. |
| `log_analysis` | Read-write | Built from Game log files by Game Agent. Tracks gameplay activities. |
| `game_config` | Read-write | Player game configuration settings. |
| `management` | Read-write | OAM Core management/control data. |

### Database Type Rules

| Rule | Description |
|------|-------------|
| Default type | `reference` (read-only) |
| Only one enabled at a time | Only one database can be "enabled" (open) at any given time across ALL types and environments |
| Read-only enforcement | `is_read_only=true` prevents write operations. Reference DBs are always read-only. |
| Agent lock | `locked_by_agent_id` tracks which Game Agent has a read-write DB open |
| Loading a database | `POST /api/agents/builds/{build_number}/databases/{database_name}/load` disables all other enabled databases and sets `loaded_at` + `enabled=true` on the target |

### Open/Closed State Semantics

The Open/Closed state determines which database is currently "open" for browsing in the Table Viewer. This is **frontend session state** that is independent of the `loaded_at` database field.

| Field | Purpose | Type | Value Range |
|-------|---------|------|-------------|
| `enabled` | Visibility flag | boolean | `true` = visible in management list, `false` = hidden |
| `loaded_at` | Reference DB indicator | boolean | `True` = current Reference DB, `False` = not current |
| `openedDatabase` | Frontend session state | object\|null | The currently "open" database in the UI |

**Rules:**
1. Only one database can have `loaded_at = True` at any time.
2. Opening Database A sets `loaded_at = True` on A and `loaded_at = False` on all others.
3. Only one database can be "open" in the frontend at a time (`openedDatabase` state).
4. Opening DB A then opening DB B automatically closes A (sets A's `loaded_at` to `False`).
5. `isDatabaseOpen(db)` returns `True` only when `openedDatabase` matches `db` in frontend state — it does **not** fall back to `loaded_at`.

### Table Viewer Filtering by `database_tag`

When a database is opened, the Table Viewer queries **only** data belonging to that database:

| Table | Filter Condition |
|-------|-----------------|
| `raw_entries` | `WHERE database_tag = '4.10.2-LIVE-12913470_2026-12-01T20:50.db'` |
| `parsed_content` | `WHERE database_tag = '4.10.2-LIVE-12913470_2026-12-01T20:50.db'` |
| `oam_records` | `WHERE database_tag = '4.10.2-LIVE-12913470_2026-12-01T20:50.db'` |

**Before this fix:** All extracted data from all databases was mixed together in the Table Viewer regardless of which database was opened.

**After this fix:** Opening Database A shows only data from Database A. Opening Database B shows only data from Database B.

### Example Query Flow

1. User opens Database `4.10.2-LIVE-12913470_2026-12-01T20:50.db`
2. Frontend sets `openedDatabase = {build_number: 12913470, databaseName: "4.10.2-LIVE-12913470_2026-12-01T20:50.db"}`
3. Frontend sets `loaded_at = True` on this DB and `loaded_at = False` on all others
4. Table Viewer queries: `SELECT * FROM raw_entries WHERE database_tag = '4.10.2-LIVE-12913470_2026-12-01T20:50.db'`
5. User opens Database `4.9.0-OLD-12248363_2026-11-30T11:36.db`
6. Frontend sets `loaded_at = True` on OLD DB, `loaded_at = False` on LIVE DB
7. Table Viewer queries: `SELECT * FROM raw_entries WHERE database_tag = '4.9.0-OLD-12248363_2026-11-30T11:36.db'`

### Open/Closed State Semantics

The Open/Closed state determines which database is actively being viewed/edited in the Table Viewer. This is **frontend session state** that is separate from the `loaded_at` backend field.

| Field | Purpose | Type | Value Range |
|-------|---------|------|-------------|
| `enabled` | Visibility flag | boolean | `true` = visible in management list, `false` = hidden |
| `loaded_at` | Reference DB indicator | boolean | `True` = current Reference DB, `False` = not current |
| `openedDatabase` | Frontend session state | object/null | The currently "open" database in the UI |

**Rules:**
1. Only one database can have `loaded_at = True` at any time.
2. Opening Database A sets `loaded_at = True` on A and `loaded_at = False` on all others.
3. Only one database can be "open" in the frontend at a time (`openedDatabase`).
4. Opening DB A then opening DB B closes A automatically.
5. `isDatabaseOpen(db)` returns `true` only when `openedDatabase` matches `db` in the frontend session state — it does NOT fall back to `loaded_at`.

### Table Viewer Filtering by `database_tag`

When a database is opened, the Table Viewer queries only data belonging to that database:

| Table | Filter Condition |
|-------|-----------------|
| `raw_entries` | `WHERE database_tag = '4.10.2-LIVE-12913470_2026-12-01T20:50.db'` |
| `parsed_content` | `WHERE database_tag = '4.10.2-LIVE-12913470_2026-12-01T20:50.db'` |
| `oam_records` | `WHERE database_tag = '4.10.2-LIVE-12913470_2026-12-01T20:50.db'` |

**Before this fix:** All extracted data from all databases was mixed together in the Table Viewer regardless of which database was opened.

**After this fix:** Opening Database A shows only data from Database A. Opening Database B shows only data from Database B.

### Example Query Flow

1. User opens Database `4.10.2-LIVE-12913470_2026-12-01T20:50.db`
2. Frontend sets `openedDatabase = {build_number: 12913470, databaseName: "4.10.2-LIVE-12913470_2026-12-01T20:50.db"}`
3. Frontend sets `loaded_at = true` on this database, `loaded_at = false` on all others
4. Table Viewer queries: `SELECT * FROM raw_entries WHERE database_tag = '4.10.2-LIVE-12913470_2026-12-01T20:50.db'`
5. User opens Database `4.9.0-OLD-12248363_2026-11-30T11:36.db`
6. Frontend sets `loaded_at = true` on OLD DB, `loaded_at = false` on LIVE DB
7. Table Viewer queries: `SELECT * FROM raw_entries WHERE database_tag = '4.9.0-OLD-12248363_2026-11-30T11:36.db'`

#### ExtractionDatabase Table Columns (Type-Related)

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `database_type` | VARCHAR | NOT NULL, DEFAULT 'reference' | Database type: reference, profile, log_analysis, game_config, management |
| `is_read_only` | BOOLEAN | NOT NULL, DEFAULT true | Whether writes are allowed |
| `enabled` | BOOLEAN | NOT NULL, DEFAULT false | Whether this database is currently the active/open one |
| `locked_by_agent_id` | VARCHAR | NULLABLE | Which agent_id has this database open (for read-write profile/config/log dbs) |

### OamRecords Table

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| record_guid | UUID | PRIMARY KEY | GUID from Game2.dcb record (_RecordId_) |
| job_id | STRING | NOT NULL, part of PK | Extraction job ID |
| database_tag | STRING | INDEXED, NULLABLE | Human-readable database tag |
| phase_id | STRING(64) | INDEXED, NULLABLE, part of PK | Phase/sub-phase that extracted this record (e.g., "phase_0_dcb") |
| record_type | VARCHAR(64) | NOT NULL, INDEXED | Record type name (e.g., EntityClassDefinition, ItemTypeDefinition) |
| item_type_id | INTEGER | NULLABLE | SItemDefinition type ID |
| subtype_id | INTEGER | NULLABLE | SItemDefinition subtype ID |
| size_tier | VARCHAR(16) | NULLABLE | Size tier from record properties |
| grade_tier | VARCHAR(16) | NULLABLE | Grade tier from record properties |
| manufacturer | VARCHAR(64) | NULLABLE | Manufacturer from record properties |
| tags | TEXT[] | NULLABLE | Tags array from record properties |
| p4k_path | TEXT | NULLABLE, INDEXED | Path string resolved against Data.p4k |
| p4k_entry_hash | VARCHAR(64) | NULLABLE | Hash of the P4K entry |
| handle_tag | VARCHAR(8) | NULLABLE | Handle tag (0x0F, 0xFF, Untagged) |
| is_valid | BOOLEAN | DEFAULT FALSE | Whether the record is valid |
| ingest_timestamp | TIMESTAMP WITH TIME ZONE | DEFAULT NOW() | When the record was ingested |
| created_at | DATETIME | NOT NULL | Record creation timestamp |
| updated_at | DATETIME | NOT NULL | Last update timestamp |

Primary Key: (record_guid, job_id, phase_id)

### RawEntries Table

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| job_id | STRING | INDEXED, NOT NULL | Extraction job ID |
| database_tag | STRING | INDEXED, NULLABLE | Human-readable database tag |
| file_path | STRING | NOT NULL, INDEXED | File path inside Data.p4k |
| phase_id | STRING(64) | INDEXED, NULLABLE, part of PK | Phase/sub-phase that extracted this record (e.g., "phase_1_metadata") |
| compressed_size | BIGINT | DEFAULT 0 | Compressed file size |
| file_size | BIGINT | DEFAULT 0 | Uncompressed file size |
| source_file | STRING | INDEXED, NULLABLE | Source archive filename |
| created_at | DATETIME | NOT NULL | Record creation timestamp |
| updated_at | DATETIME | NOT NULL | Last update timestamp |

Primary Key: (file_path, source_file, job_id, phase_id)

### ParsedContent Table

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| job_id | STRING | INDEXED, NOT NULL | Extraction job ID |
| database_tag | STRING | INDEXED, NULLABLE | Human-readable database tag |
| file_path | STRING | NOT NULL, INDEXED | File path inside Data.p4k |
| phase_id | STRING(64) | INDEXED, NULLABLE, part of PK | Phase/sub-phase that extracted this record (e.g., "Vehicles - Models", "Audio") |
| content_type | STRING | INDEXED, NULLABLE | Content type (e.g., "xml", "socpak") |
| root_tag | STRING | NULLABLE | XML root element tag |
| element_count | INTEGER | DEFAULT 0 | Number of XML elements |
| content_length | INTEGER | DEFAULT 0 | Content length in bytes |
| parse_error | STRING | NULLABLE | Error message if parsing failed |
| extracted_fields | JSONB | DEFAULT {} | Extracted structured fields, includes `_sub_phase` key |
| created_at | DATETIME | NOT NULL | Record creation timestamp |
| updated_at | DATETIME | NOT NULL | Last update timestamp |

Primary Key: (file_path, job_id, phase_id)

### Per-Agent Database Schemas

Each Game Agent receives a dedicated PostgreSQL schema for direct database access:

| Component | Value | Description |
|-----------|-------|-------------|
| **Role name** | `agent_<last-8-chars-of-agent-GUID>` | PostgreSQL role with LOGIN |
| **Schema name** | `agent_<last-8-chars-of-agent-GUID>` | Schema owned by the role |
| **Password** | SHA-256 derived from `machine_id:agent_id` | 32 hex characters |
| **Ownership** | Role owns the schema | Role grants USAGE + CREATE to itself |
| **Deterministic** | Same host/machine-id always gets same role/schema/password | Enables cross-agent queries |

**Example agent registration response:**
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

**Cross-agent query example** (Fleet Manager reading Game Agent's data):
```sql
-- Connect as the Game Agent's role
PGPASSWORD=239de6cdb5c72147ba12239185602a9c psql \
  -U agent_b5d876ca -d sc_oam_qa

SET search_path TO agent_b5d876ca;
SELECT * FROM raw_entries LIMIT 100;
SELECT * FROM parsed_content WHERE content_type = 'xml' LIMIT 50;
```

**PostgreSQL tables available in each agent schema:**
- `raw_entries` — extracted file metadata from `.p4k` archives
- `parsed_content` — parsed XML/socpak content

---

## Database Initialization

The database is initialized on application startup via `api/core_lib/database.py`:

```python
# Create all tables
Base.metadata.create_all(bind=engine)

# Seed initial data
db = SessionLocal()
if not db.query(Feature).first():
    db.add_all([
        Feature(id="fleet", name="Fleet", description="...", route="/dev/fleet", icon="🚢"),
        # ... other features
    ])
    db.commit()
```

### Migration Strategy

Currently, the application uses `Base.metadata.create_all()` which creates tables if they don't exist. For production migrations, consider using Alembic:

```bash
# Initialize Alembic
alembic init alembic

# Create migration
alembic revision --autogenerate -m "initial migration"

# Apply migration
alembic upgrade head
```

---

## Connection Pooling

| Environment | Pool Size | Max Overflow | Pool Timeout |
|-------------|-----------|--------------|--------------|
| Development (SQLite) | N/A (file-based) | N/A | N/A |
| QA (PostgreSQL) | 5 | 10 | 30 seconds |
| Production (PostgreSQL) | 10 | 20 | 60 seconds |

---

## Data Relationships

Currently, the database has tables for agents, agent_configs, extraction_jobs, features, users, and sessions. Future planned relationships:

```
agents (1) ----< extraction_jobs (many)
agents (1) ----< agent_configs (1)   - One-to-one
users (1) ----< features (many)   - Not yet implemented
users (1) ----< sessions (many)   - Not yet implemented
features (1) ----< extractions (many) - Not yet implemented
```

---

## Backup Strategy

### Automatic Backups

Database backups are stored in `web/data/backups/`:

| Backup Type | Frequency | Location | Retention |
|-------------|-----------|----------|-----------|
| Daily | Daily at 03:00 UTC | `backups/daily/` | 7 days |
| Weekly | Weekly on Sunday | `backups/weekly/` | 4 weeks |
| Manual | On-demand | `backups/manual/` | Indefinite |

### Backup Command

```bash
# SQLite backup
sqlite3 /Users/colin/Development/sc-oam-app/web/db.sqlite .dump > backups/daily_$(date +%Y%m%d_%H%M%S).db

# PostgreSQL backup
pg_dump -h localhost -U oam_user sc_oam_db > backups/daily_$(date +%Y%m%d_%H%M%S).sql
```

### Restore from Backup

```bash
# SQLite restore
sqlite3 web/db.sqlite < backups/daily_20261119_030000.db

# PostgreSQL restore
pg_restore -h localhost -U oam_user -d sc_oam_db < backups/daily_20261119_030000.sql
```

---

## Frontend Components

The frontend is built with React and TypeScript. The following reusable components are available:

| Component | File | Lines | Purpose |
|-----------|------|-------|---------|
| **ReferenceDbControl** | `web/src/components/Layout/ReferenceDbControl.tsx` | 117KB | Main Control Pane component with command menu, Database Management, Backup/Restore, Table Viewer, Logs, Phase Status |
| **NavigationCareerCards** | `web/src/components/Layout/NavigationCareerCards.tsx` | 2589 lines | Star Map, Planetary Map, Mining Calculator, Refining Calculator, Crafting Management |
| **AssetManagementCards** | `web/src/components/Layout/AssetManagementCards.tsx` | 2411 lines | Fleet, Inventory, Warehouse, Blueprints |
| **SupportToolsCards** | `web/src/components/Layout/SupportToolsCards.tsx` | 2327 lines | Reference DB, Profile DB, Game Log Analysis, Game Configuration |
| **OrganisationToolsCards** | `web/src/components/Layout/OrganisationToolsCards.tsx` | 2327 lines | Org Structure, Event Planning, Fleet Management |
| **KnowledgeBaseCards** | `web/src/components/Layout/KnowledgeBaseCards.tsx` | 2411 lines | Career Guide, Game Lore, Item Database, Vehicle Database |

### Backend API Routes

#### Database Management API

| Endpoint | Method | Description |
|----------|--------|-------------|
| `POST /api/agents/builds/{build_number}/databases` | POST | Register extracted database |
| `DELETE /api/agents/builds/{build_number}/databases/{database_name}` | DELETE | Delete extracted database |
| `POST /api/agents/builds/{build_number}/databases/{database_name}/load` | POST | Load/switch to an extracted database |
| `GET /api/agents/builds/{build_number}/databases/{database_name}/tables` | GET | List tables in an extracted database |
| `GET /api/agents/builds/{build_number}/databases/{database_name}/tables/{table_name}/rows` | GET | Get paginated rows from a table |

#### Database Management Control API

| Endpoint | Method | Description |
|----------|--------|-------------|
| `POST /api/agents/builds/{build_number}/assign` | POST | Assign agent as extraction source for a build |
| `POST /api/agents/builds/{build_number}/extraction-lock` | POST | Acquire extraction lock |
| `DELETE /api/agents/builds/{build_number}/extraction-lock` | DELETE | Release extraction lock |

#### Agent Management API

| Endpoint | Method | Description |
|----------|--------|-------------|
| `PUT /api/agents/{agent_id}/config` | PUT | Update agent configuration (pause_at_transition, pause_requested, auto_extract, game_root_path) |
| `POST /api/agents/{agent_id}/resume` | POST | Resume extraction after pause |

---

## Database Monitoring

| Metric | Threshold | Action |
|--------|-----------|---------|
| Connection pool usage | > 80% | Increase pool size |
| Query time | > 1 second | Investigate slow queries |
| Disk usage | > 80% | Archive old data |
| Connections | > 80% of max | Increase max connections |

---

## Security

- Database credentials stored in `.env` file (not committed to git)
- Database access restricted to application container only
- No direct internet access to database
- Regular security updates applied
- Per-agent database schemas restrict cross-agent access

### Troubleshooting

| Issue | Solution |
|-------|----------|
| Database locked (SQLite) | Increase timeout, use WAL mode |
| Connection pool exhausted | Increase pool size, check for connection leaks |
| Migration failed | Rollback migration, fix migration script, retry |
| Permission denied | Check file permissions, database user permissions |
| Agent config not found | Check agent_id in API request, verify agent registered |