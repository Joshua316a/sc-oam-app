# ReferenceDbControl Component

**Version:** 2.0  
**Date:** 2026-12-04  
**Project:** sc-oam-app  
**Status:** Complete  
**Pattern:** RefDbComponentPattern (see `docs/components/RefDbComponentPattern.md`)

---

## Overview

The `ReferenceDbControl` component is the landing page for all Reference Database operations (`/control`). It has been **decomposed** from a single monolithic file (~2,800 lines) into a modular set of focused components, each in its own `.tsx` file.

This decomposition follows the **RefDbComponentPattern** — each functional area gets its own component file with a `RefDb*` prefix, avoiding naming collisions with future Profile Database components.

### SidebarPanel Pattern

SidebarPanel is shown on **all child pages** of Reference DB (NOT on the landing page), providing consistent cross-navigation:

| Page | SidebarPanel | Navigation |
|------|-------------|------------|
| `/control` (Landing) | ❌ Not shown | Card menu grid only |
| `/control/create` | ✅ Shown | Flat sidebar cross-navigation |
| `/control/manage` | ✅ Shown | Flat sidebar cross-navigation |
| `/control/backup-restore` | ✅ Shown | Flat sidebar cross-navigation |
| `/control/table-viewer` | ✅ Shown | Flat sidebar cross-navigation |
| `/control/log-viewer` | ✅ Shown | Flat sidebar cross-navigation |
| `/control/phase-status` | ✅ Shown | Flat sidebar cross-navigation |

**Layout Rules:**
- **Landing page** (`/control`): No sidebar. Card menu grid covers full content area.
- **Child pages**: SidebarPanel floats top-left under Header, fixed position. Content area has `paddingLeft: '240px'` to avoid being covered when sidebar is open.
- **Sidebar content**: Flat (non-tabbed) menu listing all Reference DB functions, matching the card buttons on the landing page.
- **Sidebar behavior**: Toggle button (☰ Menu / ✕ Close). When open, floats above page content fixed to top-left corner just under Header.

---

### Layout Component: `RefDbSidebar`

**File:** `web/src/components/Layout/RefDbSidebar.tsx`

A floating sidebar component used on all Reference DB child pages:

- Floats fixed top-left under Header section
- Toggle button (☰ Menu / ✕ Close)
- Menu items match card buttons on landing page
- Clicking a menu item navigates to that route and closes sidebar
- Content area has `paddingLeft: '240px'` to avoid being covered when sidebar open


---

## Component Structure

`ReferenceDbControl.tsx` now serves as a thin landing page that holds shared state and renders card buttons for each functional area. Each area is a separate component:

| Area | Component | File | Lines | Purpose |
|------|-----------|------|-------|---------|
| **Create Database** | `RefDbCreateControl` | `RefDbCreateControl.tsx` | ~150 | Agent/env/build selection + extraction trigger |
| **Manage Database** | `RefDbManageControl` | `RefDbManageControl.tsx` | ~450 | Open/close/enable/disable/delete databases |
| **Backup & Restore** | `RefDbBackupRestoreControl` | `RefDbBackupRestoreControl.tsx` | ~400 | SQLite backup/restore, purge/delete dialogs |
| **Table Viewer** | `RefDbTableViewerControl` | `RefDbTableViewerControl.tsx` | ~350 | Browse table content of open database |
| **Log Viewer** | `RefDbLogViewerControl` | `RefDbLogViewerControl.tsx` | ~60 | View extraction job logs |
| **Phase Status** | `RefDbPhaseStatusControl` | `RefDbPhaseStatusControl.tsx` | ~170 | View extraction phase status log |

**Total:** ~1,580 lines across 7 files (vs ~2,800 lines in single file)

---

## Card Menu

The landing page displays a command menu with 6 cards:

| Command | Icon | Component | Description |
|---------|------|-----------|-------------|
| Create Database | 🗄️ | `RefDbCreateControl` | Initiate extraction and populate a new database |
| Manage Database | 📂 | `RefDbManageControl` | Open, close, enable/disable reference databases |
| Backup & Restore | 💾 | `RefDbBackupRestoreControl` | Backup to SQLite file, restore from SQLite |
| Table Viewer | 🔍 | `RefDbTableViewerControl` | Browse table content of open database |
| Log Viewer | 📋 | `RefDbLogViewerControl` | View extraction job logs |
| Phase Status | 📊 | `RefDbPhaseStatusControl` | View extraction phase status log |

