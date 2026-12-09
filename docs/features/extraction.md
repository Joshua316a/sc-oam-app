# Extraction Feature Documentation

**Version:** 1.2  
**Date:** 2026-12-08  
**Project:** sc-oam-app  
**Status:** Complete  

---

## Overview

The Extraction feature provides control over Game Agent extraction pipelines per environment. Users can request extraction, monitor job status, manage extracted databases, and perform system-wide resets through the Reference DB Control pane.

## Pipeline Order & Phase Selection

The Star Citizen client does **not** scan `Data.p4k` to discover what exists. It loads `Game2.dcb` (the DataCore database) first, reads GUID-keyed records that contain literal path strings, and only then resolves those paths into `Data.p4k` entries. OAM mirrors this order:

| Phase | Table | Description |
|-------|-------|-------------|
| **Phase 0** | `oam_records` | Parse `Game2.dcb` from within `Data.p4k` — extract GUID-keyed DataCore records (identifiers + path fields) **before** Data.p4k resolution |
| **Phase 1** | `raw_entries` | Scan `Data.p4k` — capture file metadata (path, sizes, source archive) for every entry |
| **Phase 2** | `parsed_content` | Content parsing — open XML/socpak files identified via DCB path resolution and extract structured data |

### Phase Dependency Rules

1. **Phase 0 (DCB)** has no dependencies — runs first
2. **Phase 1 (Metadata)** requires Phase 0 to complete
3. **Phase 2 (Content)** requires Phase 0 AND Phase 1 to complete

If a phase is checked in the UI but its dependencies haven't completed, it will **not** run — the pipeline enforces ordering automatically.

## Phase 2 Sub-Phase Cherry-Picking

### Overview

