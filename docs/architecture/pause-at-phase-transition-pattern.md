# Pause at Phase Transition Pattern

**Version:** 1.0  
**Date:** 2026-12-05  
**Project:** sc-oam-app  
**Status:** Complete  
**Applies to:** `api/services/extraction.py` — pause flag file mechanism; `api/routes/agents.py` — agent config endpoints

---

## 1. Overview

The Pause at Phase Transition pattern allows extraction pipelines to **pause at section boundaries** and wait for an explicit resume signal. This is useful for:

- Inspecting intermediate extraction state before continuing
- Coordinating manual intervention during long extractions
- Debugging extraction issues without aborting the entire job

Pause is controlled by two mechanisms:
1. **Persistent config** (`pause_at_transition`) — enables pausing at every phase boundary
2. **One-time request** (`pause_requested`) — pauses at the next transition only

The pause signal is a **flag file** (`.pause_extraction`) in the extraction state directory. The pipeline checks for this file after each section and blocks until it is removed.

---

## 2. Configuration

### Agent Config (`PUT /api/agents/{agent_id}/config`)

| Field | Type | Default | Description |
|-------|------|---------|-------------|
| `pause_at_transition` | boolean | `false` | When `true`, pauses at every phase transition |
| `pause_requested` | boolean | `false` | When `true`, pauses at the next transition only (non-persistent) |

### Enable Pause at Every Transition

```json
PUT /api/agents/{agent_id}/config
{
  "pause_at_transition": true,
  "pause_requested": false
}
```

### Request One-Time Pause at Next Transition

```json
PUT /api/agents/{agent_id}/config
{
  "pause_at_transition": false,
  "pause_requested": true
}
```

### Resume a Paused Extraction

```json
POST /api/agents/{agent_id}/resume
```

---

## 3. Implementation Details

### Pause Flag File

The flag file is `.pause_extraction` located in the extraction state directory:

```
/game/data/.p4k/state/<build_number>/.pause_extraction
```

### Pipeline Pause Logic

```python
# api/services/extraction.py lines 1052–1065
if pause_at_transition:
    should_pause = pause_check_callback() if pause_check_callback else False
    if should_pause:
        pause_file = Path(state_dir) / ".pause_extraction"
        pause_file.touch()
        print("⏸️  Pause requested at section boundary — awaiting resume")
        # Wait for resume file to be removed
        while pause_file.exists():
            time.sleep(1.0)
        print("▶️  Resumed extraction")
```

### Pause Check Callback

```python
# api/services/extraction.py lines 1223–1239
def _check_pause_signal(state_dir: Path) -> bool:
    pause_file = state_dir / ".pause_extraction"
    if pause_file.exists():
        print("⏸️  Pause requested — awaiting resume signal")
        while pause_file.exists():
            time.sleep(1.0)
        print("▶️  Resumed extraction")
        return True  # Resumed
    return True  # No pause requested, continue
```

### Resume Logic

When the flag file is removed (by the resume endpoint or manual deletion), the pipeline detects its absence and continues:

```python
# POST /api/agents/{agent_id}/resume
# Sets pause_requested = false and removes the .pause_extraction flag
```

---

## 4. State Persistence

Pause state is stored in PostgreSQL via the `agent_configs` table:

| Column | Type | Default | Description |
|--------|------|---------|-------------|
| `agent_id` | STRING | PK | Agent identifier |
| `pause_at_transition` | BOOLEAN | `false` | Persistent pause setting |
| `pause_requested` | BOOLEAN | `false` | One-time pause request |

The flag file (`.pause_extraction`) is filesystem-based and checked directly by the extraction pipeline. It is not stored in PostgreSQL.

---

## 5. Usage Flow

```
Enable persistent pause:
  PUT /api/agents/{agent_id}/config
  { "pause_at_transition": true }

Pipeline reaches section boundary:
  → Checks pause_at_transition = true
  → Creates .pause_extraction flag file
  → Blocks: while pause_file.exists(): sleep(1)

User resumes:
  POST /api/agents/{agent_id}/resume
  → Removes .pause_extraction flag file
  → Pipeline detects file absence, continues extraction

One-time pause:
  PUT /api/agents/{agent_id}/config
  { "pause_at_transition": false, "pause_requested": true }

Pipeline reaches next section boundary:
  → Checks pause_requested = true
  → Creates .pause_extraction flag file
  → Blocks until resumed
  → After resume, pause_requested is reset to false
```

---

## 6. Related Code

| File | Line(s) | Purpose |
|------|---------|---------|
| `api/services/extraction.py` | 1052–1065 | Pause check during extraction pipeline |
| `api/services/extraction.py` | 1223–1239 | `_check_pause_signal` flag file checker |
| `api/services/extraction.py` | 1242–1259 | `_wait_for_resume_signal` with timeout |
| `api/routes/agents.py` | 2502–2558 | `get_agent_config` / `update_agent_config` endpoints |
| `api/models/agent_config.py` | 11–30 | `AgentConfig` SQLAlchemy model |
| `api/routes/agents.py` | 2160+ | `POST /api/agents/{agent_id}/resume` endpoint |

---

## 7. Design Decisions

| Decision | Rationale |
|----------|-----------|
| Flag file on filesystem | Pipeline can check directly without HTTP calls to Core |
| 1-second poll interval | Responsive resume detection with minimal CPU overhead |
| Persistent + one-time modes | Flexibility: permanent pause mode or single-intervention pause |
| PostgreSQL for config state | Survives container restarts; queryable by other agents |
| Flag file not in PostgreSQL | Pipeline runs on Game Agent host; direct file access is faster |

---

## 8. Failure Modes

| Scenario | Behavior |
|----------|----------|
| Flag file never removed | Extraction blocks indefinitely (until timeout or manual removal) |
| Agent crashes during pause | Flag file remains; extraction resumes from checkpoint on restart |
| Resume called when not paused | No-op; `pause_requested` set to false |
| Multiple pause requests | `pause_requested` is boolean; second request is idempotent |
| State directory missing | Pipeline creates it on first use |

---

## 9. Related Documentation

- `docs/database/schema.md` — `agent_configs` table schema
- `docs/architecture/backend.md` — Agent config endpoints, heartbeat
- `docs/architecture/reference-db-multi-schema-pattern.md` — Multi-schema data access pattern
- `docs/architecture/serial-extraction-lock-pattern.md` — Serial extraction lock pattern
