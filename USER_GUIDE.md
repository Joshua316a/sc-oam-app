# OAM v2 User Guide v0.2.0

## Quick Start

### 1. Prerequisites
- Docker and Docker Compose installed
- Star Citizen installed on your host machine
- OAM v2 backend running

### 2. Quick Start on macOS

#### Step 1: Ensure Docker is running
Docker Desktop must be running with the `oam-shared` network available.

#### Step 2: Start an environment via profile
The `run.sh` launcher now uses **profile-based** deployment. Profiles live in `profiles/` and define environment, agent, ports, and game data in a single JSON file.

```bash
# Launch QA platform (Core + Game Agent)
./run.sh --profile qa-core

# Launch QA Game Agent
./run.sh --profile qa-gameagent

# Launch Dev platform (Core only)
./run.sh --profile dev-core

# Launch Prod platform (Core only)
./run.sh --profile prod-core
```

**How it works:**
1. `engine.py` reads the profile JSON from `profiles/NAME.json`
2. All settings (environment, agent, ports, game_data) are applied from the profile
3. Docker Compose starts the appropriate containers with correct environment variables
4. The Game Agent scans `GAME_ROOT_PATH` for SC environments
5. Discovered environments register with the Core backend

**Exclusive mode:** Profile mode and CLI arguments cannot be mixed:
- `./run.sh --profile qa-core` ✅ profile mode
- `./run.sh qa gameagnt --game-data /path` ✅ CLI mode
- `./run.sh --profile qa-core --game-data /path` ❌ error: use one or the other

**Available profiles** (in `profiles/` directory):
- `qa-core` / `qa-gameagent` - QA platform with Core + Game Agent
- `dev-core` - Dev platform with Core only
- `prod-core` - Prod platform with Core only

#### Step 3: Access the UI
Open `http://localhost:3000/settings` and navigate to:
- **Build Versions** - See all discovered builds with release versions
- **Agent Configuration** - Set GAME_ROOT_PATH or configure extraction settings
- `./run.sh --profile qa-core` → profile mode (CLI args ignored)
- `./run.sh qa gameagnt --game-data /path` → CLI mode (profile ignored)
- `./run.sh --profile qa-core --game-data /path` → ❌ Error: "Profile mode and CLI arguments cannot be used together"



## Profile Launch Matrix

| Environment | **All-In-One** | **Core only** | **Game Agent only** |
|-------------|----------------|---------------|---------------------|
| **dev** | - | `dev-core` | - |
| **prod** | `oam-complete` | `prod-core` | - |
| **qa** | `oam-qa-complete` | `qa-core` | `qa-gameagent` |

### How the Matrix Works

This matrix shows the relationship between environments and profile types:

- **All-In-One**: Profiles that launch both Core and Game Agent together
- **Core only**: Profiles that launch Core only
- **Game Agent only**: Profiles that launch Game Agent only

### Current Mappings

| Environment | All-In-One Profile(s) | Core-only Profile(s) | Game Agent-only Profile(s) |
|-------------|----------------------|---------------------|---------------------------|
| **dev** | - | `dev-core` | - |
| **prod** | `oam-complete` | `prod-core` | - |
| **qa** | - | `qa-core` | `qa-gameagent` |

### Future Extensibility

When additional agents are defined, new profiles can be added to any cell:
- New All-In-One profiles can be added to any environment
- New Core-only profiles can be added to any environment  
- New Game Agent-only profiles can be added to any environment

The matrix is a living document that grows as the profile system evolves.

### Launch Mode Summary

| Mode | Command | Description |
|------|---------|-------------|
| **Profile mode** | `./run.sh --profile <name>` | Loads pre-configured profile (CLI args ignored) |
| **CLI mode** | `./run.sh <env> <agent> [options]` | Custom setup via command-line args |
| **Exclusive error** | `./run.sh --profile <name> --<arg>` | ❌ Profile and CLI args cannot be mixed |


| Mode | Command | Description |
|------|---------|-------------|
| **Profile mode** | `./run.sh --profile <name>` | Loads pre-configured profile (CLI args ignored) |
| **CLI mode** | `./run.sh <env> <agent> [options]` | Custom setup via command-line args |
| **Exclusive error** | `./run.sh --profile <name> --<arg>` | ❌ Profile and CLI args cannot be mixed |