## Create Database Page (`RefDbCreateControl`)

### Component Structure

`RefDbCreateControl.tsx` handles agent/environment/build selection, phase/sub-phase configuration, and extraction triggering. It holds shared state for:

- `agents`, `builds`, `jobs` (from Core API)
- Selected agent/environment/build filters
- Phase configuration (`phaseConfig`): `phase_0_dcb`, `phase_1_metadata`, `phase_2_content`
- Content filter (`contentFilter`): `path_patterns`, `record_types`, `item_type_ids`, `subtype_ids`, `sub_phases`
- Resume behavior (`resumeFromCompleted`)
- Database state: `databaseExists`, `validateCorrect`
- Job operation state: `cancellingJobs`, `pausingJobs`
- Request message/error state

### Phase Dependency Enforcement

Phase checkboxes enforce dependencies at the UI level:

| Checkbox | Dependency | Behavior |
|----------|-----------|----------|
| Phase 0: DCB | None | Can be checked independently |
| Phase 1: Metadata | Phase 0 | Disabled unless Phase 0 checked; unchecking Phase 0 auto-unchecks Phase 1 & 2 |
| Phase 2: Content | Phase 0 + Phase 1 | Disabled unless both Phase 0 and Phase 1 checked; unchecking Phase 1 auto-unchecks Phase 2 |

### Cancel / Pause Buttons

Extraction jobs in `pending` or `running` status show action buttons in the Actions column:

| Button | Color | Applies To | Backend Endpoint | Action |
|--------|-------|-----------|-----------------|--------|
| **Cancel** | Red (`#d32f2f`) | pending, running | `DELETE /api/agents/jobs/{job_id}` | Marks job `cancelled`, releases extraction lock |
| **Pause** | Orange (`#f57c00`) | running | `PUT /api/agents/{agent_id}/config` | Sets `pause_requested: true`, agent pauses at next phase transition |

Buttons show a loading state ("Cancelling…" / "Pausing…") while the request is in flight.

### Recently Completed / Failed Section

Below "Extractions In Progress", a conditional section renders when there are jobs with status `completed` or `failed` where `completed_at` is within the last 15 minutes (900 seconds). Failed jobs have a subtle red-tinted background (`#3a1a1a22`). The section header reads **"Recently Completed / Failed (last 15 min)"**.

### Phase Status Indicators

When a database exists for the selected build, each phase checkbox shows a validation indicator:
- Green checkmark text `(validated)` — phase was already completed and validated
- Orange warning text `(needs validate)` — phase needs re-validation

### Extraction Request Payload

The `POST /api/agents/{agent_id}/extract` request body includes:

```json
{
  "environment": "LIVE",
  "build_number": 12913470,
  "force": false,
  "phase_config": {
    "phase_0_dcb": true,
    "phase_1_metadata": true,
    "phase_2_content": true
  },
  "resume_from_completed": false,
  "content_filter": {
    "sub_phases": [
      {
        "name": "Vehicles - Models",
        "enabled": true,
        "path_patterns": ["*/Vehicles/*/*.cgf", "*/Vehicles/*/*.dds"],
        "record_types": []
      },
      {
        "name": "Audio",
        "enabled": true,
        "path_patterns": ["*/Sounds/*", "*.wem"],
        "record_types": []
      }
    ]
  }
}
```

Response includes `database_exists`, `validate_correct`, `phase_config`, and `completed_phases` for UI state management.

---

## State Management

`ReferenceDbControl.tsx` holds **all shared state** needed by sub-components:

- Agents, builds, jobs, databases (from Core API)
- Selected agent/environment/build filters
- Opened database state (`openedDatabase`)
- Deleting database state (`deletingDatabase`)
- Database availability flags (`databaseAvailability`)
- Agent config (`agentConfig`, `configLoading`)
- Pause state (`pauseEnabled`)
- Phase status state (`phaseStatus`, `phaseStatusLoading`, `phaseStatusDb`)
- Request message/error state (`requestMessage`, `requestError`)
- System reset state (`isResetting`, `resetConfirmOpen`)

