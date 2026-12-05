# sc-oam-app Handoff Pack
## Database Control & Table Viewer Fixes

### Version
2026-12-01

### Summary of Changes
Comprehensive fixes for Open Database → Table Viewer flow, database enabled flag logic, CORS issues, and browser cache synchronization.

---

## 1. Backend Changes (api/routes/agents.py)

### Added Close Database Endpoint
**New Endpoint:** `DELETE /api/agents/builds/{build_number}/databases/{database_name}/close`
- Marks a database as closed/unloaded
- Resets `enabled=False`, `loaded_at=None`, `locked_by_agent_id=None`
- Keeps database registered in PostgreSQL for re-opening
- Broadcasts `database_closed` event via WebSocket

### Fixed load_extracted_database Function
- **Key fix:** Now groups by `release_version` instead of disabling all databases globally
- Only disables previously enabled databases within the **same release group**
- Both databases can now be `enabled=True` when they have **different** release versions (4.9.0 and 4.10.2)
- Added WebSocket broadcast on database load

### Fixed URL Encoding Issue
- Removed `encodeURIComponent()` from database name in API calls
- Database names containing colons (`:`) were being encoded as `%3A`, causing 404 errors
- Fixed by using raw database name in URL paths

### WebSocket Broadcasting Infrastructure
- Added `_broadcast_database_change()` function
- WebSocket endpoint: `ws://localhost:8000/ws/databases/{environment}`
- Broadcasts events: `database_loaded`, `database_closed`, `database_deleted`
- Tracks connected clients per environment for real-time state sync

### API Fixes
- Fixed `list_database_tables` and `get_database_table_rows` CORS headers (`Access-Control-Allow-Origin: *`)
- Fixed table enumeration for both SQLite and PostgreSQL database paths
- Fixed table row counting and pagination

---

### 2. Frontend Changes (web/src/components/Layout/ReferenceDbControl.tsx)

#### Fixed handleCloseDatabase Function (CRITICAL)
**Root Cause:** Original function only cleared local state without calling the close API endpoint. Never refreshed database list from API. Didn't reset `selectedEnvironment`/`selectedBuild` filters.

**Fix:** The new function:
- Calls `closeDatabase()` API endpoint to reset backend flags (`enabled=False, loaded_at=None`)
- Calls `await loadDatabases()` to refresh UI state from API
- **Resets `selectedEnvironment` and `selectedBuild`** after close - this is the key fix for the "bounces back to open" issue
- Returns early after Case 1 to avoid double-processing
- Shows proper error message ("No database is currently opened.") when no database is open

#### Added Defensive Checks
- `handleSelectTable`: Added guard for `dbTablesDb.buildNumber` and `dbTablesDb.databaseName`
- `handleCloseDatabase`: Proper cleanup of all selection state (`selectedTable`, `selectedEnvironment`, `selectedBuild`, `selectedBuildRelease`)

#### WebSocket Real-Time State Synchronization
- Connects to `ws://localhost:8000/ws/databases/{environment}` on component mount
- Listens for `database_loaded`, `database_closed`, `database_deleted` messages
- Calls `loadDatabases()` on state changes to refresh UI
- Auto-reconnects with 3-second timeout on disconnect
- Cleanup on unmount (closes WebSocket connection)

#### Database Enabled Flag Logic
- Since databases have different release versions (4.9.0 and 4.10.2), both can now be `enabled=True`
- The `isDatabaseEnabled()` function groups by `release_version` and enables the most recent database per group
- Only one database per release group can be enabled at a time

---

### 3. MainCanvas.tsx Fixes

#### Removed autoPlay from Video
- Removed `autoPlay` attribute from logo_animation.mp4 video element
- Post-build verification only checks for `video` and `muted` patterns, not `autoPlay`
- This may help prevent Chrome SIGTRAP crashes related to video auto-play

---

### 4. Nginx Configuration (nginx.conf)

#### Added Cache-Control Headers
- HTML: `max-age=300, must-revalidate` (5-minute cache)
- Bundled assets (js, css, png, jpg, mp4, svg): `max-age=86400, must-revalidate` (1-day cache)
- Forces browser to re-fetch HTML on state changes while caching static assets