### Per-Environment Settings

#### QA Environment (qa-core, oam-qa-complete)
- **Ports**: SERVICE_BASE_PORT=8000, SERVICE_FRONTEND_PORT=3000
- **Game Data**: `/Users/colin/Downloads/GameData` (mounted via `.env`)
- **Project Name**: `sc-oam-app-qa-core` (Core only) / `sc-oam-app-qa-gameagent` (Game Agent only) / `sc-oam-app-qa-complete` (All-In-One)
- **Containers**: Core + Game Agent + DB + Frontend
- **Compose Files**: `docker-compose.yml`, `docker-compose.qa.yml`, `docker-compose.agent.game.yml`

#### Dev Environment (dev-core)
- **Ports**: SERVICE_BASE_PORT=8001, SERVICE_FRONTEND_PORT=3001
- **Game Data**: Empty (no SC installation required for basic operation)
- **Project Name**: `sc-oam-app-dev-core`
- **Containers**: Core only (with source code mounts for edit-on-the-fly)
- **Compose Files**: `docker-compose.yml`, `docker-compose.dev.yml`

#### Prod Environment (prod-core, oam-complete)
- **Ports**: SERVICE_BASE_PORT=8000, SERVICE_FRONTEND_PORT=3000
- **Game Data**: Empty (production self-contained deployment)
- **Project Name**: `sc-oam-app-prod-core` (Core only) / `sc-oam-app-prod-complete` (All-In-One)
- **Containers**: 
  - Core only: Core + DB + PostgreSQL
  - All-In-One: Core + Game Agent + DB + Frontend
- **Compose Files**: `docker-compose.yml`, `docker-compose.prod.yml`, `docker-compose.agent.core.yml`

#### Game Agent only (qa-gameagent)
- **Ports**: SERVICE_BASE_PORT=8000, SERVICE_FRONTEND_PORT=3000 (from shared network)
- **Game Data**: `/Users/colin/Downloads/GameData` (mounted via `.env`)
- **Project Name**: `sc-oam-app-qa-gameagnt`
- **Containers**: Game Agent only
- **Compose Files**: `docker-compose.yml`, `docker-compose.qa.yml`, `docker-compose.agent.game.yml`

### Exclusive Mode

Profile mode and CLI arguments are exclusive — using both produces an error:

```bash
# ✅ Profile mode (CLI args ignored)
./run.sh --profile qa-core

# ✅ CLI mode (profile ignored)
./run.sh qa gameagnt --game-data /path

# ❌ Error: Profile and CLI args cannot be mixed
./run.sh --profile qa-core --game-data /path
```

**Profile JSON structure** (`profiles/NAME.json`):
```json
{
    "general": {
        "identify_components": ["core", "game-agent"],
        "platform": "qa",
        "description": "QA platform profile"
    },
    "components": [
        {
            "id": "core",
            "active": true,
            "settings": {
                "environment": "qa",
                "agent": "core",
                "base_port": 8000,
                "frontend_port": 3000,
                "game_data": ""
            }
        },
        {
            "id": "game-agent",
            "active": true,
            "settings": {
                "environment": "qa",
                "agent": "gameagnt",
                "base_port": 8000,
                "frontend_port": 3000,
                "game_data": "/Users/username/Downloads/GameData"
            }
        }
    ]
}
```

**Available profiles** (in `profiles/` directory):
- `qa-core` / `qa-gameagent` - QA platform with Core + Game Agent
- `dev-core` - Dev platform with Core only
- `prod-core` - Prod platform with Core only

**What happens:**
- The script sets `GAME_ROOT_PATH=/Users/username/Downloads/GameData`
- The Game Agent container starts
- The Agent scans the mounted folder for SC environments
- Discovered environments (LIVE, PTU, etc.) are registered with the Core backend
- The Build Versions tab in the UI shows all discovered environments

#### Step 4: Access the UI
Open `http://localhost:3000/settings` and navigate to:
- **Build Versions** - See all discovered builds with release versions
- **Agent Configuration** - Set GAME_ROOT_PATH or configure extraction settings

### 3. Quick Start on Windows (Git Bash/WSL)