Phase 2 content parsing supports **sub-phase cherry-picking** — instead of parsing every XML/socpak file in an archive, users can select specific sub-phases to target the most crucial data. Each sub-phase is backed by DCB record-type filtering (from Phase 0's Game2.dcb records) plus glob path-pattern matching.

### Sub-Phase Templates

| Sub-Phase | Description | Path Patterns | DCB Record Types |
|-----------|-------------|---------------|------------------|
| **Inventory Items** | Item definitions, components, ammo, consumables | `*/Items/*`, `*/Inventory/*` | ItemTypeDefinition, AmmoDefinition, ComponentDefinition |
| **Vehicles – Parameters** | Vehicle specs, stats, handling data (no model files) | `*/Vehicles/*`, `*/Spaceships/*/data.xml` | VehicleDefinition, ShipDefinition |
| **Vehicles – Models** | Vehicle geometry, textures, materials (.cgf, .dds, .skinm) | `*/Vehicles/*/*.cgf`, `*/Vehicles/*/*.dds`, `*/Vehicles/*/*.skinm`, `*/Spaceships/*/*.cgf`, `*/Spaceships/*/*.dds` | (path-based) |
| **Audio** | Sound effects, music, voice (.wem, .wav) | `*/Sounds/*`, `*/Audio/*`, `*.wem`, `*.wav` | (path-based) |
| **Characters** | Character definitions, clothing, armor | `*/Characters/*`, `*/Items/Armor/*`, `*/Items/Clothing/*` | |
| **Weapons** | Weapon definitions, attachments, ammo | `*/Items/Weapons/*`, `*/Weapons/*` | |

### How Sub-Phase Filtering Works

1. **Phase 0 (DCB)** runs first, populating `oam_records` with GUID → record_type → p4k_path mappings
2. **Phase 2** queries `oam_records` for records matching each sub-phase's DCB filters (record_type, item_type_id, subtype_id)
3. Matching `p4k_path` values form the allow-list for content parsing
4. Each XML/socpak file is checked against both DCB paths and glob path patterns
5. Parsed records are tagged with `phase_id` = sub-phase name and `_sub_phase` in `extracted_fields`

### Keep Models/Audio Separate

Models (.cgf) and Audio (.wem/.wav) are kept in separate sub-phases so users can extract vehicle parameters without the multi-gigabyte model files, or extract audio without any vehicle data.

## phase_id Field

### Purpose

Each extracted record now carries a `phase_id` field identifying which phase/sub-phase extracted it. This enables:
- **Query by sub-phase**: `SELECT * FROM parsed_content WHERE phase_id = 'Vehicles - Models'`
- **Delete/re-process single phase**: `DELETE FROM parsed_content WHERE phase_id = 'Audio'` then re-extract just audio
- **Data lineage**: Know exactly which sub-phase produced each parsed record (also stored in `extracted_fields._sub_phase`)
- **Validate/correct per phase**: Re-run validation on just one sub-phase without touching others

### phase_id Values by Phase

| Phase | phase_id Value | Table |
|-------|---------------|-------|
| Phase 0: DCB Parsing | `phase_0_dcb` | `oam_records` |
| Phase 1: File Metadata | `phase_1_metadata` | `raw_entries` |
| Phase 2: No sub-phase selected | `phase_2_content` | `parsed_content` |
| Phase 2: Sub-phase selected | Sub-phase name (e.g., `Vehicles - Models`) | `parsed_content` |

### Table Columns with phase_id

| Table | Column | Type | Part of Composite PK | Indexed |
|-------|--------|------|---------------------|---------|
| `raw_entries` | `phase_id` | VARCHAR(64) | ✅ Yes | ✅ Yes |
| `parsed_content` | `phase_id` | VARCHAR(64) | ✅ Yes | ✅ Yes |
| `oam_records` | `phase_id` | VARCHAR(64) | ✅ Yes | ✅ Yes |

## Job Recovery & OOM Mitigation

### Stuck Job Recovery

Jobs stuck in `"running"` status after a Game Agent crash are never retried because the agent only queries for `"pending"` jobs. On startup, the Game Agent now:

1. **Recover stuck jobs**: Transitions `running` jobs older than 30 minutes back to `pending` for retry
2. **Cleanup stale locks**: Releases extraction locks where `released_at IS NULL` and `expires_at` has passed

### Stale Job Watcher

During each run cycle (every 30 seconds), the Game Agent fails `"running"` jobs older than 60 minutes with no progress update:
```python
job.status = "failed"
job.completed_at = now
job.error_message = "Job stalled for 3600s with no progress update"
```

### OOM Prevention (Chunked Processing)

The Phase 1 file metadata parser (`parse_p4k_archive_streaming`) uses chunked processing:

| Technique | Default | Purpose |
|-----------|---------|---------|
| `commit_every` | 1,000 records | Smaller batches reduce peak memory |
| `db.expunge_all()` | After each commit | Clears SQLAlchemy identity map to prevent unbounded growth |
| `MemoryError` handling | Caught + rollback | Graceful degradation instead of crash |
| `IntegrityError` handling | Caught + rollback | Duplicate entries on resume don't kill the job |
| `psycopg2.OperationalError` | Caught + rollback | Connection errors don't crash the pipeline |

## Create Database Page UI

### Cancel / Pause Buttons

On the **Create Database** page (`/control/create`), extraction jobs in `pending` or `running` status show:

| Button | Color | Applies To | Action |
|--------|-------|-----------|--------|
| **Cancel** | Red | pending, running | Calls `DELETE /api/agents/jobs/{job_id}`, releases extraction lock |
| **Pause** | Orange | running | Sets `pause_requested: true` via `PUT /api/agents/{agent_id}/config` |

Buttons show a loading state ("Cancelling…" / "Pausing…") while the request is in flight.

### Recently Completed / Failed Section

Below "Extractions In Progress", a new section shows jobs with status `completed` or `failed` where `completed_at` is within the last 15 minutes (900 seconds). Failed jobs have a subtle red-tinted background. The section only renders when there are recent jobs to show.

### Phase Dependency UI

Phase checkboxes enforce dependencies at the UI level:
- **Phase 1** checkbox is disabled unless Phase 0 is checked
- **Phase 2** checkbox is disabled unless Phase 0 AND Phase 1 are checked
- Unchecking Phase 0 auto-unchecks Phases 1 & 2
- Unchecking Phase 1 auto-unchecks Phase 2
- Existing phase state is shown with green checkmark (validated) or orange warning (needs validate)

## Game Agent Heartbeat & Registration Stability

### Background

The Game Agent was intermittently losing registration with Core (heartbeat 404 every ~30 seconds, causing constant re-registration loops). Root cause was inconsistent state in Core's in-memory `_agents` registry.

### Fixes

1. **Core backend debug logging**: Added logging to `_save_registry()`, `_load_registry()`, `_prune_stale_agents()`, `register_agent()`, `agent_heartbeat()`, `deregister_agent()`, `system_reset()` to track agent state changes
2. **Job auto-recovery**: Game Agent recovers stuck `running` jobs on startup
3. **Lock cleanup**: Game Agent releases stale extraction locks on startup

### Current State

The Game Agent now maintains stable registration with heartbeats succeeding every 15 seconds with zero 404s.

## Database Fingerprinting

Each extracted database is tagged with: `{release_version}-{environment}-{build_number}` (e.g., `4.10.3-LIVE-12913470`).

**Same tag → block re-extraction** unless the build number is newer than the existing tagged build.

**Why:** Multiple Game Agents on the same host (or across hosts with the same build) would otherwise each extract and register the same database repeatedly. The tag uses the build version resolution from `core_lib/patch_notes.py` to group databases by release.

## Database Count Cap

**Maximum databases across ALL environments:** `OAM_MAX_DATABASES` (default: 10).

When the cap is exceeded and a new database is registered, the oldest database (by `extracted_at`) is pruned to make room.

**Why:** Extracted databases are sizeable (hundreds of MBs to GBs). Without a cap, unbounded extraction would exhaust disk space.

## UI Features

### Reference DB Control Pane (`/control`)

The Extraction Control pane provides:

| Feature | Description |
|---------|-------------|
| **Connected Game Agents** | List of running Game Agents with environments |
| **Auto-extract toggle** | Toggle auto-extraction per environment/build |
| **Extract Now** | Trigger immediate extraction for an environment |
| **Database Management** | View, load, delete databases per build |
| **Extraction Job Log** | View job history with status and record counts |
| **🔍 Database Table Browser** | Browse extracted database tables in read-only grid view |
| **🗑️ System Reset** | Clear all data (destructive, confirmation required) |
| **❌ Cancel / ⏸️ Pause Buttons** | Cancel pending/running jobs, pause running jobs |
| **📋 Recently Completed/Failed** | Show jobs from last 15 minutes |

### Environment Card

Each environment card shows:
- Environment name (OLD, LIVE, PTU, etc.)
- Build number and release version
- Auto-extract toggle (on/off)
- "Extract Now" button
- Databases list with Load/Delete buttons
- Last job status

## Example: Extracting LIVE Build 12913470 with Sub-Phases

```bash
curl -sk -X POST http://localhost:8000/api/agents/gameagnt-host/extract \
  -H "Content-Type: application/json" \
  -d '{
    "environment":"LIVE",
    "build_number":12913470,
    "force":true,
    "phase_config":{"phase_0_dcb":true,"phase_1_metadata":true,"phase_2_content":true},
    "content_filter":{
      "sub_phases":[
        {"name":"Vehicles - Models","enabled":true,"path_patterns":["*/Vehicles/*/*.cgf","*/Vehicles/*/*.dds"]},
        {"name":"Audio","enabled":true,"path_patterns":["*/Sounds/*","*.wem"]}
      ]
    }
  }'
```

Response:
```json
{
  "status": "accepted",
  "job_id": "extract-xxxxxxxxxx",
  "agent_id": "gameagnt-host",
  "environment": "LIVE",
  "build_number": 12913470,
  "pause_at_transition": false,
  "phase_config": {"phase_0_dcb": true, "phase_1_metadata": true, "phase_2_content": true},
  "completed_phases": [],
  "validate_correct": {},
  "database_exists": false,
  "content_filter": {
    "sub_phases": [
      {"name": "Vehicles - Models", "enabled": true, "path_patterns": ["*/Vehicles/*/*.cgf", "*/Vehicles/*/*.dds"]},
      {"name": "Audio", "enabled": true, "path_patterns": ["*/Sounds/*", "*.wem"]}
    ]
  },
  "message": "Extraction job extract-xxxxxxxxxx created for agent gameagnt-host on LIVE"
}
```

## Verification Checklist

- [ ] Game Agent registers with Core after startup
- [ ] Builds discovered and registered (OLD, LIVE)
- [ ] Extraction job can be triggered via Control Pane
- [ ] Extraction completes and databases are registered
- [ ] Databases tagged with correct format (`{release_version}-{environment}-{build_number}`)
- [ ] System Reset clears all data
- [ ] Serial extraction lock prevents concurrent extraction
- [ ] Per-job `pause_at_transition` override takes precedence over agent config when set
- [ ] Phase 0: Game2.dcb parsed from within Data.p4k (117,709 records for LIVE)
- [ ] DCB records synced to PostgreSQL `oam_records` table
- [ ] DCB `__path` → P4K `file_path` path resolution (prefix transformation applied)
- [ ] Phase 2 sub-phases: cherry-pick content (Vehicles Models, Audio, etc.)
- [ ] `phase_id` field present on all extracted records
- [ ] Cancel button cancels pending/running jobs
- [ ] Pause button pauses running jobs at next phase transition
- [ ] Stuck `running` jobs recovered on Game Agent startup
- [ ] Stale extraction locks cleaned up on startup

---

## Related Documentation

- [FeatureGrid Component](../FeatureGrid/FeatureGrid.md)
- [FeatureCard Component](../FeatureCard/FeatureCard.tsx)
- [FeatureGrid Data Flow](../FeatureGrid/FeatureGrid.md)
- [Deployment Architecture](../architecture/deployment.md)
- [QA Deployment Guide](../deployment/qa.md)
- [DCB Entry Point & Identifier Flow](../architecture/spec-dcb-entry-and-identifier-flow.md)
- [Extraction Progress Reporting](../architecture/extraction-progress-reporting-pattern.md)
- [Database Schema](../database/schema.md)
- [ReferenceDbControl Component](../components/ReferenceDbControl.md)

---

## Last Updated

2026-12-08

## Feature Details

| Property | Value |
|----------|-------|
| ID | extraction |
| Name | Reference DB Control |
| Description | Control Game Agent extraction pipelines per environment |
| Route | /control |
| Icon | 🗄️ |
| Category | Support Tools |

## API Endpoints

### Agent Registration & Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST /api/agents/register` | POST | Agent self-registers with Core backend |
| `GET /api/agents/list` | GET | List all registered agents |
| `GET /api/agents/{agent_id}` | GET | Get agent details |
| `PUT /api/agents/{agent_id}/heartbeat` | PUT | Agent keep-alive heartbeat |
| `DELETE /api/agents/{agent_id}` | DELETE | Deregister an agent |
| `GET /api/agents/discover` | GET | Discovery scan with active/stale counts |

### Build Registration

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST /api/agents/builds/register` | POST | Register a discovered game build |
| `GET /api/agents/builds` | GET | List all registered game builds |
| `GET /api/agents/builds/{build_number}` | GET | Get details of a specific build |
| `GET /api/agents/builds/resolve/{build_number}` | GET | Resolve build number to release version |

### Database Management

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET /api/agents/builds/{build_number}/databases` | GET | List extracted databases for a build |
| `POST /api/agents/builds/{build_number}/databases` | POST | Register an extracted database |
| `DELETE /api/agents/builds/{build_number}/databases/{database_name}` | DELETE | Delete an extracted database |
| `POST /api/agents/builds/{build_number}/databases/{database_name}/load` | POST | Load/switch to an extracted database |

### System Reset (QA Only)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `DELETE /api/agents/system/reset` | DELETE | Clear all extraction data (agents, builds, databases, jobs, GUIDs, locks) |

### Extraction Jobs

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST /api/agents/{agent_id}/extract` | POST | Request extraction on a Game Agent. Optional body field `pause_at_transition` (bool) overrides the agent-level config for this job only. |
| `GET /api/agents/jobs` | GET | List all extraction jobs |
| `GET /api/agents/jobs/{job_id}` | GET | Get extraction job details |
| `GET /api/agents/{agent_id}/extract-pending` | GET | Check pending extraction requests (agent polling) |
| `POST /api/agents/jobs/{job_id}/status` | POST | Update extraction job status (agent reporting) |

### Serial Extraction Lock

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST /api/agents/builds/{build_number}/extraction-lock` | POST | Acquire serial extraction lock |
| `DELETE /api/agents/builds/{build_number}/extraction-lock` | DELETE | Release serial extraction lock |

## Pipeline Order & Phase 0: DCB Parsing

The Star Citizen client does **not** scan `Data.p4k` to discover what exists. It loads `Game2.dcb` (the DataCore database) first, reads GUID-keyed records that contain literal path strings, and only then resolves those paths into `Data.p4k` entries. OAM mirrors this order:

| Phase | Table | Description |
|-------|-------|-------------|
| **Phase 0** | `oam_records` / `dcb_records` | Parse `Game2.dcb` from within `Data.p4k` — extract GUID-keyed DataCore records (identifiers + path fields) **before** Data.p4k resolution |
| **Phase 1** | `raw_entries` | Scan `Data.p4k` — capture file metadata (path, sizes, source archive) for every entry |
| **Phase 2** | `parsed_content` | Content parsing — open XML/socpak files identified via DCB path resolution and extract structured data |

### Phase 0: Game2.dcb Parsing

`Game2.dcb` is embedded inside `Data.p4k` at path `Data/Game2.dcb`. The extraction pipeline:

1. Opens `Data.p4k` using `scdatatools.p4k.P4KFile`
2. Locates the `Data/Game2.dcb` member
3. Reads and decompresses it (~337MB uncompressed)
4. Parses with `scdatatools.forge.DataCoreBinary`
5. Extracts 117,709 GUID-keyed records (LIVE build 12913470)
6. Stores each record in SQLite `dcb_records` table and syncs to PostgreSQL `oam_records`

Each DCB record contains:
- `__id` — GUID (primary key for joins)
- `__path` — path string referencing a `Data.p4k` entry
- `__type` — record type name (e.g., `BuildingBlocks_Canvas`, `EntityClassDefinition`)
- Typed properties (manufacturer, size, grade, tags, etc.)

### Path Resolution

After Phase 0 and Phase 1 complete, DCB `__path` values are resolved against `raw_entries.file_path` (casefolded) to build the GUID→P4K join model.

**Path prefix transformation:** DCB paths use a logical `libs/foundry/records/...` root while P4K paths use physical `Data/Prefabs/...`, `Data/Objects/...`, etc. Path resolution requires prefix mapping (DCB `libs/foundry/records/` → P4K `Data/` root) per the client's CDR parse order (OpenPack → CDR → FOpen dispatcher). This enables other agents (Fleet Manager, Warehouse Manager, etc.) to query game data by GUID without scanning archives.

---

## Pause-at-Phase-Transition Extraction

### Overview

The Game Agent extraction pipeline supports **pause-at-phase-transition**, which halts extraction after each `.p4k` archive section is committed to SQLite. This allows data verification and checks to be performed during extended extraction runs — primarily for development and enhancement of the pipeline itself.

### Configuration

| Setting | Type | Default | Description |
|---------|------|---------|-------------|
| `pause_at_transition` | `bool` | `false` | When `true`, extraction pauses at each phase transition point (after each `.p4k` section is committed) awaiting a resume signal |

The setting is configured **before extraction commences** via the Core backend agent config endpoint (`PUT /api/agents/{agent_id}/config`) or as an agent profile setting. It persists across extraction cycles.

### How It Works

1. **Enable:** Set `pause_at_transition: true` before starting extraction
2. **Extraction runs:** Each `.p4k` archive is processed as a section, committed to SQLite
3. **Pause at boundary:** After each section completes and state is saved, extraction checks for a `.pause_extraction` flag file in the state directory
4. **Pause:** If the flag file exists, extraction waits — allowing verification of completed phase data
5. **Resume:** Remove the `.pause_extraction` flag file to continue to the next section
6. **Continue:** Extraction proceeds to the next phase transition point and pauses again

### Pause Signal

A pause is triggered by creating a file named `.pause_extraction` in the extraction state directory (typically alongside the output database). The pipeline checks for this file at each section boundary:

```bash
# To pause: create the flag file
touch /path/to/extraction_state_dir/.pause_extraction

# To resume: remove the flag file
rm /path/to/extraction_state_dir/.pause_extraction
```

### Persisted State During Pause

During a pause, the following state is maintained in the extraction state JSON:

- Completed `.p4k` files (section cache)
- Total metadata and content record counts
- Last processed file timestamps
- Any errors encountered during processing

On resume, extraction skips already-processed files and continues from the last completed section.

### Per-Job Override

`pause_at_transition` can also be set **per-extraction-job** via the Control Pane extract request. When the frontend calls `POST /api/agents/{agent_id}/extract`, it may include `"pause_at_transition": true` (or `false`) in the request body. This value is stored on the `extraction_jobs` row and read by the Game Agent when it picks up the pending job.

The job-level value takes precedence over the agent-level `agent_configs` setting for that single extraction only:

```
effective_pause = job.pause_at_transition if job.pause_at_transition is not None
                  else agent_config.pause_at_transition
```

The persistent agent-level toggle (`PUT /api/agents/{agent_id}/config` with `pause_at_transition`) is **retained** because the flag may be useful beyond extraction (future pipeline stages, re-extraction workflows, or agent-level default behaviour). Do not remove it unless confirmed to apply only to extraction.

Example request with per-job override:

```bash
curl -sk -X POST http://localhost:8000/api/agents/gameagnt-host/extract \
  -H "Content-Type: application/json" \
  -d '{"environment":"LIVE","build_number":12913470,"pause_at_transition":true}'
```

Response includes the effective value:

```json
{
  "status": "accepted",
  "job_id": "extract-xxxxxxxxxx",
  "agent_id": "gameagnt-host",
  "environment": "LIVE",
  "build_number": 12913470,
  "pause_at_transition": true,
  "message": "Extraction job extract-xxxxxxxxxx created for agent gameagnt-host on LIVE"
}
```

### Use Cases

- **Development & enhancement:** Inspect data quality between phases before committing to full extraction
- **OOM mitigation:** For large archives, pause between sections to allow memory pressure to subside
- **Data verification:** Validate record counts, schema integrity, and deduplication at each phase boundary
- **Extended extraction:** Run extraction over multiple sessions across extended periods

---

## Phase Status Report

### Overview

A phase status report is generated for **every completed phase** during extraction, regardless of whether pause-at-transition is enabled. Each phase transition point (after each `.p4k` section is committed to SQLite) produces a status entry that is stored in the extracted database itself as a running status log.

### Storage

Phase status entries are stored in a `phase_status` table within each extracted SQLite database:

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER | Auto-increment primary key |
| `phase_name` | TEXT | Phase identifier (e.g., `phase_1_metadata`, `phase_2_content`, `phase_error`) |
| `section_file` | TEXT | The `.p4k` file that was processed |
| `records_count` | INTEGER | Number of records processed in this phase |
| `status` | TEXT | Phase status: `completed`, `error` |
| `started_at` | REAL | Unix timestamp when phase started |
| `completed_at` | REAL | Unix timestamp when phase completed |
| `details` | TEXT | JSON with additional phase-specific details |

### API Access

Phase status can be retrieved via the Core backend API:

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET /api/agents/builds/{build_number}/databases/{database_name}/phase-status` | GET | Returns all phase status entries for a specific extracted database |

Phase status is also included when a database is registered with Core via `POST /api/agents/builds/{build_number}/databases` as part of the `phase_status` field in `ExtractionDatabaseInfo`.

### Frontend UI

The Reference DB Control pane (`/control`) includes a **Phase Status** view that displays:

- Phase name (e.g., `phase_1_metadata`, `phase_2_content`)
- Section file processed
- Record count
- Status (completed/error)
- Completion timestamp

Access via the "Phase Status" button in the command toolbar, then select a database to view its phase status log.

### Generated Phases

| Phase | When Generated |
|-------|---------------|
| `phase_1_metadata` | After file metadata extraction completes for each `.p4k` archive |
| `phase_2_content` | After content parsing completes for each `.p4k` archive (when content parsing is enabled) |
| `phase_error` | When an error occurs during processing of a `.p4k` archive |

---

## Database Table Browser (Read-Only)

### Overview

The Reference DB Control pane includes a **Database Table Browser** that provides read-only access to the contents of extracted SQLite databases. This mirrors the OAMv1 capability to view database table contents, allowing users to inspect extracted game data directly from the UI.

### How It Works

1. **Select a database:** From the "Open Database" view, select an extracted database
2. **Click "Browse Tables":** Opens the table browser showing all tables in the database with row counts
3. **Select a table:** Click any table to view its contents in a paginated, read-only grid
4. **Paginate:** Navigate through rows using Prev/Next controls (50 rows per page by default)

### API Access

Database table browsing is available via the Core backend API:

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET /api/agents/builds/{build_number}/databases/{database_name}/tables` | GET | Lists all tables in an extracted database with row counts |
| `GET /api/agents/builds/{build_number}/databases/{database_name}/tables/{table_name}/rows` | GET | Returns paginated rows from a specific table (read-only) |

### Read-Only Safety

The table browser opens SQLite databases in **read-only mode** (`mode=ro&immutable=1`), ensuring no writes or modifications can occur to the extracted data. Only `SELECT` queries are executed.

### Supported Tables

Typical tables found in extracted databases include:

| Table | Description |
|-------|-------------|
| `raw_entries` | File metadata from `.p4k` archives (path, sizes, source file) |
| `parsed_content` | Parsed XML/socpak content (file path, type, element count, extracted fields) |
| `phase_status` | Phase transition status log (phase name, records, status, timestamps) |

---

## Game Agent Startup Behavior

### No Game Installation → No Registration

If the Game Agent starts without a valid Star Citizen installation at `GAME_ROOT_PATH` (or auto-detected locations), it:

1. **Logs:** `"No Star Citizen installation found on this host. Game Agent will NOT register with Core. Set GAME_ROOT_PATH to a valid SC installation folder containing Data.p4k archives, or ensure game data is installed at the default location."`
2. **Does NOT register** with Core backend
3. Stops immediately (calls `self.stop()`)
4. Deregistration attempt is skipped gracefully (404 not found is handled silently)

This prevents orphan agents with no environments from cluttering the Core registry.

### Serial Extraction (Mutual Exclusion)

Only one Game Agent can extract a given build at a time. Before extracting, the agent acquires a lock via `POST /api/agents/builds/{build_number}/extraction-lock`. If another agent holds the lock, extraction is rejected. The lock is released when extraction completes (or fails) via `DELETE /api/agents/builds/{build_number}/extraction-lock`.

**Why:** Prevents parallel extraction of the same build by multiple agents, which would cause duplicate database registrations and I/O contention.

### Default: Manual-Only Extraction

**Automatic extraction is disabled by default.** Set `OAM_AUTO_EXTRACT=true` to enable cooldown-based (1 hour) automatic extraction.

**Why:** Uncontrolled automatic extraction creates excessive I/O and database churn. Extraction should be initiated manually via the Control Pane (`POST /api/agents/{agent_id}/extract`), which bypasses cooldown but still respects the serial lock.

### Database Fingerprinting

Each extracted database is tagged with: `{release_version}-{environment}-{build_number}` (e.g., `4.10.3-LIVE-12913470`).

**Same tag → block re-extraction** unless the build number is newer than the existing tagged build.

**Why:** Multiple Game Agents on the same host (or across hosts with the same build) would otherwise each extract and register the same database repeatedly. The tag uses the build version resolution from `core_lib/patch_notes.py` to group databases by release.

### Database Count Cap

**Maximum databases across ALL environments:** `OAM_MAX_DATABASES` (default: 10).

When the cap is exceeded and a new database is registered, the oldest database (by `extracted_at`) is pruned to make room.

**Why:** Extracted databases are sizeable (hundreds of MBs to GBs). Without a cap, unbounded extraction would exhaust disk space.

## UI Features

### Reference DB Control Pane (`/control`)

The Extraction Control pane provides:

| Feature | Description |
|---------|-------------|
| **Connected Game Agents** | List of running Game Agents with environments |
| **Auto-extract toggle** | Toggle auto-extraction per environment/build |
| **Extract Now** | Trigger immediate extraction for an environment |
| **Database Management** | View, load, delete databases per build |
| **Extraction Job Log** | View job history with status and record counts |
| **🔍 Database Table Browser** | Browse extracted database tables in read-only grid view |
| **🗑️ System Reset** | Clear all data (destructive, confirmation required) |

### Environment Card

Each environment card shows:
- Environment name (OLD, LIVE, PTU, etc.)
- Build number and release version
- Auto-extract toggle (on/off)
- "Extract Now" button
- Databases list with Load/Delete buttons
- Last job status

## Example: Extracting LIVE Build 12913470

```bash
curl -sk -X POST http://localhost:8000/api/agents/gameagnt-host/extract \
  -H "Content-Type: application/json" \
  -d '{"environment":"LIVE","build_number":12913470,"force":true,"pause_at_transition":false}'
```

Response:
```json
{
  "status": "accepted",
  "job_id": "extract-xxxxxxxxxx",
  "agent_id": "gameagnt-host",
  "environment": "LIVE",
  "build_number": 12913470,
  "pause_at_transition": false,
  "message": "Extraction job extract-xxxxxxxxxx created for agent gameagnt-host on LIVE"
}
```

## Verification Checklist

- [ ] Game Agent registers with Core after startup
- [ ] Builds discovered and registered (OLD, LIVE)
- [ ] Extraction job can be triggered via Control Pane
- [ ] Extraction completes and databases are registered
- [ ] Databases tagged with correct format (`{release_version}-{environment}-{build_number}`)
- [ ] System Reset clears all data
- [ ] Serial extraction lock prevents concurrent extraction
- [ ] Per-job `pause_at_transition` override takes precedence over agent config when set
- [ ] Phase 0: Game2.dcb parsed from within Data.p4k (117,709 records for LIVE)
- [ ] DCB records synced to PostgreSQL `oam_records` table
- [ ] DCB `__path` → P4K `file_path` path resolution (prefix transformation applied)

---

## Related Documentation

- [FeatureGrid Component](../FeatureGrid/FeatureGrid.md)
- [FeatureCard Component](../FeatureCard/FeatureCard.tsx)
- [FeatureGrid Data Flow](../FeatureGrid/FeatureGrid.md)
- [Deployment Architecture](../architecture/deployment.md)
- [QA Deployment Guide](../deployment/qa.md)

---

## Last Updated

2026-11-26