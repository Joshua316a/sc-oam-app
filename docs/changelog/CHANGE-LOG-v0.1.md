# CHANGE-LOG-v0.1.md
# v0.1.0 (2026-11-16) — Initial QA-Validated Release

## ✨ Features (Inception → v1.0)
- Multi-environment distributed architecture prototype
- Base-port scheme with profile offsets (dev=+1, qa=+2, prod=+0)
- Docker compose configurations (dev/qa/prod/agent profiles)
- Entrypoint scripts (dev_entrypoint.sh, game_entrypoint.sh, prod_entrypoint.sh)
- Unified run.sh entry point: `./run.sh [dev|qa|prod] [core|gameagnt|web]`
- Architecture documentation with port scheme, agent/profile matrix, checklists
- 5/5 pytest tests passing (tests/api/test_blueprints.py)

## 🐛 Fixes
(None — initial release)

## 🚀 Phase 2 Sub-Phase Cherry-Picking & Job Recovery (2026-12-08)

### Phase/Sub-Phase Selection (UI)
- **Create Database page**: Cancel/Pause buttons on pending/running jobs
- **Recently Completed/Failed section**: Shows jobs from last 15 minutes
- **Phase dependency enforcement**: UI auto-enables Phase 0 when Phase 1/2 checked; unchecking unchecks dependents
- **Sub-phase templates**: Inventory Items, Vehicles Parameters, Vehicles Models, Audio, Characters, Weapons
- **phase_id field**: Added to `raw_entries`, `parsed_content`, `oam_records` tables (composite PK component, indexed)
- **validate_correct field**: Added to `extraction_jobs` for validate/correct mode on already-completed phases

### Extraction Pipeline (Backend)
- **Chunked processing**: `commit_every` reduced 10000→1000, `db.expunge_all()` after each commit to prevent OOM
- **MemoryError/OperationalError/IntegrityError handling**: Graceful degradation instead of crash
- **Intra-file checkpointing**: `skip_count` + `post_commit_callback` save progress every commit boundary
- **Phase 2 content filtering**: DCB record-type + glob path-pattern matching per sub-phase
- **`ET.iterparse()` + `elem.clear()`**: Low-memory XML parsing for Phase 2

### Game Agent Stability
- **Job auto-recovery**: Stuck `running` jobs (>30 min) transitioned to `pending` on startup
- **Stale lock cleanup**: Expired extraction locks released on startup
- **Stale job watcher**: `running` jobs >60 min with no progress marked `failed` every 30s
- **Heartbeat 404 resolution**: Core `_agents` registry logging added for diagnosis

### Database Schema
- `phase_id` column added to `raw_entries`, `parsed_content`, `oam_records` (VARCHAR(64), indexed, part of composite PK)
- `content_filter` column added to `extraction_jobs` (JSON string)
- `validate_correct` column added to `extraction_jobs` (JSON string)

---
*This file is linked from CHANGE-LOG.md: [v0.1.0](CHANGE-LOG.md)*
