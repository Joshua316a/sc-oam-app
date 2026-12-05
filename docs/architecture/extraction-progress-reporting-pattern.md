# Extraction Progress Reporting Pattern

**Version:** 1.0  
**Date:** 2026-12-05  
**Project:** sc-oam-app  
**Status:** Complete  
**Applies to:** `api/routes/agents.py` — `POST /agents/jobs/{job_id}/status`; `agents/game_agent/game_agent.py` — progress reporting calls

---

## 1. Overview

The Extraction Progress Reporting pattern enables **real-time progress tracking** of long-running extraction jobs. The Game Agent reports progress back to Core after each p4k file is processed, and the frontend displays a real-time progress bar with percentage and current phase.

This pattern decouples the extraction work (running on the Game Agent) from progress monitoring (displayed in the Core frontend).

---

## 2. API Endpoint

### Report Job Status

```
POST /agents/jobs/{job_id}/status
```

**Request body:**
```json
{
  "progress": 45.5,
  "current_phase": "Processing: Data.p4k",
  "files_processed": 45500,
  "total_files": 100000
}
```

**Response:** HTTP 200 (or 404 if job not found)

---

## 3. Progress Fields

| Field | Type | Range | Description |
|-------|------|-------|-------------|
| `progress` | float | 0–100 | Overall extraction percentage |
| `current_phase` | string | — | Current phase name (e.g., "Processing: Data.p4k") |
| `files_processed` | int | ≥0 | Number of p4k files completed |
| `total_files` | int | ≥0 | Total p4k files to process |
| `databases_created` | list | — | Database paths created (final report) |
| `record_counts` | dict | — | Records per category (final report) |

---

## 4. Implementation Details

### Game Agent Progress Calls

The Game Agent calls `POST /agents/jobs/{job_id}/status` at multiple points during extraction:

| Location | File | Line | Trigger |
|----------|------|------|---------|
| Phase start | `game_agent.py` | 963 | Job status = running, progress = 0 |
| Per-file commit | `game_agent.py` | 992 | After each p4k file committed |
| Phase complete | `game_agent.py` | 1028 | Phase marked completed |
| Phase error | `game_agent.py` | 1042 | Error during phase |
| Job complete | `game_agent.py` | 1077 | Extraction finished successfully |
| Job failed | `game_agent.py` | 1172 | Extraction failed |
| Job cancelled | `game_agent.py` | 1204 | Extraction cancelled |
| Job resumed | `game_agent.py` | 1230 | Extraction resumed after pause |

### Progress Calculation

```python
# api/services/extraction.py line 1073
progress = (files_processed_this_run / len(remaining_files)) * 100 if remaining_files else 100
```

Progress is reported **after each p4k file is committed to SQLite** (every 10,000 records per commit).

### Pipeline Intra-File Logging

Visible in container logs:
```
📦 Processing Data.p4k: 10000/1500000 entries (0.7% overall)
📦 Processing Data.p4k: 20000/1500000 entries (1.3% overall)
```

---

## 5. Frontend Progress Display

The Core frontend reads job status via `GET /api/agents/list` (or similar) and displays:

- **Progress bar**: Visual percentage (0–100%)
- **Current phase**: Text label (e.g., "Processing: Data.p4k")
- **Files processed**: Counter (e.g., "45,500 / 100,000")
- **Status badge**: pending / running / completed / failed / cancelled / stale

---

## 6. Usage Flow

```
1. Frontend requests extraction:
   POST /api/agents/{agent_id}/extract
   → Core creates job: status = "pending", progress = 0

2. Game Agent discovers pending job:
   GET /{agent_id}/extract-pending

3. Agent starts extraction:
   POST /agents/jobs/{job_id}/status
   { "progress": 0, "current_phase": "Starting", "status": "running" }

4. Agent processes each p4k file:
   POST /agents/jobs/{job_id}/status
   { "progress": 12.5, "current_phase": "Processing: Data.p4k",
     "files_processed": 12500, "total_files": 100000 }

5. Frontend polls job list:
   GET /api/agents/list
   → Displays progress bar at 12.5%

6. Agent completes:
   POST /agents/jobs/{job_id}/status
   { "progress": 100, "current_phase": "Completed",
     "files_processed": 100000, "total_files": 100000,
     "databases_created": [...], "record_counts": {...} }
```

---

## 7. Related Code

| File | Line(s) | Purpose |
|------|---------|---------|
| `api/routes/agents.py` | — | `POST /agents/jobs/{job_id}/status` endpoint |
| `api/models/extraction_job.py` | — | `ExtractionJob` SQLAlchemy model with progress fields |
| `agents/game_agent/game_agent.py` | 963, 992, 1028, 1042, 1077, 1172, 1204, 1230 | Progress reporting calls |
| `api/services/extraction.py` | 1072–1074 | Progress calculation and callback |

---

## 8. Design Decisions

| Decision | Rationale |
|----------|-----------|
| Report after each p4k file | Granular progress without excessive HTTP calls |
| 10,000-record commit batch | Balances I/O efficiency with progress granularity |
| Separate phase and progress fields | Users can see both "what" (phase) and "how far" (progress) |
| Final report includes databases_created + record_counts | Complete summary for the frontend to display results |
| HTTP POST (not WebSocket) | Simple, fire-and-forget; frontend polls job list |

---

## 9. Failure Modes

| Scenario | Behavior |
|----------|----------|
| Agent stops reporting | Job stays "running" indefinitely; frontend shows stale progress |
| Progress exceeds 100 | Clamped at 100% by frontend |
| Job not found on status POST | HTTP 404 |
| Agent crashes mid-extraction | Job remains "running"; last reported progress is shown |
| Resume after pause | Progress resumes from last reported value |

---

## 10. Related Documentation

- `docs/database/schema.md` — `extraction_jobs` table schema (progress, current_phase, files_processed/total_files)
- `docs/architecture/backend.md` — Extraction job progress tracking, heartbeat
- `docs/architecture/reference-db-multi-schema-pattern.md` — Multi-schema data access pattern
- `docs/architecture/serial-extraction-lock-pattern.md` — Serial extraction lock pattern
- `docs/architecture/pause-at-phase-transition-pattern.md` — Pause at phase transition pattern