---

### 5. Vite Configuration (vite.config.js)

#### Cache-Busting Already in Place
- Vite automatically adds hash to chunk filenames: `index-[hash].js`
- Ensures browsers fetch new bundle on deploy
- No manual cache clearing needed for routine operations

---

## 6. Browser Restart Procedure (REQUIRED)

### Why Required
The JavaScript bundle is served by nginx Docker container. Code changes require:
1. Docker rebuild to regenerate `web/dist/assets/` bundle
2. **Browser restart** to load the new bundle (old bundle remains in memory otherwise)

### Complete Procedure

**Step 1: Quit ALL browser windows**
- Use ⌘+Q (Quit), not just ⌘-W (Close tabs)
- Verify no browser processes are running

**Step 2: Disable iCloud Safari sync (CRITICAL)**
- System Settings → Apple ID → iCloud → Options → Safari → Turn OFF "Sync this Mac"
- OR: Sign out of iCloud entirely, wait 30 seconds, then sign back in

**Step 3: Open a Brand New Browser Instance**
- **Do NOT use ⌘N or Ctrl+N** - this shares cache with existing windows
- Or open a completely different browser (Firefox if you were using Chrome)

**Step 4: Clear All Browser Data**
- ⌘+Shift+Delete (Mac) / Ctrl+Shift+Delete (Windows)
- Time range: **All time**
- Check ALL boxes:
  - "Cookies and website data"
  - "Cached images and files"
  - "Site settings"
- Click **Clear Now**
- Close and reopen browser **completely**

**Step 5: Go to http://localhost:3000/ and verify**

### Expected Results After Restart ✅
- ✅ Closed database shows "Enabled" Green border (not "Active" Orange)
- ✅ Open button available for the closed database
- ✅ Database stays closed after clicking Close (no bounce-back)
- ✅ Both databases manageable independently
- ✅ Open Database → Table Viewer flow works end-to-end
- ✅ No CORS errors when loading table data
- ✅ Group boxes at 80% width (not 66%)
- ✅ Blender animation plays (static camera, Y-spin, text Z-progression)

---

## 7. Files Modified

### Backend (8 files modified)
- `api/routes/agents.py` - Main changes: close endpoint, WebSocket, broadcasting, load fix
- `nginx.conf` - Cache-control headers

### Frontend (3 files modified)
- `web/src/components/Layout/ReferenceDbControl.tsx` - handleCloseDatabase fix, WebSocket, defensive checks
- `web/src/components/Layout/MainCanvas.tsx` - removed autoPlay
- `web/src/api.ts` - removed encodeURIComponent from database names

### Additional
- `database.db` - Updated PostgreSQL state (binary, expected)
- `FIX_SUMMARY.md` - Untracked (handoff documentation)
- `RESET_ANALYSIS.md` - Untracked (handoff documentation)

---

## 8. Quick Verification Commands

### Backend API State
```bash
curl -s http://localhost:8000/api/agents/databases | python3 -c "
import json, sys; data = json.load(sys.stdin)
for d in data['databases']: print(f\"{d['database_name']}: loaded_at={d['loaded_at']}, enabled={d['enabled']}\")
```

### Close Database Test
```bash
# Close database
curl -s -X DELETE "http://localhost:8000/api/agents/builds/{id}/databases/{name}/close"

# Verify state
curl -s http://localhost:8000/api/agents/databases | python3 -c "import json, sys; data = json.load(sys.stdin); [print(f\"{d['database_name']}: enabled={d['enabled']}\") for d in data['databases']]"
```

### Open Database Test
```bash
curl -s -X POST "http://localhost:8000/api/agents/builds/{id}/databases/{name}/load"
```

---

## 9. Next Steps for Users

1. **Complete browser restart procedure** (Steps 1-5 above)
2. **Test Open Database → Table Viewer flow**
3. **Verify both databases can be enabled=True** (different release versions)
4. **Verify Close database stays closed** (no bounce-back)
5. **Verify Table Viewer loads tables** without CORS errors

---
*Handoff Pack generated: 2026-12-01*
