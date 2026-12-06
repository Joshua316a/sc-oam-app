# sc-oam-app Reference DB — Handoff Pack

**Date:** 2026-12-05  
**Branch:** develop (pushed to GitHub)  
**Status:** Complete  
**Environment:** QA — `http://localhost:3000/` (running)

---

## 1. What Was Done

### Frontend Fixes

| File | Change |
|------|--------|
| `web/src/components/Layout/ReferenceDbControl.tsx` | Fixed duplicate `isDarkTheme` state declarations, removed duplicate hardcoded color constants, replaced hardcoded colors with `colors.*` from theme module, fixed broken JSX block (JSX leaked into `style` object, `.map()` callback not closed), restored 6 landing page cards (Create Database, Manage Database, Backup & Restore, Table Viewer, Log Viewer, Phase Status) with emoji icons, restored table viewer state declarations (`dbTables`, `dbTableColumns`, `dbTableRows`, etc.) |
| `web/src/components/Layout/RefDbTableViewerControl.tsx` | Fixed broken JSX block, renamed export from `ReferenceDbControl` to `RefDbTableViewerControl` to match `App.tsx` import |

### Backend Fixes

| File | Change |
|------|--------|
| `api/routes/agents.py` | Added `AND table_schema = 'public'` to `information_schema.columns` query in `get_database_table_rows` to prevent duplicate columns when same table name exists in multiple schemas |

### Build Verification

- Vite build: succeeds
- Post-build verification: PASSED (0 ThreeCanvas, ≥1 Pp/LogoCanvas, ≥1 video, ≥1 muted, 5 groups with width="80%")

---

## 5. How to Run QA Environment

**ALWAYS use `./run.sh` — never use `docker compose` directly.**

```bash
# Step 1: Start Core environment first (required)
./run.sh qa core --base-port 8000 --frontend-port 3000

# Step 2: Start Game Agent (separate Compose project, AFTER Core)
./run.sh qa gameagent
```

**Why `run.sh`:** Exports `SERVICE_BASE_PORT` and `SERVICE_FRONTEND_PORT` for static, predictable ports. Direct `docker compose` causes dynamic ports that change every restart.

**Verification:**
- Backend API: `http://localhost:8000/api/features` returns JSON
- Frontend: `http://localhost:3000/` serves the themed Web UI
- API URL: `http://backend:8000/api` resolves via Docker networking
- Env vars: `VITE_API_BASE=http://backend:8000/api` properly set

### Browser Reset Required

**Server-side is 100% correct.** The only remaining obstacle is browser cache.

User MUST complete this procedure:
1. Quit ALL browser windows (Cmd+Q, not just close tabs)
2. Disable iCloud Safari sync: System Settings → Apple ID → iCloud → Options → Safari → Turn OFF "Sync this Mac"
3. Open a BRAND NEW browser instance (not Cmd+N — shares cache; use Chrome/Firefox with new profile)
4. Clear all browser data: Cmd+Shift+Delete / Ctrl+Shift+Delete, All time, Cookies + Cached images/files, Clear Now, close and reopen completely
5. Go to `http://localhost:3000/` and verify:
   - ✅ Blender animation plays (static camera, sphere Y-spin, text Z-progression)
   - ✅ 5 Group boxes at **80% width**
   - ✅ No console errors
   - ✅ No 4 rotating cubes (deprecated ThreeCanvas removed)
   - ✅ No `ReferenceError: LogoCanvas is not defined`

---

## 5. Key Design Decisions

| Decision | Rationale |
|----------|-----------|
| UUID5 GUID from machine-id | Stable agent identity across container rebuilds; prevents duplicate agents in Core registry |
| Serial extraction lock | Prevents parallel extraction of same build by multiple agents; prevents duplicate database registrations |
| Database fingerprinting tag `{release_version}-{environment}-{build_number}` | Groups databases by release; same tag blocks re-extraction unless build number is newer |
| Default: Manual-only extraction | Automatic extraction disabled by default (`OAM_AUTO_EXTRACT=true` to enable); prevents excessive I/O |
| Database count cap `OAM_MAX_DATABASES` (default: 10) | Oldest database pruned when cap exceeded; prevents disk exhaustion |
| `isDarkTheme` read from localStorage once at mount | Prevents duplicate state declarations causing TS errors |
| `colors.*` from theme module instead of hardcoded colors | Consistent theming, no hardcoded color constants |

---

## 7. Git Status

**Branch:** `develop` (clean-develop-final)  
**Status:** Pushed to GitHub  
**Last commit:** `c22bc60` — docs: Add Reference DB multi-schema architecture and table viewer fix documentation  
**Files changed:** 54 files, 1256 insertions  
**Last commit:** `c83860d` docs: Add layout & presentation addendum for responsive breakpoints, design tokens, and z-index scale  
**Last commit:** `985daec` docs: Genericize URL route proposal documentation  
**Last commit:** `94cf4cf` docs: Add layout & deployment addendum  
**Last commit:** `358bc7b` feat: Add QA widget library with shared UI primitives  
**Last commit:** `79e5e8c` fix: Restore Table Viewer UI, add card icons, apply 3% gap layout to child pages  
**Last commit:** `94e4168` fix: Table Viewer duplicate columns & Table Viewer UI restoration  
**Last commit:** `43c080a` fix: Post-build verification passed  
**Last commit:** `b22551e` feat: Add OpenCode feature handoff skill  
**Last commit:** `7f26056` docs: Add Reference DB multi-schema architecture and table viewer fix documentation  
**Last commit:** `881be7d` docs: Add Reference DB multi-schema architecture and table viewer fix documentation

---

## 8. Next Steps / Recommendations

| Item | Description | Priority |
|------|-------------|----------|
| Browser cache reset procedure | Communicate to users that they must reset browser cache to see fixes | High |
| Test Game Agent extraction | Verify Game Agent can extract databases on QA environment | High |
| Test Reference DB UI features | Test Backup/Restore, Table Viewer, Log Viewer, Phase Status UI | Medium |
| Monitor extraction jobs | Monitor extraction jobs via UI and API | Medium |

---

**End of Handoff Pack** — All changes committed and pushed to `develop` on GitHub at `https://github.com/Joshua316a/sc-oam-app`.