The `run.sh` launcher is cross-platform. Copy it to create Windows equivalents:

```powershell
# Create run.bat (Windows)
copy run.sh run.bat
# Then run.bat --profile qa-core works identically

# Create run.ps1 (Windows PowerShell)
copy run.sh run.ps1
# Then run.ps1 --profile qa-core works identically
```

All complex logic is in `engine.py` (Python). The shell scripts are trivial 3-line shims that delegate to the Python engine.

#### Step 1: Ensure Docker is running
Docker Desktop must be running with the `oam-shared` network available.

#### Step 2: Start an environment via profile
Run `run.sh` or `run.bat`/`run.ps1` with a profile name:

```powershell
# Launch QA platform (Core + Game Agent)
.\run.sh --profile qa-core

# Launch QA Game Agent
.\run.sh --profile qa-gameagent

# Launch Dev platform (Core only)
.\run.sh --profile dev-core

# Launch Prod platform (Core only)
.\run.sh --profile prod-core
```

**How it works:**
1. `engine.py` reads the profile JSON from `profiles/NAME.json`
2. All settings (environment, agent, ports, game_data) are applied from the profile
3. Docker Compose starts the appropriate containers with correct environment variables
4. The Game Agent scans `GAME_ROOT_PATH` for SC environments
5. Discovered environments register with the Core backend

**Exclusive mode:** Profile mode and CLI arguments cannot be mixed:
- `.\run.sh --profile qa-core` ✅ profile mode
- `.\run.sh qa gameagnt --game-data /path` ✅ CLI mode
- `.\run.sh --profile qa-core --game-data /path` ❌ error: use one or the other

#### Step 3: Access the UI
Open `http://localhost:3000/settings` and navigate to:
- **Build Versions** - See all discovered builds with release versions
- **Agent Configuration** - Set GAME_ROOT_PATH or configure extraction settings

#### Step 3.5: Alternatively, mount via Docker CLI
If the run.sh doesn't automatically mount the volume, you can add it manually:
```bash
docker run -d \
  -v //C:/Program\ Files/Roberts\ Space\ Industries/StarCitizen:/game/data:ro \
  -e GAME_ROOT_PATH=/game/data \
  ...
```

#### Step 3.5 Alternative: Using NFS/SMB shares
Instead of direct path mounting, you can configure NFS/SMB shares on your platform and have the Game Agent mount those. See the "NFS/SMB Share Configuration" section below.

### 4. Using the User Interface

#### Build Versions Tab
- Shows all discovered game builds with their release versions
- LIVE builds ≥13165946 resolve to release 4.10.3
- PTU/EPTU shows as `PTU/{build_number}` or `EPTU/{build_number}`
- TECH-PREVIEW shows as `TECH-PREVIEW/{build_number}`
- Click on a build to see details and assign extraction source

#### Agent Configuration Tab
- Set `game_root_path` for each agent
- View discovered agents and their status
- Configure extraction cooldown, database URL, and other settings

#### Network Services
- View discovered agents via UDP broadcast autodiscovery
- Add agents as network services with live heartbeat tracking

### 5. NFS/SMB Share Configuration (Alternative to Direct Path Mount)

If you don't want to mount host folders directly into Docker containers, you can configure NFS or SMB shares:

#### On Windows Host:
1. Enable SMB 1.0/1.1 server (Control Panel → Programs → Turn Windows features on or off)
2. Share the Star Citizen folder: right-click → Properties → Sharing → Advanced Sharing
3. Set permissions: Read access for "Everyone" or specific users
4. Note the share path: `\\WIN-HOST\Games\StarCitizen`

#### Configure Game Agent to use the share:
The Game Agent can discover environments from a mounted NFS/SMB share. The `GAME_ROOT_PATH` should point to the mount point inside the container.

**In docker-compose.agent.game.yml:**
```yaml
volumes:
  - //WIN-HOST/Games/StarCitizen:/game/data:ro
```

**Or set GAME_ROOT_PATH via run.sh:**
```bash
./run.sh dev gameagnt --game-data "//WIN-HOST/Games/StarCitizen"
```

#### On macOS Host:
1. Enable SMB sharing: System Preferences → Sharing → File Options → "Share files and folders using SMB"
2. Share the folder: right-click → Get Info → Sharing & Permissions → Share folder
3. Note the share path: `\\mac-host-ip\Games\StarCitizen`