State is passed **down** to sub-components via props. Sub-components call back via handler props (e.g., `onBackup`, `onRestore`, `onPurge`, `onDelete`, `handleLoadDatabase`, `handleCloseDatabase`).

---

## Naming Convention

All Reference Database component files use the **`RefDb*` prefix** to avoid naming collisions with future Profile Database components (`ProfDb*`, `ProfileDb*`):

| Prefix | Purpose |
|--------|---------|
| `RefDb*` | Reference Database components (read-only from p4k archives) |
| `ProfDb*` | Profile Database components (read-write player/org data) — **future** |
| `GameDb*` | Game configuration database components — **future** |

See `docs/components/RefDbComponentPattern.md` for the full pattern specification.

---

## Frontend Routes

| Route | Component | SidebarPanel | Description |
|-------|-----------|-------------|-------------|
| `/control` | `ReferenceDbControl` | ❌ No | Landing page with card menu |
| `/control/create` | `RefDbCreateControl` | ✅ Yes | Agent/env/build selection + extraction trigger |
| `/control/manage` | `RefDbManageControl` | ✅ Yes | Open/close/enable/disable/delete databases |
| `/control/backup-restore` | `RefDbBackupRestoreControl` | ✅ Yes | SQLite backup/restore, purge/delete dialogs |
| `/control/table-viewer` | `RefDbTableViewerControl` | ✅ Yes | Browse table content of open database |
| `/control/log-viewer` | `RefDbLogViewerControl` | ✅ Yes | View extraction job logs |
| `/control/phase-status` | `RefDbPhaseStatusControl` | ✅ Yes | View extraction phase status log |

## Backend API Routes for Database Management

| Endpoint | Method | Description |
|----------|--------|-------------|
| `POST /api/agents/builds/{build_number}/databases` | POST | Register extracted database |
| `DELETE /api/agents/builds/{build_number}/databases/{database_name}` | DELETE | Delete extracted database (+ delete job record) |
| `POST /api/agents/builds/{build_number}/databases/{database_name}/load` | POST | Load/switch to an extracted database |
| `DELETE /api/agents/builds/{build_number}/databases/{database_name}/close` | DELETE | Close/unload an extracted database |
| `POST /api/agents/builds/{build_number}/databases/{database_name}/backup` | POST | Backup database to SQLite file (+ backup job record) |
| `POST /api/agents/builds/{build_number}/databases/{database_name}/restore` | POST | Restore database from SQLite file (+ restore job record) |
| `GET /api/agents/builds/{build_number}/databases/{database_name}/tables` | GET | List tables for selected database |
| `GET /api/agents/builds/{build_number}/databases/{database_name}/tables/{table_name}/rows` | GET | Get paginated rows from table |
| `POST /api/agents/database/purge-all` | POST | Purge ALL databases + job history (+ purge job record) |
| `POST /api/agents/builds/{build_number}/assign` | POST | Assign agent as extraction source |
| `POST /api/agents/builds/{build_number}/extraction-lock` | POST | Acquire extraction lock |
| `DELETE /api/agents/builds/{build_number}/extraction-lock` | DELETE | Release extraction lock |

---

## Migration Notes

### Before Refactor (v1.0)

- Single file: `ReferenceDbControl.tsx` (~2,800 lines)
- All logic, rendering, and state in one component
- Difficult to maintain; bugs in one area could impact others
- No clear component boundaries

### After Refactor (v2.0)

- Landing page: `ReferenceDbControl.tsx` (~1,400 lines)
- 6 focused sub-components in separate files
- Each component has a single responsibility
- Bugs in one area are isolated from others
- Easier to test, document, and extend

---

## Related Documentation

- `docs/components/RefDbComponentPattern.md` — Pattern/template specification for RefDb components
- `docs/architecture/feature-mapping.md` — Frontend/Backend/Container feature mapping
- `docs/database/schema.md` — Database schema documentation
- `docs/deployment/qa.md` — QA deployment instructions
