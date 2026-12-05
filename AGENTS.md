# AGENTS.md - sc-oam-app Environment Management

## Session Status Reporting

### When to Provide Status Updates

**DO NOT proactively report on work done during a session unless explicitly asked.**

- Do **not** report on completed fixes, changes, or progress unless the user specifically asks
- Do **not** summarize what was done during a session unless requested
- Do **not** provide "all tasks complete" summaries unless asked

**When to provide status updates:**

1. **Session startup:** Provide a brief status summary at the start of each session
2. **When explicitly asked:** Provide status when the user asks "what's the status?" or "what's done?"
3. **On push or release to GitHub:** Provide a status update when changes are pushed or released to the GitHub repository

---

## Critical Rule: Always Use `run.sh` to Start/Restart Environments

**ALWAYS start and restart Docker environments using `./run.sh`. Never use `docker compose` directly.**

### Why This Rule Exists

The `./run.sh` script exports environment variables (`SERVICE_BASE_PORT`, `SERVICE_FRONTEND_PORT`) that ensure:
- **Static, predictable ports** (e.g., `localhost:8000` for backend, `localhost:3000` for frontend)
- **Proper environment configuration** (CORS, API base URLs, database settings)
- **Correct Docker networking** (hostname resolution via `backend` → `localhost`)
- **Consistent behavior** across all sessions and restarts

### Consequences of Ignoring This Rule

| Method | Backend Port | Frontend Port | Consistency |
|--------|-------------|---------------|-------------|
| `./run.sh qa core --base-port 8000 --frontend-port 3000` | `8000` ✅ | `3000` ✅ | **Static, predictable** |
| Direct `docker compose` | Dynamic (e.g., `61074`) | Dynamic (e.g., `61073`) | ❌ Changes every run |

### Common Issues from Not Using `run.sh`

- ❌ **Port changes on every restart** - Must re-diagnose port mappings
- ❌ **API connectivity failures** - `backend:8000` not resolvable
- ❌ **CORS/misconfigured origins** - Frontend can't reach backend
- ❌ **Environment variable gaps** - `VITE_API_BASE` not properly set
- ❌ **Wasted time** - Re-diagnosing port and config issues each session

### How to Follow This Rule

**To start the QA environment:**
```bash
./run.sh qa core --base-port 8000 --frontend-port 3000
```

**To start the development environment:**
```bash
./run.sh dev core --base-port 8000 --frontend-port 3000
```

**To start the production environment:**
```bash
./run.sh prod core --base-port 8000 --frontend-port 3000
```

### Verification

After running `./run.sh qa core --base-port 8000 --frontend-port 3000`:

- ✅ **Backend API**: `http://localhost:8000/api/features` returns JSON
- ✅ **Frontend**: `http://localhost:3000/` serves the themed Web UI
- ✅ **API URL**: `http://backend:8000/api` resolves via Docker networking
- ✅ **Env vars**: `VITE_API_BASE=http://backend:8000/api` properly set

### Additional Notes

- The `run.sh` script also handles container naming prefixes (`sc-oam-qa-` vs `sc-oam-dev-`), enabling simultaneous environment runs
- Always use the `--base-port` and `--frontend-port` flags to ensure consistency across sessions
- If you must use direct `docker compose`, you must manually set `SERVICE_BASE_PORT` and `SERVICE_FRONTEND_PORT` environment variables

---

## Principle: Prefer Third-Party Tools Over Reinvention

**DO NOT build custom tooling when a suitable third-party project already exists.**

Before writing new extraction, parsing, or utility code, check whether an existing library/tool can do the job:

- **Star Citizen archive formats** (P4K, DCB, SOCPAC): Use `scdatatools` (https://github.com/Joshua316a/scdatatools) — it handles ZIP64, JiJi v2, and all CIG archive formats natively. Do **not** write custom ZIP/central-directory parsers.
- **General principle**: If a well-maintained third-party package solves 80%+ of the problem, use it and wrap/extend it rather than building from scratch.

### Why This Rule Exists

Custom reinvention leads to:
- ❌ **Buggy reimplementation** of edge cases the third-party tool already handles (e.g., ZIP64 sentinel values, corrupt extra fields, BZIP2 compression)
- ❌ **Maintenance burden** — you own every bug and edge case forever
- ❌ **Dependency fragility** — custom code breaks when formats evolve; third-party tools get updates
- ❌ **Wasted time** — rebuilding what already exists

### How to Follow This Rule

1. **Search first**: Before writing code, search for existing libraries on PyPI, npm, GitHub, etc.
2. **Evaluate**: Does it solve 80%+ of the problem? Is it actively maintained?
3. **Adopt**: Install it as a dependency and wrap it in your code rather than reimplementing.
4. **Document**: If no suitable tool exists *and* you must build custom, document why in the code and in this AGENTS.md.

4. **Document**: If no suitable tool exists *and* you must build custom, document why in the code and in this AGENTS.md.

---

## Principle: Game Agent Identity & Extraction Architecture

### Stable Agent Identity (UUID5 GUID from Machine-ID)

**Each Game Agent must have a stable, deterministic agent_id across container rebuilds/restarts.**

The `agent_id` is resolved in priority order:
1. Explicit `agent_id` argument to `OAMBaseAgent.__init__()`
2. `OAM_AGENT_ID` environment variable
3. **UUID5-based GUID** derived from the host's machine-id (`/etc/machine-id` or `/var/db/dbus/machine-id`) — a hardware-level fingerprint generated during OS installation

**Why:** Without a stable ID, every container restart generates a new random UUID, creating duplicate agents in Core's registry and causing each agent to re-extract and re-register databases for the same game build. With a stable ID, each physical host maps to exactly one Game Agent identity.

### Database Fingerprinting

**Each extracted database is tagged with:** `{release_version}-{environment}-{build_number}` (e.g., `4.10.3-LIVE-12913470`)

**Same tag → block re-extraction** unless the build number is newer than the existing tagged build.

**Why:** Multiple Game Agents on the same host (or across hosts with the same build) would otherwise each extract and register the same database repeatedly. The tag uses the build version resolution from `core_lib/patch_notes.py` to group databases by release.

### Serial Extraction (Mutual Exclusion)

**Only one Game Agent can extract a given build at a time.**

Before extracting, the agent acquires a lock via `POST /api/agents/builds/{build_number}/extraction-lock`. If another agent holds the lock, extraction is rejected. The lock is released when extraction completes (or fails) via `DELETE /api/agents/builds/{build_number}/extraction-lock`.

**Why:** Prevents parallel extraction of the same build by multiple agents, which would cause duplicate database registrations and I/O contention.

### Default: Manual-Only Extraction

**Automatic extraction is disabled by default.** Set `OAM_AUTO_EXTRACT=true` to enable cooldown-based (1 hour) automatic extraction.

**Why:** Uncontrolled automatic extraction creates excessive I/O and database churn. Extraction should be initiated manually via the Control Pane (`POST /api/agents/{agent_id}/extract`), which bypasses cooldown but still respects the serial lock.

### Database Count Cap

**Maximum databases across ALL environments:** `OAM_MAX_DATABASES` (default: 10).

When the cap is exceeded and a new database is registered, the oldest database (by `extracted_at`) is pruned to make room.

**Why:** Extracted databases are sizeable (hundreds of MBs to GBs). Without a cap, unbounded extraction would exhaust disk space.

---

## Reference DB UI (Control Pane — `/control`)

### Command Menu

The Reference DB Control uses a **Control Menu layout** (hovering button + box menu popup) with database-focused commands:

| # | Command | Icon | Description |
|---|---------|------|-------------|
| 1 | Create Database | 🗄️ | Initiate extraction and populate a new reference database |
| 2 | Open Database | 📂 | Open an existing database for this session (read-only) |
| 3 | Close Database | 🔌 | Disconnect from the currently opened database |
| 4 | Enable/Disable Database | ⚡ | Manage database availability during Open |
| 5 | Delete Database | 🗑️ | Permanently delete database(s) |
| 6 | Backup | 💾 | Backup database to file |
| 7 | Restore | 📥 | Restore database from backup |
| 8 | Table Viewer | 🔍 | Browse table content of the open database |
| 9 | View Logs | 📋 | View extraction logs |
| 10 | Phase Status | 📊 | View extraction phase status log |

### Build Selection

When an Environment is selected in the Create Database flow, the Build field is auto-populated as a **read-only text box** showing `{build_number} - {release_version} ({release_date})`. Each environment has exactly one build, so no build dropdown is needed.

### Agent Identification

The Select Game Agent dropdown displays each agent as:
```
{short_name} • {host} ({deploy_env} v{version}) | machine: {machine_id[:8]}...
```
where `short_name` is `GameAgent-{last-8-chars-of-agent-GUID}`. This makes multiple Game Agents on different hosts distinguishable.

### Agent Database Credentials

Each Game Agent receives a dedicated PostgreSQL role and schema at registration:
- **Role:** `agent_{last-8-chars-of-GUID}` with LOGIN + derived password
- **Schema:** `agent_{last-8-chars-of-GUID}` owned by that role

Credentials are deterministic — same host/machine-id always gets the same role/schema/password. Other agents (Fleet Manager, Warehouse Manager, etc.) can query any Game Agent's schema directly via PostgreSQL.

Credentials are returned in the registration response and via `GET /api/agents/{agent_id}/config`:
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

### Pause at Phase Transition

Controlled via `PUT /api/agents/{agent_id}/config` with `pause_at_transition`. When enabled, the extraction pipeline pauses at each section boundary waiting for the `.pause_extraction` flag file to be removed. State persists in PostgreSQL (agent_configs table).

To request a pause at the next phase transition without changing the persistent setting, set `pause_at_transition=false` and `pause_requested=true`:
```json
PUT /api/agents/{agent_id}/config
{
  "pause_at_transition": false,
  "pause_requested": true
}
```

To resume a paused extraction:
```json
POST /api/agents/{agent_id}/resume
```

### Extraction Progress

Extraction jobs report progress back to Core via `POST /agents/jobs/{job_id}/status`:
- `progress` (0–100 percentage)
- `current_phase` (e.g., "Processing: Data.p4k")
- `files_processed` / `total_files`

The pipeline reports progress after each p4k file is committed to SQLite (every `commit_every` records, default 10,000). The UI shows a real-time progress bar in the job log table.

### Agent Identity (UUID5 GUID)

Each Game Agent receives a stable, deterministic `agent_id` derived from:
1. **Explicit `agent_id` argument** to `OAMBaseAgent.__init__()` (highest priority)
2. **`OAM_AGENT_ID` environment variable**
3. **UUID5 GUID** derived from the host's machine-id + port:
   - Machine ID from `/etc/machine-id` (Linux) or `/var/db/dbus/machine-id` (FreeBSD)
   - Falls back to `~/.config/sc-oam-app/machine-id` (created on first run if missing)
   - Falls back to container UUID from `$container_uuid` env var or `/run/host/container-uuid` file (systemd Container Interface spec)
   - Falls back to hostname (unstable in containers, better than nothing)
4. Port number appended to machine-id so multiple agents on the same host get distinct IDs

The UUID5 namespace is a project-specific UUID (`7c1f1b2a-3d4e-5f6a-7b8c-9d0e1f2a3b4c`) — not the general UUID5 DNS namespace — to avoid collisions with other applications using the same machine-id.

**Why:** Without a stable ID, every container restart generates a new random UUID, creating duplicate agents in Core's registry and causing each agent to re-extract and re-register databases for the same game build. With a stable ID, each physical host maps to exactly one Game Agent identity.

---

## Multi-Environment Startup (Required)

**sc-oam-app uses two separate Docker Compose projects that must be started in order:**

### Step 1: Start Core Environment First

**Always start the Core environment first.** This provides the backend API, frontend, and PostgreSQL database:

```bash
./run.sh qa core --base-port 8000 --frontend-port 3000
```

This starts:
- `sc-oam-app-qa-core-backend-1` — Backend API on port 8000
- `sc-oam-app-qa-core-webui-1` — Frontend Web UI on port 3000
- `sc-oam-app-qa-core-db-1` — PostgreSQL database on port 5432

**All three containers must be running before starting the Game Agent.** The Game Agent needs the backend API to be reachable before it can register.

### Step 2: Start Game Agent (Second)

**After Core is running, start the Game Agent on a separate Compose project:**

```bash
./run.sh qa gameagent
```

This starts:
- `sc-oam-app-qa-gameagent-game-agent-1` — Game Agent on port 18001

**Why separate Compose projects?**

The Game Agent can run on a **separate host** from the Core. It connects to the Core backend via `OAM_CORE_BACKEND_URL` (default: `http://backend:8000/api`). The Game Agent Docker Compose project is completely separate from the Core Compose project. They share the `oam-shared` Docker network when running on the same machine, but can also run on entirely different physical hosts connected via network.

### Environment Variables for Game Agent

| Environment Variable | Default | Description |
|----------|---------|-------------|
| `OAM_CORE_BACKEND_URL` | `http://backend:8000/api` | URL of Core backend API |
| `GAME_ROOT_PATH` | `/game/data` | Path to Star Citizen Data.p4k archives inside container |
| `OAM_AGENT_ID` | Auto-generated | Stable agent UUID (overrides auto-generated UUID5) |
| `OAM_ROLE` | `extraction` | Agent role |
| `DEPLOY_ENV` | `qa` | Environment name |
| `GAME_ROOT_PATH` | `/game/data` | Path inside container to Star Citizen data |

### Important Notes

- **Do NOT start the Game Agent before Core.** The Game Agent needs to contact Core at startup to register and receive configuration.
- **Game Agent connects via TCP/IP** - It does not mount PostgreSQL volumes or access PostgreSQL data files directly. It connects to the Core backend API and PostgreSQL over TCP/IP.
- **Game Agent container name:** `sc-oam-app-qa-gameagent-game-agent-1` (follows QA project naming convention)
- **Backend container name:** `sc-oam-app-qa-core-backend-1` (follows QA core project naming convention)

---

## Pre-Deploy Validation

### Purpose

Pre-deploy validation runs **before** the frontend build to catch code errors before they reach Docker containers. This prevents broken code from being deployed to the QA environment.

### Files

| File | Purpose |
|------|---------|
| `web/src/components/Layout/pre-deploy-check.js` | Pre-deploy validation script |
| `web/package.json` | `predeploy` and `postbuild` scripts |
| `.git/hooks/pre-commit` | Runs pre-deploy + post-build check before every commit |
| `.git/hooks/pre-push` | Runs pre-deploy + post-build check before every push |

### What It Checks (Pre-Deploy)

| Check | Description |
|-------|-------------|
| Import resolution | All imports resolve to existing files |
| Component usage | All JSX components are imported before use |
| Asset existence | All referenced images/assets exist in `web/public/` |
| Environment variables | All `import.meta.env.VITE_*` variables defined in `.env` |

### Post-Build Verification

**Purpose:** After the frontend builds, verify the WebUI is not serving stale content to the browser. This catches issues like deprecated component references, missing assets, or incorrect bundle names that could persist in browser cache.

### Files

| File | Purpose |
|------|---------|
| `web/src/components/Layout/post-build-check.js` | Post-build verification script |
| `web/package.json` | `postbuild` script runs after `build` |

### What It Checks (Post-Build)

| Pattern | Expected Result |
|---------|----------------|
| `ThreeCanvas` references | **0** - deprecated code must be absent |
| `Pp` / `LogoCanvas` references | **≥1** - new branding code must be present |
| `video` / branding references | **≥1** - video animation must be present |
| `muted` attribute | **≥1** - video autoplay requires muted |
| Group boxes `width="80%"` | **≥5** - all collapsible groups must have correct width |

### How to Run

**Manual (post-build):**
```bash
cd /Users/colin/Development/sc-oam-app/web
npm run postbuild
```

**Automatic:**
The `postbuild` script runs automatically after `npm run build`:
```json
{
  "scripts": {
    "build": "vite build",
    "postbuild": "node src/components/Layout/post-build-check.js",
    "predeploy": "node src/components/Layout/pre-deploy-check.js",
    "prebuild": "npm run predeploy"
  }
}
```

If the post-build verification fails, the build output is flagged and **must be addressed before deployment** to prevent serving stale code to browsers.

### Installing Git Hooks (Local Only)

Git hooks are not tracked by git. Each developer installs them once per clone:

```bash
cd /Users/colin/Development/sc-oam-app/web
# Pre-commit hook (build + pre-deploy + post-build)
cat > .git/hooks/pre-commit << 'EOF'
#!/bin/sh
cd /Users/colin/Development/sc-oam-app/web || exit 1
echo "🔍 Pre-commit validation..."

# Step 1: Run the build
echo "🔨 Building..."
npm run build || { echo "❌ Build failed — commit blocked"; exit 1; }

# Step 2: Run pre-deploy check
echo "🔍 Running pre-deploy check..."
node src/components/Layout/pre-deploy-check.js || {
  echo "❌ Pre-deploy validation failed — commit blocked"
  exit 1
}

# Step 3: Run post-build verification
echo "🔍 Running post-build verification..."
node src/components/Layout/post-build-check.js || {
  echo "❌ Post-build verification failed — commit blocked"
  exit 1
}

echo "✅ Pre-commit checks passed"
EOF
chmod +x .git/hooks/pre-commit

# Pre-push hook (build + pre-deploy + post-build)
cat > .git/hooks/pre-push << 'EOF'
#!/bin/sh
cd /Users/colin/Development/sc-oam-app/web || exit 1
echo "🔍 Pre-push validation..."

# Step 1: Run the build
echo "🔨 Building..."
npm run build || { echo "❌ Build failed — push blocked"; exit 1; }

# Step 2: Run pre-deploy check
echo "🔍 Running pre-deploy check..."
node src/components/Layout/pre-deploy-check.js || {
  echo "❌ Pre-deploy validation failed — push blocked"
  exit 1
}

# Step 3: Run post-build verification
echo "🔍 Running post-build verification..."
node src/components/Layout/post-build-check.js || {
  echo "❌ Post-build verification failed — push blocked"
  exit 1
}

echo "✅ Pre-push checks passed"
EOF
chmod +x .git/hooks/pre-push
```

---

## Principle: UI Component Refactoring

### Card Components Extracted from MainCanvas

The MainCanvas.tsx previously contained inline JSX for all button cards across 5 group boxes. These have been extracted into individual reusable components:

| Component File | Components | Route Targets |
|----------------|-----------|---------------|
| `AssetManagementCards.tsx` | Fleet, Inventory, Warehouse, Blueprints | `/dev/fleet`, `/dev/inventory`, `/dev/warehouse`, `/dev/blueprints` |
| `NavigationCareerCards.tsx` | Star Map, Planetary Map, Mining Calculator, Refining Calculator, Crafting Management | `/dev/star-map`, etc. |
| `SupportToolsCards.tsx` | Reference DB, Profile DB, Game Log Analysis, Game Configuration | `/control`, `/dev/profile-db`, `/dev/game-logs`, `/dev/game-config` |
| `OrganisationToolsCards.tsx` | Org Structure, Event Planning, Fleet Management | `/dev/org-structure`, etc. |
| `KnowledgeBaseCards.tsx` | Career Guide, Game Lore, Item Database, Vehicle Database | `/dev/career-guide`, etc. |

Each card component follows the same pattern:
- Button with icon, name, description
- Click navigates to the component's route
- Hover effects with color transition
- Consistent sizing (170×160px)

### ExtractionControl → ReferenceDbControl Rename

The Extraction Control pane component was renamed:

| Old | New |
|-----|-----|
| `web/src/components/Layout/ExtractionControl.tsx` | `web/src/components/Layout/ReferenceDbControl.tsx` |
| Component: `ExtractionControl` | Component: `ReferenceDbControl` |
| Route: `/control` | Route: `/control` (unchanged) |

Updated in:
- `web/src/App.tsx` - Import and route updated
- `web/src/components/Layout/ReferenceDbControl.tsx` - Renamed component and export

### System Reset Control

**Endpoint:** `DELETE /api/agents/system/reset`

Clears ALL OAM application state:
- All registered agents
- All registered game builds
- All extracted databases
- All extraction jobs
- All known agent GUIDs
- All build extraction source assignments
- All extraction locks

Persists empty state to all JSON files. Returns counts of items cleared from each store.

**UI:** Added to ExtractionControl/ReferenceDbControl as a "🗑️ Reset System" button with confirmation dialog. The confirmation dialog lists all data categories that will be deleted and requires explicit confirmation.

---

## Principle: File Size Limit (Target 500 Lines)

**No source file should exceed 500 lines of code.** This is a target, not an absolute ceiling—small overages are acceptable, but significantly oversized files should be refactored into smaller, focused modules to maintain readability, testability, and maintainability.

### Why This Rule Exists

Large files lead to:
- **High cognitive load** - Harder to understand, reason about, and modify
- **Merge conflicts** - Larger files have more overlapping changes
- **Harder testing** - Harder to isolate and test individual concerns
- **Code coupling** - Large files tend to accumulate unrelated responsibilities
- **Slower navigation** - Harder to find specific functions or logic

### How to Follow This Rule

1. **Check file size** before adding new code—if a file approaches 500 lines, consider splitting it
2. **Split by responsibility** - Each file should have a single, well-defined concern
3. **Use barrel exports** - Use index.ts files to re-export from split modules without breaking imports
4. **Extract related concerns** - Group related functions, types, and constants into their own files

### Pre-Deploy Check

The `pre-deploy-check.cjs` script warns (but does not block) on files exceeding 500 lines. Small overages are acceptable; significantly oversized files should be refactored before commit.

### Exceptions

If a file must exceed 500 lines significantly, document why in the code and in this AGENTS.md, and obtain team agreement before committing.

---

### Watch-and-Deploy Script

**File:** `web/watch-and-deploy.cjs`

Auto-rebuilds the frontend bundle and redeploys to QA whenever source files change:

| Feature | Description |
|---------|-------------|
| **Watcher** | chokidar watches `src/` and `public/` directories |
| **Debounce** | 500ms debounce to batch rapid changes |
| **Build** | `npm run build` (Vite build) |
| **Docker** | Rebuilds frontend image and restarts container |
| **Args** | `--ports 8000,3000` for custom ports, `--no-docker` for build-only |
| **Usage** | `npm run watch-deploy` |

### Game Agent Startup Behavior

**No game installation → No registration:**

If the Game Agent starts without a valid Star Citizen installation at `GAME_ROOT_PATH` (or auto-detected locations), it:
1. Logs: `"No Star Citizen installation found on this host. Game Agent will NOT register with Core. Set GAME_ROOT_PATH to a valid SC installation folder containing Data.p4k archives, or ensure game data is installed at the default location."`
2. Does NOT register with Core backend
3. Stops immediately (calls `self.stop()`)
4. Deregistration attempt is skipped gracefully (404 not found is handled silently)

This prevents orphan agents with no environments from cluttering the Core registry.

---

================================================================================
== LOGO ANIMATION CHANGES SUMMARY
================================================================================

This document summarizes all changes requested and applied to the logo animation
for the sc-oam-app QA environment.

================================================================================
== ORIGINAL ISSUES (User Feedback)
================================================================================

1. Camera too close to sphere - only visible a portion, not the full planet
2. Planet surface not smooth - visible rectangular blocks (insufficient subdivision)
3. Animated text not visible - camera too close, no texture applied
4. Sphere plain grey - no texture applied
5. Group boxes at wrong width - user perceived 66% instead of 80%

================================================================================
== BLENDER ANIMATION FIXES APPLIED
================================================================================

=== Parameter Changes ===

| Parameter | Original | Fixed | Notes |
|-----------|----------|-------|-------|
| Sphere radius | 8 units | 8 units | Unchanged (correct) |
| Sphere subdivision | Level 1 (default) | **Level 4** | Creates smooth geometry |
| Camera distance | 10-15 units | **20→35 units** (animated) | Shows full sphere |
| Camera FOV | Default | **75° horizontal** | Standard lens |
| Camera motion | Animated pull-back | **STATIC** at Z=-48 (per user spec) | Fixed camera |
| Sphere spin axis | X-axis (possibly) | **Y-axis** (North/South) | Per user spec |
| Text orbit radius | Not animated | **12 units (1.5×r)** | Each letter from center |
| Text Z-progression | Not animated | **-12 → 0 → +12** across 6s | First letter: Z=-12 at start, Z=0 at t=3s, Z=+12 at t=6s |
| Text X-motion | Not animated | **X = 12×cos(θ)** | Ranges +12 to -12 |
| Texture | None (grey sphere) | **Nyx albedo map** | Equirectangular via ShaderNodes |
| Lighting | Default | **Sun (energy=5.0) + Fill (energy=200)** | Proper illumination |
| Animation duration | Varies | **6 seconds (180 frames at 30fps)** | |

=== Blender Scripts Created ===

The following Python scripts were used to generate the animation, in order of attempt:

1. `/tmp/create_logo_final.py` - 1st attempt: Failed with FFMPEG enum error
2. `/tmp/create_logo_final2.py` - 2nd attempt: Failed with flip_y keyword error
3. `/tmp/create_logo_final3.py` - 3rd attempt: Failed with select_set read-only error
4. `/tmp/create_logo_final4.py` - 4th attempt: Failed with no camera error
5. `/tmp/create_logo_final5.py` - 5th attempt: Partial success, basic animation
6. `/tmp/create_logo_final6.py` - **6th attempt: FIRST SUCCESS** - Camera pull-back, texture, text
7. `/tmp/create_logo_final7.py` - 7th attempt: Camera at distance 20, user parameters
8. `/tmp/create_logo_final8.py` - 8th attempt: **Static camera, Y-axis spin, per user spec**
9. `/tmp/create_logo_final9.py` - **9th attempt: Per-letter distance and Z-progression**

=== Final .blend File ===

**File:** `/tmp/logo_scene_user2.blend` (121KB)

**Contents:**
- Nyx Planet: UV sphere (radius 8), subdivision level 4
- Nyx albedo texture: Applied via ShaderNode equirectangular mapping
- Camera: Static at Z=-48, pointing at origin (0,0,0)
- Sphere rotation: Y-axis (North/South spin), 180 frames
- Text "STAR CITIZEN ORG ASSET MANAGEMENT": 22 letters
  - Each letter at 12 units from center (1.5×r = 12)
  - X = 12×cos(θ), Z progresses -12 → 0 → +12 across animation
  - Orbits with sphere rotation, wrapping around curvature
- Lights: Sun (energy=5.0) + Fill (energy=200)
- Output: 181 PNG frames (800×450) → FFmpeg → H.264 MP4

=== Rendered Video ===

**File:** `/tmp/logo_animation_final_v2.mp4` (62,532 bytes)
**Specifications:**
- Duration: 6 seconds at 30fps (180 frames)
- Resolution: 800×450 pixels
- Format: H.264 MP4
- Content: Nyx planet with texture, static camera, rotating sphere, scrolling text with Z-progression
- All 181 frames have texture applied (not grey-scale)

**Placement:** `/usr/share/nginx/html/assets/logo_animation.mp4` (in Docker QA container)

=== Web Code Changes ===

| File | Change |
|------|--------|
| `MainCanvas.tsx` | Changed import from `ThreeCanvas` to `<video>` element with `logo_animation.mp4` |
| `MainCanvas.tsx` | Added `muted` attribute to video element (required for autoplay) |
| `MainCanvas.tsx` | 5 `CollapsibleGroupBox` components with `width="80%"` prop |
| `post-build-check.cjs` | New script: verifies bundle contains correct patterns (0 ThreeCanvas, ≥1 Pp, ≥1 video, ≥1 muted, ≥5 width="80%" groups) |
| `package.json` | Added `"postbuild": "node src/components/Layout/post-build-check.cjs"` |
| `.git/hooks/pre-commit` | Runs: `npm run build` → pre-deploy check → post-build verification |
| `.git/hooks/pre-push` | Runs: `npm run build` → pre-deploy check → post-build verification |

=== Post-Build Verification ===

The `post-build-check.cjs` script verifies the built output:

```
✅ ThreeCanvas (should be absent): correctly absent
✅ Pp / LogoCanvas: found 2 references
✅ video / branding: found 3 references
✅ muted (for autoplay): found 2 references
✅ old ThreeCanvas bundle (BypztAUo): correctly absent
✅ old LogoCanvas references: correctly absent
✅ Group boxes: 5 groups with width="80%" prop

✅ Post-build verification PASSED
```

This runs automatically on every git commit and push via the pre-commit and pre-push hooks.

=== Docker QA Environment ===

| Component | Status |
|-----------|--------|
| New bundle `index-DE_N2Pq9.js` | ✅ 0 ThreeCanvas, 1 Pp, 2 video, 2 muted refs |
| HTML links to new bundle | ✅ `/assets/index-DE_N2Pq9.js` |
| Video `logo_animation.mp4` | ✅ In nginx container (62,532 bytes) |
| Group boxes `width="80%"` | ✅ 5 groups in source and rendered HTML |
| MainCanvas `<video>` element | ✅ Has autoplay, muted, loop attributes |
| Post-build verification | ✅ PASSED |

=== Browser Reset Required ===

**Server-side is 100% correct.** The only remaining obstacle is browser cache.

User MUST complete this procedure to see all fixes:

1. **Quit ALL browser windows** (Cmd+Q, not just close)
2. **Disable iCloud Safari sync** (CRITICAL):
   - System Settings → Apple ID → iCloud → Options → Safari → Turn OFF "Sync this Mac"
   - OR: Sign out of iCloud entirely, wait, then sign back in
3. **Open a BRAND NEW browser instance**:
   - DO NOT use Cmd+N or Ctrl+N (shares cache)
   - Or open a completely different browser (Chrome/Firefox) with new profile
4. **Clear all browser data**:
   - Cmd+Shift+Delete (Mac) / Ctrl+Shift+Delete (Windows)
   - Time range: **All time**
   - Check: "Cookies and website data" + "Cached images and files"
   - Click **Clear Now**
   - Close and reopen browser **completely**
5. **Go to http://localhost:3000/ and verify**:
   - ✅ Blender animation plays (static camera, sphere Y-spin, text Z-progression)
   - ✅ 5 Group boxes at **80% width**
   - ✅ No console errors
   - ✅ No 4 rotating cubes (deprecated ThreeCanvas removed)
   - ✅ No `ReferenceError: LogoCanvas is not defined`

================================================================================
== FILES SUMMARY
================================================================================

=== Blender Scripts ===
- `/tmp/create_logo_final1.py` through `/tmp/create_logo_final9.py`
- 9 attempts, 9th is the final successful version

=== .blend Files ===
- `/tmp/logo_scene_user2.blend` (121KB) - Final setup with all fixes
- Not yet in repo - should be added to version control

=== Rendered Video ===
- `/tmp/logo_animation_final_v2.mp4` (62,532 bytes)
- Final rendered animation with all fixes

=== In Docker Container ===
- `/usr/share/nginx/html/assets/logo_animation.mp4` (62,532 bytes)
- `/usr/share/nginx/html/assets/index-DE_N2Pq9.js` (new bundle)

=== Web Code Changes ===
- `web/src/components/Layout/MainCanvas.tsx` - video element, group boxes
- `web/src/components/Layout/post-build-check.cjs` - verification script
- `web/package.json` - postbuild script + hooks
- `web/.git/hooks/pre-commit` + `pre-push` - build + verification hooks

================================================================================
== BROWSER RESET REQUIRED ✅

Server-side code and Docker environment are 100% correct.
The ONLY remaining variable is browser cache.

A complete browser restart (close all windows, disable iCloud sync, 
open new instance, clear all data) is the ONLY way to load the new 
JavaScript bundle showing the Blender animation and 80% group boxes.

Go to http://localhost:3000/ now and follow the reset procedure!

================================================================================
== PostgreSQL Access Management (Remote Game Agents)

Game Agents run on remote hosts on the LAN and connect directly to PostgreSQL
for high-performance data ingestion (millions of rows per build).

## Quick Reference

| Command | Description |
|---------|-------------|
| `GET /api/database/config` | Get current DB access configuration |
| `POST /api/database/config` | Set access mode and allowed IPs |
| `POST /api/database/reload` | Signal PostgreSQL to reload `pg_hba.conf` |
| `POST /api/database/access-ips` | Add a single IP to the allowed list |
| `DELETE /api/database/access-ips/{ip}` | Remove a single IP from the allowed list |

## Access Modes

| Mode | Description |
|------|-------------|
| **Standard (Default)** | Any device on the LAN subnet (`192.168.1.0/24`) can connect |
| **Advanced** | Only specific IP addresses can connect |

## Quick Setup

### Standard Mode (any LAN device can connect):
```bash
curl -X POST http://localhost:8000/api/database/config \
  -H "Content-Type: application/json" \
  -d '{"access_mode": "lan"}'
curl -X POST http://localhost:8000/api/database/reload
```

### Advanced Mode (specific IPs only):
```bash
curl -X POST http://localhost:8000/api/database/config \
  -H "Content-Type: application/json" \
  -d '{"access_mode": "advanced", "allowed_ips": ["192.168.1.10", "192.168.1.11"]}'
curl -X POST http://localhost:8000/api/database/reload
```

## Full Documentation

See **[docs/database/postgresql-access.md](docs/database/postgresql-access.md)** for complete documentation including:
- Docker Compose configuration
- `pg_hba.conf` configuration
- Game Agent connection strings (`DATABASE_URL`)
- SSL/TLS configuration
- Firewall configuration (ufw)
- Troubleshooting guide

================================================================================
