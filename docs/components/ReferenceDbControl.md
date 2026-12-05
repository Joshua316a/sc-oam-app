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