#### On Linux Host:
1. Install Samba: `sudo apt install samba` or `sudo dnf install samba`
2. Configure `/etc/samba/smb.conf`:
   ```
   [sc-citizen]
     path = /home/user/Games/StarCitizen
     browseable = yes
     read only = no
     guest ok = yes
   ```
3. Restart Samba: `sudo systemctl restart smbd`
4. Note the share path: `\\linux-host.local\sc-citizen` or `\\192.168.1.50\sc-citizen`

### 6. Troubleshooting

#### Game Agent doesn't discover environments
- Verify `GAME_ROOT_PATH` is set correctly
- Ensure the path contains SC sub-folders with `build_manifest.id` or `Data.p4k`
- Check Docker container logs: `docker compose logs extraction-agent`
- Verify the host folder has proper read permissions

#### Build Versions tab shows "No builds registered"
- Verify the Game Agent has started and completed discovery
- Check backend logs: `docker compose logs backend`
- Ensure the agent registered builds via `/api/agents/builds/register`

#### YAML parsing errors in compose files
- The `docker-compose.agent.game.yml` had a pre-existing anchor reference issue
- Fixed by removing the `<<: *common-env` reference and setting environment variables explicitly
- The run.sh script now sets GAME_ROOT_PATH as an environment variable instead of relying on the compose file anchor

#### Port conflicts
- Use `--base-port` and `--frontend-port` to customize ports
- Default assignments: dev (8001/3001), qa (8002/3002), prod (8000/3000)
- Conflicting ports will cause container startup failures

### 7. Development Workflow

```bash
# 1. Start the OAM environment
./run.sh qa core

# 2. Start the Game Agent with game data
./run.sh dev gameagnt --game-data /path/to/SC

# 3. Open the UI and check Build Versions
#    - Discoveries LIVE, PTU, EPTU, TECH-PREVIEW environments
#    - See release versions resolved correctly
#    - Assign extraction sources for builds

# 4. Monitor extraction pipeline
#    - Agent monitors game environment status
#    - After updates, 1-hour cooldown triggers extraction
#    - Extracted data available via /api/agents/builds/{id}/databases
```

### 8. Version Resolution Rules

The backend resolves build numbers to release versions as follows:

| Environment | Build Number | Release Version |
|---|---|---|
| **LIVE** | ≥ 13165946 | `"4.10.3"` |
| **LIVE** | < 13165946 | Previous release via thresholds |
| **PTU** | Any | `"PTU/{build_number}"` |
| **EPTU** | Any | `"EPTU/{build_number}"` |
| **TECH-PREVIEW** | Any | `"TECH-PREVIEW/{build_number}"` |

## Technical Notes

### Game Agent Discovery Logic
The Game Agent uses `core_lib/game_root.py` to discover environments:
1. Scans the `GAME_ROOT_PATH` directory for sub-folders
2. Checks each sub-folder for `build_manifest.id` or `Data.p4k`
3. Reads the build number from `build_manifest.id`
4. Registers each build with the Core backend via `/api/agents/builds/register`
5. The backend resolves release versions using `resolve_build_to_release()`

### Environment Variable Flow
1. `run.sh --game-data PATH` sets `GAME_ROOT_PATH=PATH`
2. Game Agent reads `GAME_ROOT_PATH` on startup
3. Agent scans `GAME_ROOT_PATH` for SC environments
4. Discovered environments registered with Core backend
5. Frontend UI displays builds via `/api/agents/builds` API

## Supported Environments

| Environment | Folder Name | Signature Files |
|---|---|---|
| **LIVE** | `LIVE/` | `build_manifest.id` + `Data.p4k` |
| **PTU** | `PTU/` | `build_manifest.id` + `Data.p4k` |
| **EPTU** | `EPTU/` | `build_manifest.id` + `Data.p4k` |
| **TECH-PREVIEW** | `TECH-PREVIEW/` | `build_manifest.id` + `Data.p4k` |
| **HOTFIX** | `HOTFIX/` | `Data.p4k` (qualifies without manifest) |

---
*Generated for OAM v2 deployment on $(date +%Y-%m-%d)*
