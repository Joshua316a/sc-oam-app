# 📦 sc-oam-app Deployment Architecture

## Overview

This document describes the multi-environment, multi-agent deployment architecture for sc-oam-app v0.1.0+. The architecture supports concurrent development, QA testing, and production deployment on the same host machine.

---

## 🏗️ Architecture Overview

| **Component** | **Description** |
|--------------|-----------------|
| **Profiles** | `dev`, `qa`, `prod` - environment-specific configurations |
| **Agents** | `core`, `gameagnt`, `web` - logical roles in distributed system |
| **Container Names** | Service-specific names enable simultaneous environments |
| **Volume Policies** | Mount points in dev, immutable in prod |
| **Database** | SQLite (dev) → PostgreSQL (qa/prod) + per-agent schemas |

---

## 📁 File Structure

```
sc-oam-app/
├── docker-compose.yml              # Base: external network 'oam-shared', volumes
├── docker-compose.dev.yml          # Dev profile (mount points, shims)
├── docker-compose.qa.yml           # QA profile (built artifacts)
├── docker-compose.prod.yml         # Prod profile (self-contained)
├── docker-compose.agent.game.yml   # Game extraction agent (SELF-CONTAINED, own network)
├── docker-compose.agent.web.yml    # Web UI agent
├── agents/                         # Agent-specific source code
│   ├── game_agent/                 # Game extraction agent
│   │   ├── game_agent.py           # Agent implementation with extraction pipeline
│   │   ├── agent_entrypoint.sh     # Container entrypoint
│   │   ├── README.md               # Usage guide
│   │   └── requirements.txt        # Python dependencies
│   └── monitoring/                 # Example monitoring agent
├── Dockerfile                      # Base image builder (Core backend)
├── Dockerfile.agent                # Agent image builder (Game Agent)
├── scripts/
│   └── run.sh                      # Unified entry point (creates oam-shared network)
├── api/routes/agents.py            # Agent registration & build tracking endpoints
├── api/routes/settings.py          # Settings API
├── core_lib/oam_agent_base.py      # OAMBaseAgent - broadcast + heartbeat
├── core_lib/game_root.py           # Cross-platform SC installation detection
├── web/src/components/Layout/      # React layout components
│   ├── MainCanvas.tsx              # Main landing page (5 collapsible groups)
│   ├── SidebarPanel.tsx            # Sidebar navigation
│   ├── AssetManagementCards.tsx    # Fleet, Inventory, Warehouse, Blueprints
│   ├── NavigationCareerCards.tsx   # Star Map, Planetary Map, Mining Calculator, Refining Calculator, Crafting Management
│   ├── SupportToolsCards.tsx       # Reference DB, Profile DB, Game Log Analysis, Game Configuration
│   ├── OrganisationToolsCards.tsx  # Org Structure, Event Planning, Fleet Management
│   ├── KnowledgeBaseCards.tsx      # Career Guide, Game Lore, Item Database, Vehicle Database
│   ├── ReferenceDbControl.tsx      # Extraction control + System Reset control (was ExtractionControl.tsx)
│   └── LogoCanvas.tsx              # Logo animation canvas
├── web/src/api.ts                  # Frontend API client
├── web/src/App.tsx                 # React app router
├── web/watch-and-deploy.cjs        # Auto-rebuild watch-and-deploy script
├── docs/                           # Documentation
│   ├── architecture/               # Architecture docs
│   ├── deployment/                 # Deployment guides
│   ├── features/                   # Feature documentation
│   ├── docs/                       # Design docs
│   ├── project/                    # Project planning
│   └── user/                       # User guides
└── templates/agent/                # Agent template for new agent types
```

---

## 🎯 Profiles

### **dev Profile** (`docker-compose.dev.yml`)

| **Aspect** | **Configuration** |
|-----------|------------------|
| **Purpose** | Local development with edit-on-the-fly |
| **Source Code** | Mounted via `./:/app:ro` |
| **Database** | SQLite on host (`./db/database.db`) |
| **Backend** | uvicorn with `--reload` |
| **Frontend** | Node.js Vite in Docker with polling |
| **Hot-Reload** | ✅ Enabled |
| **Container Names** | `sc-oam-dev-<service>-1` |

### **qa Profile** (`docker-compose.qa.yml`)

| **Aspect** | **Configuration** |
|-----------|------------------|
| **Purpose** | Quality Assurance black-box testing |
| **Source Code** | No mounts - built artifacts only |
| **Database** | PostgreSQL configured in compose |
| **Backend** | Static uvicorn (no --reload) |
| **Frontend** | Nginx serving built dist |
| **Hot-Reload** | ❌ Disabled (stable) |
| **Container Names** | `sc-oam-qa-<service>-1` |

### **prod Profile** (`docker-compose.prod.yml`)

| **Aspect** | **Configuration** |
|-----------|------------------|
| **Purpose** | Production deployment |
| **Source Code** | None inside container (self-contained) |
| **Database** | PostgreSQL internal to container |
| **Backend** | uvicorn production mode |
| **Frontend** | Nginx reverse proxy |
| **Hot-Reload** | ❌ Disabled |
| **Container Names** | `sc-oam-prod-<service>-1` |

---

## 🤖 Agents

### **Agent Types**

| **Agent** | **Role** | **Use Case** |
|----------|---------|-------------|
| **core** | Primary OAMv2 | Main application backend (Frontend + Backend + Database) |
| **gameagnt** | Extraction agent | Remote PC with game client — discovers SC install, runs extraction pipeline |
| **web** | Frontend UI | Web interface only |
| **monitoring** | Status monitoring | Example agent demonstrating autodiscovery |

---

## 🐳 Docker Compose Separation (Core vs Agent)

**CRITICAL: Core and Game Agent are COMPLETELY INDEPENDENT Docker compose projects.**
They are NEVER launched together in the same compose stack. Each is its own `docker compose up`
with its own project name.

### **Core Stack** (`sc-oam-app-{env}-core`)

The Core stack is a single compose project containing **three containers**:
- **Frontend** — Nginx serving the Web UI
- **Backend** — FastAPI API server
- **Database** — PostgreSQL

These three containers share a Docker network (`oam-shared`) **within the Core project only**.
They communicate with each other over this internal Docker network.

**Command:**
```bash
./run.sh qa core --base-port 8000 --frontend-port 3000
# Project: sc-oam-app-qa-core
# Compose files: docker-compose.yml + docker-compose.qa.yml
```

### **Game Agent Stack** (`sc-oam-app-{env}-gameagent`)

The Game Agent is a **separate, standalone compose project** containing **one container**:
- **Game Agent** — Python process running the extraction pipeline

It has its own compose file (`docker-compose.agent.game.yml`) which is self-contained
(defines its own `oam-shared` external network reference). It is launched independently
from Core.

**Command:**
```bash
./run.sh qa gameagnt --game-data "/Users/colin/Downloads/GameData"
# Project: sc-oam-app-qa-gameagent
# Compose file: docker-compose.agent.game.yml (self-contained)
```

### **Why Separate Projects?**

| Reason | Explanation |
|--------|-------------|
| **Independent lifecycle** | Core can be stopped/started without affecting Game Agent, and vice versa |
| **Remote deployment** | Game Agent runs on a different physical PC (the gaming machine) with no Docker access to Core's containers |
| **Failure isolation** | If the Game Agent crashes/OOMs (e.g., parsing 150GB Data.p4k), Core stays running |
| **Per-host disk storage** | Each project's volumes are independent; Game Agent writes extraction databases to its own host path |

---

## 🌐 Agent ↔ Core Network Communication

**Agent-to-Core communication always occurs over a physical LAN — even when Core and Game Agent
are running on the same host machine.** Docker container networking does NOT cross physical host
boundaries.

### Same Host (Local QA Testing)

When both Core and Game Agent run on the same machine:

```
┌─────────────────────────────────────────────────────────────────┐
│                    Physical Host Machine                        │
│                                                                 │
│  ┌─────────────────────┐      Physical LAN      ┌─────────────┐ │
│  │  Core Project       │ ◄─────────────────────►│ Game Agent  │ │
│  │  (docker network)   │      (TCP/UDP/IP)      │  Project    │ │
│  │                     │                        │             │ │
│  │  Backend:8000       │ ──────────────────────►│ Game Agent  │ │
│  │  Frontend:3000      │                        │  (standalone│ │
│  │  Database:5432      │                        │  container) │ │
│  └─────────────────────┘                        └─────────────┘ │
│         ▲                                               ▲       │
│         │               Shared oam-shared               │       │
│         │            Docker network (external)          │       │
│         │            (same-host only)                   │       │
└───────────────┴─────────────────────────────────────────┴───────┘
```

**Key point:** Even on the same host, the Game Agent reaches Core via `http://backend:8000/api`
over the Docker bridge network, OR via `http://localhost:8000/api` over the physical loopback.
The broadcast autodiscovery (UDP port 37020) also operates over the physical network stack —
it does NOT rely on Docker's internal container-to-container networking.

### Remote Host (Distributed Deployment)

When Game Agent runs on a different physical PC:

```
┌──────────────────────┐      Physical LAN / WAN      ┌──────────────────────┐
│   Host A (Core)      │ ◄───────────────────────────►│  Host B (Game Agent) │
│                      │   OAM_CORE_BACKEND_URL       │                      │
│  Backend:8000        │   (explicit HTTP over TCP)   │ Game Agent           │
│  Frontend:3000       │                              │ (standalone cont.)   │
│                      │                              │                      │
└──────────────────────┘                              └──────────────────────┘
```

**Configuration:**
```bash
# On Host B (the remote Game Agent host):
OAM_CORE_BACKEND_URL=http://<host-a-ip>:8000/api \
  ./run.sh qa gameagnt --game-data "/path/to/SC"
```

### **Docker Network Rules**

| Scenario | Docker Networks | Communication Path |
|----------|----------------|-------------------|
| Core only (same host) | 1 network (`oam-shared`) | Container-to-container over Docker bridge |
| Game Agent only (same host) | 1 network (`oam-shared`) | Single container, no internal network comms |
| Core + Game Agent (same host) | 1 shared network (`oam-shared`) | Over Docker bridge **or** physical loopback |
| Core + Game Agent (different hosts) | 1 network per host (isolated) | **Physical LAN** over TCP/IP via `OAM_CORE_BACKEND_URL` |

**Note:** The Game Agent compose file is self-contained and references `oam-shared` as an
external network. It does NOT create its own network. Only the Core project (3 containers)
benefits from an internal Docker network for container-to-container communication. A
multi-container Agent (unlikely but possible in future) would similarly get its own internal
Docker network.

---

## 📂 Shared Disk Storage per Host Platform

Each host machine participating in the sc-oam-app deployment has a shared on-disk storage
layout with **project demarcation areas** (per-project isolation) and **shared areas**
(cross-project common data).

### **Storage Layout**

```
/Users/<user>/sc-oam-app-storage/           # Root storage directory (host-specific)
├── core/                                   # Project demarcation: Core project data
│   ├── qa/                                 # QA environment data
│   │   ├── postgresql/                     # PostgreSQL data volume
│   │   ├── uploads/                        # User uploads
│   │   └── logs/                           # Core application logs
│   └── dev/                                # Dev environment data
│       ├── postgresql/
│       ├── uploads/
│       └── logs/
├── gameagent/                              # Project demarcation: Game Agent data
│   ├── qa/                                 # QA environment data
│   │   ├── extraction/                     # Extraction pipeline output
│   │   │   ├── databases/                  # SQLite reference databases (.db)
│   │   │   └── results/                    # Extraction result JSON
│   │   ├── game-data/                      # Mount point for SC installation (GAME_ROOT_PATH)
│   │   └── logs/                           # Game Agent logs
│   └── dev/
│       ├── extraction/
│       └── logs/
├── shared/                                 # Shared area: cross-project common data
│   ├── docker-networks/                    # Docker network metadata (oam-shared)
│   ├── certs/                              # SSL/TLS certificates
│   └── backups/                            # Cross-project backups
└── .env                                    # Host-level environment overrides
```

### **Project Demarcation Rules**

| Area | Purpose | Access | Example |
|------|---------|--------|---------|
| `core/{env}/` | Core project persistent data | Core containers only | PostgreSQL data, Core logs |
| `gameagent/{env}/` | Game Agent persistent data | Game Agent container only | Extraction DBs, game-data mount |
| `shared/` | Cross-project data | All projects | Certificates, backups |

### **GAME_ROOT_PATH Mapping**

The `--game-data PATH` argument sets `GAME_ROOT_PATH`, which maps to a subdirectory under
`gameagent/{env}/game-data/`:

```bash
# Host path → Container path mapping:
/Users/colin/Downloads/GameData      →  /game/data   (inside Game Agent container)
```

The host path is bind-mounted into the Game Agent container read-only (`:ro`) so the
extraction pipeline can read `.p4k` archives without modifying the host's game installation.

### **Volume Persistence**

| Volume | Host Path | Persisted Across Restarts | Survives `docker compose down` |
|--------|-----------|--------------------------|-------------------------------|
| Core PostgreSQL data | `core/{env}/postgresql/` | ✅ Yes | ✅ Yes |
| Core uploads | `core/{env}/uploads/` | ✅ Yes | ✅ Yes |
| Game Agent extraction DBs | `gameagent/{env}/extraction/databases/` | ✅ Yes | ✅ Yes |
| Game Agent game-data | `gameagent/{env}/game-data/` (bind mount) | ✅ Yes (host-owned) | ✅ Yes |
| Game Agent logs | `gameagent/{env}/logs/` | ✅ Yes | ✅ Yes |
|--------|----------------------|--------------------|
| **Broadcast on 37020** | ✅ Works, Core discovers agent | ❌ Blocked by routers |
| **Auto-registration** | ✅ Yes, zero config | ❌ No, needs explicit URL |
| **OAM_CORE_BACKEND_URL** | ❌ Not needed (if broadcast works) | ✅ Required for fallback |
| **run.sh complexity** | ./run.sh prod gameagnt --game-data PATH | OAM_CORE_BACKEND_URL=... ./run.sh prod gameagnt --game-data PATH |
| **User networking knowledge** | Minimal (just SC path) | Moderate (know Core's IP/hostname) |
| **Deployment frequency** | ~99.9% of personal deployments | ~0.1% (cross-subnet/WAN) |

**Design Rationale:** For a personal tool used by a single user, UDP broadcast provides the simplest "plug and play" experience for the vast majority of deployments (same-LAN). The OAM_CORE_BACKEND_URL fallback handles the rare edge cases (cross-subnet, WAN) without forcing complexity on the 99.9% case. A multicast design would add router configuration, firewall exceptions, and group management overhead for edge cases that don't match the use case.


**Star Citizen Installation Detection:**

The Game Agent discovers Star Citizen installations on its host using cross-platform
detection:

| Platform | Search Paths |
|----------|-------------|
| Windows | `C:\Program Files\Roberts Space Industries\*`, `C:\Program Files (x86)\Roberts Space Industries\*` |
| Linux | `~/.steam/steam/steamapps/common/Star Citizen*`, `~/Games/Star Citizen*` |
| macOS | `~/Library/Application Support/Star Citizen*`, `/Applications/Star Citizen*` |
| WSL | `/mnt/c/Program Files/Roberts Space Industries/StarCitizen*` |

**Environment Variables:**

| Variable | Default | Description |
|----------|---------|-------------|
| `GAME_ROOT_PATH` | Auto-detected | Path to Star Citizen installation |
| `OAM_CORE_BACKEND_URL` | `http://backend:8000/api` | Core backend URL (fallback; broadcast is primary) |
| `OAM_HEARTBEAT_INTERVAL` | `15` | Seconds between heartbeats |
| `OAM_AGENT_HOST` | Auto-detected | Hostname/IP where agent runs |
| `OAM_AGENT_PORT` | `8000` | Port agent listens on |

**Partial Installations:** A folder containing either `build_manifest.id` OR `Data.p4k`
is considered a valid Star Citizen environment. This supports agents running on hosts
with partial game installations (e.g., just the client without full game data).

**File Matching:** File discovery is case-insensitive, supporting Linux filesystems
where filenames may use different casing.

**Build Registration:** Each discovered environment is registered with Core as a
separate build. Agents register their discovered build number (from `build_manifest.id`)
and Core resolves it to a release version (e.g., build `13165946` → `4.10.3` for LIVE).

### **Agent Template**

New agents can be created from the copyable template at `templates/agent/`:

```
templates/agent/
├── README.md                      # Step-by-step creation guide
├── agent_entrypoint.sh            # Common container entrypoint
├── docker-compose.agent.<type>.yml# Compose service definition (copy & edit)
├── my_agent.py                    # Example agent implementation
└── requirements.txt               # Python dependencies
```

**Steps to create a new agent:**

1. **Copy** `templates/agent/` to `agents/<your-agent>/`
2. **Edit** `docker-compose.agent.<type>.yml` — set `OAM_AGENT`, `OAM_ROLE`, ports, volumes
3. **Edit** `my_agent.py` — subclass `OAMBaseAgent`, implement `run()`
4. **Run**: `./run.sh dev <your-agent-type>`

See `templates/agent/README.md` for full details.

### **Agent Autodiscovery (Network Broadcast)**

Agents self-register with the Core backend on startup via `OAMBaseAgent`. The discovery
uses **UDP network broadcast** — the agent announces itself on the local network without
needing to know Core's IP address:

1. Agent starts → creates UDP broadcast socket
2. Agent broadcasts `"Hello, I am a {agent_type} Agent"` on UDP port `37020`
   every 5 seconds, with its identity (agent_id, host, port, capabilities)
3. Core backend listens on port `37020`, hears the greeting, and registers
   the agent from the broadcast payload
4. Agent sends periodic heartbeats via `PUT /api/agents/{agent_id}/heartbeat`
   (to the discovered Core URL, or `OAM_CORE_BACKEND_URL` as fallback)
5. Frontend Settings UI displays discovered agents under **Settings → Agents**

| Endpoint | Method | Description |
|----------|--------|-------------|
| `POST /api/agents/register` | POST | Agent self-registers (via broadcast or HTTP) |
| `GET /api/agents/list` | GET | List all registered agents |
| `GET /api/agents/{agent_id}` | GET | Agent details |
| `PUT /api/agents/{agent_id}/heartbeat` | PUT | Keep-alive heartbeat |
| `DELETE /api/agents/{agent_id}` | DELETE | Deregister on shutdown |
| `GET /api/agents/discover` | GET | Discovery scan with active/stale counts |

**No hardcoded Core IP** — the broadcast socket handles discovery automatically.
`OAM_CORE_BACKEND_URL` is only used as a fallback if no Core responds to broadcast.

### Per-Agent Database Credentials

Each Game Agent receives a dedicated PostgreSQL role and schema at registration, enabling cross-agent data consumption (e.g., Fleet Manager and Warehouse Manager querying a Game Agent's extracted data directly via PostgreSQL).

| Aspect | Detail |
|--------|--------|
| **Role name** | `agent_<last-8-chars-of-agent-GUID>` |
| **Schema name** | `agent_<last-8-chars-of-agent-GUID>` |
| **Password** | SHA-256 derived from `machine_id:agent_id` (32 hex chars) |
| **Ownership** | Role owns the schema; schema grants USAGE + CREATE to role |
| **Deterministic** | Same host/machine-id always gets same role/schema/password |
| **Returned in** | `POST /api/agents/register` response and `GET /api/agents/{agent_id}/config` |

**Example agent registration response:**
```json
{
  "status": "registered",
  "agent_id": "gameagnt-579243f6-e9cc-58a0-8140-b5d876ca0390",
  "short_name": "GameAgent-b5d876ca0390",
  "db_username": "agent_b5d876ca",
  "db_password": "239de6cdb5c72147ba12239185602a9c",
  "db_schema": "agent_b5d876ca"
}
```

**Cross-agent query example** (Fleet Manager reading Game Agent's data):
```sql
-- Connect as the Game Agent's role
PGPASSWORD=239de6cdb5c72147ba12239185602a9c psql \
  -U agent_b5d876ca -d sc_oam_qa

SET search_path TO agent_b5d876ca;
SELECT * FROM raw_entries LIMIT 100;
SELECT * FROM parsed_content WHERE content_type = 'xml' LIMIT 50;
```

**PostgreSQL tables available in each agent schema:**
- `raw_entries` — extracted file metadata from `.p4k` archives
- `parsed_content` — parsed XML/socpak content

Agent can still operate via HTTP API even if DB credential creation fails.

### Game Agent Startup Behavior

**No game installation → No registration:**

If the Game Agent starts without a valid Star Citizen installation at `GAME_ROOT_PATH`
(or auto-detected locations), it:

1. Logs: "No Star Citizen installation found on this host. Game Agent will NOT register with Core. Set GAME_ROOT_PATH to a valid SC installation folder containing Data.p4k archives, or ensure game data is installed at the default location."
2. **Does NOT register** with Core backend
3. Stops immediately (calls `self.stop()`)
4. Deregistration attempt is skipped gracefully (404 not found is handled silently)

This prevents orphan agents with no environments from cluttering the Core registry.

### Agent Endpoint Matrix (Environment → Agent Type → Host:Port)

Instead of manually entering host and port for each network service, users can select an **Environment** and **Agent Type** from the Agent Endpoint Matrix. The matrix resolves the correct host:port automatically.

**Matrix Structure:**

| Environment | Agent Type | Host | Port | Description |
|-------------|-----------|------|------|-------------|
| dev | core | localhost | 8000 | Primary OAMv2 backend |
| dev | core_db | localhost | 5432 | Core database |
| dev | core_frontend | localhost | 3000 | React web UI |
| dev | gameagnt | localhost | 8000 | Game extraction agent |
| dev | web | localhost | 3000 | Web UI agent |
| qa | core | localhost | 8000 | Core backend (QA) |
| qa | core_db | localhost | 5432 | Core database (QA) |
| qa | core_frontend | localhost | 3000 | Web UI (QA) |
| qa | gameagnt | localhost | 8000 | Game agent (QA) |
| qa | web | localhost | 3000 | Web UI agent (QA) |
| qa | monitoring | localhost | 8000 | Monitoring agent |
| prod | core | localhost | 8000 | Core backend (Prod) |
| prod | core_db | localhost | 5432 | Core database (Prod) |
| prod | core_frontend | localhost | 3000 | Web UI (Prod) |

**In the Settings UI (Core Agent → Network Services):**
1. Select **Environment** (dev/qa/prod)
2. Select **Agent Type** from the filtered list for that environment
3. The resolved endpoint (host:port) is displayed
4. Click **"Add from Matrix"** to create the network service

**Source:** `AGENT_ENDPOINT_MATRIX` in `web/src/components/Layout/SettingsCanvas/SettingsCanvas.tsx`

### **Linking Network Services to Discovered Agents**

Network services can be linked to autodiscovered agents for live heartbeat tracking:

1. In **Settings → Agents**, agents register automatically and appear with live status
2. In **Settings → Core Agent → Network Services**, click **"Add from Discovered Agents"** to add any discovered agent as a network service
3. Linked services show live heartbeat status (running/stale/disconnected) instead of static connection state
4. The Agent Link column shows `agent_type/deploy_env` for linked services

### **Extraction Pipeline (Mirrors Star Citizen Game Client)**

The Game Agent runs an extraction pipeline that mirrors the Star Citizen game client's data processing:

| Step | Description |
|------|-------------|
| ① **Discover .p4k archives** | Scan each game environment (LIVE, PTU, etc.) recursively for `.p4k` archive files |
| ② **Enforce cooldown** | Game client enforces a post-update cooldown (default: 1 hour / 3600s). Extraction only runs after this cooldown has elapsed |
| ③ **Parse archives** | Each `.p4k` archive is parsed via `api/services/extraction.py` — validates magic bytes, reads chunk headers, extracts categorized records |
| ④ **Categorize data** | Extracted records are categorized: ships, inventory, blueprints, unknown |
| ⑤ **Deduplicate** | Records are deduplicated across multiple archives by `(name, category)` key |
| ⑥ **Create reference databases** | Separate SQLite databases are created per category per environment |
| ⑦ **Report results** | Extraction results saved to `~/.config/sc-oam-app/agents/{agent_id}-extraction-results.json` |

**Game client behavior mirrored:**

- **Post-update cooldown**: After game patches update `.p4k` archives, the agent waits for the cooldown period before extracting — ensuring the game client has finished writing files
- **Change detection**: The agent tracks `.p4k` file modification times; if archives change between cycles, extraction is triggered
- **Environment isolation**: Each game environment (LIVE, PTU) is extracted separately into its own reference database

**Core can configure the cooldown:**

```json
PUT /api/agents/{agent_id}/config
{
  "extraction_cooldown": 7200
}
```

### **Agent Identification (env vars)**

```python
agent_type = os.getenv("OAM_AGENT", "core")
role = os.getenv("OAM_ROLE", "primary")
deploy_env = os.getenv("DEPLOY_ENV", "dev")
```

**Used in `app.py`:**
```python
if deploy_env == "dev":
    DEBUG = True
elif deploy_env == "prod":
    DEBUG = False
else:  # qa
    DEBUG = False
```

---

## 📦 Container Naming Convention

**Key Feature:** Different container names enable dev + QA on same host simultaneously.

| **Profile** | **Container Name Prefix** | **Example Names** |
|------------|--------------------------|-----------------|
| **dev** | `sc-oam-dev-` | `sc-oam-dev-backend-1`, `sc-oam-dev-frontend-1` |
| **qa** | `sc-oam-qa-` | `sc-oam-qa-backend-1`, `sc-oam-qa-frontend-1` |
| **prod** | `sc-oam-prod-` | `sc-oam-prod-backend-1`, `sc-oam-prod-frontend-1` |

**Why this works:**
- Docker compose appends a suffix to service names
- `sc-oam-dev-backend` and `sc-oam-qa-backend` are different containers
- Both can run on the same host on different ports (or same ports with separate networks)
- No conflicts when working on new features while testing previous release

**Example:**
```bash
# Dev environment (port 8000, 3000)
docker compose --profile dev up
# → sc-oam-dev-backend-1 on :8000
# → sc-oam-dev-frontend-1 on :3000

# QA environment (different ports or same ports via separate networks)
docker compose --profile qa up
# → sc-oam-qa-backend-1 on :8001 (or :8000 on separate net)
# → sc-oam-qa-frontend-1 on :3001 (or :3000 on separate net)
```

---

## 🚀 Unified Entry Point: `run.sh`

```bash
#!/bin/bash
# Usage: ./run.sh [dev|qa|prod] [core|gameagnt|web]

ENVIRONMENT=${1:-dev}
AGENT=${2:-core}

# Validation
if [[ ! "$ENVIRONMENT" =~ ^(dev|qa|prod)$ ]]; then
    echo "❌ Environment must be: dev, qa, or prod"
    echo "Usage: $0 [dev|qa|prod] [core|gameagnt|web]"
    exit 1
fi

if [[ ! "$AGENT" =~ ^(core|gameagnt|web)$ ]]; then
    echo "❌ Agent must be: core, gameagnt, or web"
    echo "Usage: $0 [dev|qa|prod] [core|gameagnt|web]"
    exit 1
fi

echo "🚀 Starting sc-oam-app ${ENVIRONMENT}/${AGENT}..."

docker compose \
  -f docker-compose.yml \
  -f "docker-compose.${ENVIRONMENT}.yml" \
  -f "docker-compose.agent.${AGENT}.yml" \
  up --build
```

**Examples:**
```bash
# Start dev + core agent
./run.sh dev core

# Start QA + game agent (while dev runs separately)
./run.sh qa gameagnt

# Start prod + core agent for production deployment
./run.sh prod core
```

---

## 🛠️ Entrypoint Scripts

### **`dev_entrypoint.sh`** - Development Shim

```bash
#!/bin/bash
set -e

# Runs code from mounted host directory with auto-reload
mkdir -p /app

exec python -m uvicorn app:app \
  --host 0.0.0.0 \
  --port 8000 \
  --reload \
  --reload-dir /app
```

### **`game_entrypoint.sh`** - Game Agent Extraction

```bash
#!/bin/bash
set -e

mkdir -p /app
mkdir -p /game/data

# Extraction pipeline with 1-hour cooldown
exec python -m api.services.extraction \
  --cooldown 3600 \
  --monitor \
  --database-url "sqlite:////host_db/database.db"
```

### **`prod_entrypoint.sh`** - Production Self-Contained

```bash
#!/bin/bash
set -e

exec python -m uvicorn app:app \
  --host 0.0.0.0 \
  --port 8000 \
  --worker-class uvicorn.workers.UvicornWorker
```

---

## 📡 Backend Control Endpoints

**Frontend can control backend from within the running application:**

| **Endpoint** | **Method** | **Description** |
|-------------|-----------|-----------------|
| `/api/backend/start` | POST | Start the backend container |
| `/api/backend/stop` | POST | Stop the backend container |
| `/api/backend/restart` | POST | Restart the backend container |
| `/api/backend/status` | GET | Get backend status |

**`api/routes/control.py`:**
```python
from fastapi import APIRouter, HTTPException
import subprocess

router = APIRouter(prefix="/api/backend", tags=["control"])

@router.get("/status")
async def backend_status():
    result = subprocess.run(
        ["docker", "compose", "ps", "--format", "{{.Name}} {{.Status}}"],
        capture_output=True, text=True
    )
    return {"status": result.stdout}

@router.post("/start")
async def restart_backend():
    result = subprocess.run(
        ["docker", "compose", "start"],
        capture_output=True, text=True
    )
    return {"status": "started", "output": result.stdout}

@router.post("/stop")
async def stop_backend():
    result = subprocess.run(
        ["docker", "compose", "stop"],
        capture_output=True, text=True
    )
    return {"status": "stopped", "output": result.stdout}

@router.post("/restart")
async def restart_backend():
    result = subprocess.run(
        ["docker", "compose", "restart", "backend"],
        capture_output=True, text=True
    )
    return {"status": "restarting", "output": result.stdout}
```

**Include in `app.py`:**
```python
from api.routes import control
app.include_router(control, prefix="/api/backend", tags=["control"])
```

---

## 🎮 Usage Scenarios

### **Scenario 1: Development + QA Simultaneous**

```bash
# Terminal 1: Start development environment
./run.sh dev core
# → Backend on http://localhost:8000 (with --reload)
# → Frontend on http://localhost:3000 (Vite HMR)
# → Docker containers: sc-oam-dev-backend-1, sc-oam-dev-frontend-1

# Terminal 2: Start QA environment (while dev runs)
./run.sh qa core  
# → Backend on http://localhost:8001 (QA profile)
# → Frontend on http://localhost:3001 (QA profile)
# → Docker containers: sc-oam-qa-backend-1, sc-oam-qa-frontend-1

# Both environments run simultaneously on same host!
# Work on new features in dev, test previous release in QA
```

### **Scenario 2: Development + Production**

```bash
# Terminal 1: Development for new features
./run.sh dev core

# Terminal 2: Production deployment (separate host or different network)
./run.sh prod core
```

### **Scenario 3: Agent-Specific Distributed**

```bash
# Core OAMv2 on host machine
./run.sh dev core

# Extraction agent on separate PC (gameagnt)
# (SSH to game PC and run:)
./run.sh dev gameagnt

# Web UI access
./run.sh dev web
```

All three on the same network (`oam-net`), coordinated through API.
```

## 📦 Per-Component Deployment Models

The architecture supports three deployment patterns, from simplest to most complex:

### **Pattern 1: All-in-One Host** (easiest)

```bash
# Core + Game Agent + Monitoring on single host
./run.sh qa core
# (separate terminal)
./run.sh qa gameagnt --game-data "/path/to/SC"
./run.sh qa monitoring
```

**Use case:** Local development, single-machine testing.
**Network:** Single LAN - UDP broadcast autodiscovery works.
**Knowledge required:** Minimal - just run the `run.sh` commands.

### **Pattern 2: Core + One Agent on Separate Host** (moderate)

```bash
# Host A - Core
$ ./run.sh prod core

# Host B - Game Agent (same LAN as A)
$ ./run.sh prod gameagnt --game-data "/path/to/SC/install"
# → Broadcast on 37020 → Core discovers agent auto-magically

# Host B - Monitoring (same LAN as A)
$ ./run.sh prod monitoring
# → Broadcast → auto-registration
```

**Use case:** Core on laptop, agent on desktop on same network.
**Network:** Same LAN - broadcast works for agent, may need `OAM_CORE_BACKEND_URL` for monitoring across subnets.
**Knowledge required:** Moderate - know SC install path on host B.

### **Pattern 3: Fully Distributed Across Multiple Hosts** (rare)

```bash
# Host A - Core (192.168.1.100)
$ ./run.sh prod core

# Host B - Game Agent (different subnet, 192.168.2.50)
$ OAM_CORE_BACKEND_URL=http://192.168.1.100:8000/api \
  ./run.sh prod gameagnt --game-data "/path/to/SC/install on B"
# → Broadcast blocked by router → Falls back to OAM_CORE_BACKEND_URL

# Host C - Monitoring (different subnet, 10.0.0.40)
$ OAM_CORE_BACKEND_URL=http://192.168.1.100:8000/api \
  ./run.sh prod monitoring
# → Broadcast blocked → Falls back to OAM_CORE_BACKEND_URL
```

**Use case:** Core in data center, agents on remote sites.
**Network:** Routed/WAN - broadcast never crosses routers. `OAM_CORE_BACKEND_URL` required.
**Knowledge required:** Advanced - know Core's IP/hostname, set env var per host.

### **Pattern Summary**

| Pattern | Hosts | Network | Broadcast | `OAM_CORE_BACKEND_URL` | Knowledge |
|---------|-------|---------|-----------|------------------------|-----------|
| 1: All-in-One | 1 host | Single LAN | ✅ Works | ❌ Not needed | Minimal |
| 2: Core + One Agent | 2 hosts | Same LAN | ✅ Works | ❌ Not needed (agent) | Moderate |
| 3: Fully Distributed | 3+ hosts | Different subnets | ❌ Blocked | ✅ Required | Advanced |

---

## 📊 Environment Comparison Table

| **Aspect** | **dev** | **qa** | **prod** |
|-----------|---------|--------|----------|
| **Container Prefix** | `sc-oam-dev-` | `sc-oam-qa-` | `sc-oam-prod-` |
| **Backend Port Formula** | `BASE_PORT + 1` (default: 8001) | `BASE_PORT + 2` (default: 8002) | `BASE_PORT + 0` (default: 8000, internal by default) |
| **Frontend Port Formula** | `BASE_FRONTEND_PORT + 1` (default: 3001) | `BASE_FRONTEND_PORT + 2` (default: 3002) | `BASE_FRONTEND_PORT + 0` (default: 3000, via reverse proxy) |
| **Source Mounts** | ✅ `./:/app:ro` | ❌ None (built) | ❌ None (image-only) |
| **Database** | SQLite host mount | PostgreSQL configured | PostgreSQL internal |
| **Hot-Reload** | ✅ Yes | ❌ No | ❌ No |
| **Debug Mode** | True | False | False |
| **Use Case** | Feature development | Release testing | Production |
| **Base Port Customization** | ✅ `--base-port N` in run.sh | ✅ `--base-port N` in run.sh | ✅ via docker-compose.yml `BASE_PORT` variable |

**Port Scheme:**
- Uses a `BASE_PORT` variable (default: 8000) with profile offsets:
  - `dev` = base + 1
  - `qa` = base + 2
  - `prod` = base + 0
- Same scheme for frontend with `BASE_FRONTEND_PORT` (default: 3000)
- Change one variable in `run.sh` or `docker-compose.yml` to shift all ports across profiles

**Examples:**
```
# Default ports (no flags)
./run.sh dev core        → backend: 8001, frontend: 3001
./run.sh qa core         → backend: 8002, frontend: 3002
./run.sh prod core       → backend: 8000 (internal), frontend: 3000 (proxy)

# Custom base port (--base-port flag)
./run.sh dev core --base-port 9000  → backend: 9001, frontend: 3001
./run.sh qa core --base-port 9000 → backend: 9002, frontend: 3002
./run.sh prod core --base-port 9000 → backend: 9000 (internal), frontend: 3000

# Custom base + frontend port
./run.sh dev core --base-port 9000 --frontend-port 3003 → backend: 9001, frontend: 3003
```
---

## 🔄 Migration Path

### **From dev → qa → prod**

1. **Development (`dev`)**:
   - Mount source code
   - Auto-reload enabled
   - SQLite for quick iterations
   - Fast feedback loop

2. **QA (`qa`)**:
   - Build artifacts (`docker compose build`)
   - No source mounts (reproducible)
   - PostgreSQL for stability
   - Black-box testing framework

3. **Production (`prod`)**:
   - Self-contained image (no mounts)
   - PostgreSQL optimized for production
   - Health checks, scaling considerations
   - Explicit agent deployment

**Migration commands:**
```bash
# Build and test QA from dev state
docker compose -f docker-compose.dev.yml build
docker compose -f docker-compose.qa.yml up --build

# Promote to production
# (Artifacts from QA become the basis for prod image)
```

---

## 🎯 Key Benefits

| **Benefit** | **How It's Achieved** |
|-----------|---------------------|
| **Simultaneous environments** | Different container name prefixes (`sc-oam-dev-`, `sc-oam-qa-`) |
| **No port conflicts** | Each profile can use same ports on separate networks, or different ports |
| **Edit on the fly (dev only)** | Mount points + `--reload` only in dev profile |
| **Reproducible QA** | No mounts, built artifacts, PostgreSQL |
| **Production readiness** | Self-contained, no host dependencies |
| **Agent distributed deployment** | `OAM_AGENT`, `OAM_ROLE` env vars coordinate agents |
| **Unified entry point** | `run.sh` selects right compose files automatically |
| **Frontend-backend control** | In-app API endpoints for start/stop/restart |

---

## 📋 Agent/Profile Matrix Checklist

### **Deployment Readiness Checklist**

| **Check Item** | **dev** | **qa** | **prod** | **Status** |
|---------------|---------|--------|----------|-----------|
| **Container name prefix** | `sc-oam-dev-` | `sc-oam-qa-` | `sc-oam-prod-` | ✅ |
| **Source code mounts** | `./:/app:ro` | ❌ None | ❌ None | ✅ |
| **Database type** | SQLite (host) | PostgreSQL | PostgreSQL (internal) | ✅ |
| **Auto-reload** | ✅ Yes | ❌ No | ❌ No | ✅ |
| **Port mappings** | 8000/3000 | 8001/3001 | Internal only | ✅ |
| **Health checks** | Basic | Basic | Comprehensive | ✅ |
| **Agent env vars** | `OAM_AGENT=core` | `OAM_AGENT=core` | `OAM_AGENT=core` | ✅ |
| **Entry point script** | `dev_entrypoint.sh` | `prod_entrypoint.sh` | `prod_entrypoint.sh` | ✅ |
| **Build required** | `docker compose build` | `docker compose build` | Image already built | ✅ |

### **Agent Compatibility Matrix**

| **Agent** | **dev** | **qa** | **prod** | **Notes** |
|----------|---------|--------|----------|-----------|
| **core** | ✅ Full support | ✅ Full support | ✅ Full support | Primary OAMv2 backend |
| **gameagnt** | ✅ With cooldown | ⚠️ Optional | ❌ Not typical | Extraction pipeline |
| **web** | ✅ Vite HMR | ⚠️ Nginx built | ⚠️ Static hosting | Frontend UI |

### **Profile Transition Checklist**

**From dev → qa:**
- [ ] Build frontend: `cd web && npm run build`
- [ ] Verify PostgreSQL is running with `sc_oam_qa` database
- [ ] Run QA: `./run.sh qa core`
- [ ] Test black-box scenarios against built artifacts
- [ ] Confirm no source code leaks into QA environment

**From qa → prod:**
- [ ] Promote QA artifacts to production image
- [ ] Migrate PostgreSQL data: `sc_oam_qa` → `sc_oam_prod`
- [ ] Move environment variables to Docker secrets
- [ ] Remove development-specific flags (--reload, volume mounts)
- [ ] Test production deployment: `./run.sh prod core`

---

## 🌟 Future Expansion Notes

### **Additional Agent Types (Planned)**

The following agent types are identified for future expansion:

| **Agent Type** | **Role** | **Planned Features** | **Priority** |
|---------------|---------|----------------------|--------------|
| **monitor** | Status monitoring | Environment health checks, resource monitoring, alerting | Low |
| **crypto** | Cryptocurrency tracking | Price tracking, wallet integration, market analysis | Medium |
| **supply** | Supply chain | Inventory tracking, shipment monitoring, logistics | Medium |
| **analytics** | Data analytics | Usage patterns, reporting, dashboards | Low |

### **Profile Extensions (Planned)**

Additional profile configurations may be added:

| **Profile** | **Purpose** | **When Used** |
|------------|-------------|---------------|
| **staging** | Pre-production validation | Final validation before prod deployment |
| **debug** | Enhanced debugging | Debugging complex issues |
| **multi-tenant** | Multi-organization support | SaaS deployments with separate data |

### **Roadmap Items**

1. **Add `staging` profile** - Bridge between QA and Production
2. **Expand agent types** - Add `monitor`, `crypto`, `supply` agents
3. **Kubernetes manifests** - Deploy beyond Docker Compose
4. **CI/CD integration** - Automated build/test/deploy pipelines
5. **Observability stack** - Prometheus, Grafana integration for monitoring

### **Version History**

| **Version** | **Date** | **Changes** |
|------------|----------|-------------|
| **0.1.0** | 2026-11-16 | Initial release with dev/qa/prod profiles, core/gameagnt/web agents, container naming convention for simultaneous environments |
| **0.1.1** | 2026-11-24 | Agent Template + Autodiscovery: OAMBaseAgent class, agent registration API (/api/agents/*), Settings → Agents tab, monitoring agent example |
| **0.1.2** | 2026-11-24 | Network broadcast autodiscovery: UDP broadcast on port 37020, "Hello, I am a {agent_type} Agent" greeting, Game Agent with extraction pipeline |
| **0.1.3** | 2026-11-27 | Reference DB UI + PostgreSQL Multi-Tenancy: Control Menu layout (Replace Catalogue+Filter Sidebar), per-agent DB roles/schemas (agent_<guid-suffix>), PostgreSQL-backed agent_configs/extraction_jobs tables, pause_at_transition config, extraction progress tracking (0-100% + current_phase), real-time progress bar in UI, backend logging (uvicorn info level + HTTP middleware), Docker health check fixes |

---

*Document generated for sc-oam-app v0.1.0 deployment architecture*
*Last updated: $(date +%Y-%m-%d)*

## 🛠️ Next Steps

1. **Create compose files** (dev, qa, prod, agent-specific)
2. **Create entrypoint scripts** (dev, game, prod)
3. **Update `app.py`** with agent detection
4. **Add control endpoints** (`api/routes/control.py`)
5. **Update `run.sh`** with profile/agent selection
6. **Test simultaneous dev + qa** deployment
7. **Document agent-specific configurations**

---

## 📄 Related Documents

- [Aspirations Tracker](docs/aspirations/aspirations-tracker.md) - Feature aspirations
- [Test Plan](docs/project/testing/test-plan.md) - Testing methodology
- [QA Release Package](docs/release/qa-release-package.md) - QA workflows
- [Glossary](docs/glossary/overview.md) - Terminology

---

*Document generated for sc-oam-app v0.1.0 deployment architecture*
## 📊 Port Scheme & Configuration

The port scheme uses a **base-port pattern** controlled via environment variables exported by `run.sh`. This provides maximum flexibility - change one variable and all ports shift together.

### **Environment Variables** (exported by `run.sh`)

| **Variable** | **Default** | **Description** |
|-------------|------------|-----------------|
| `SERVICE_BASE_PORT` | `8000` | Base port for API backend; profile offsets applied below |
| `SERVICE_FRONTEND_PORT` | `3000` | Base port for frontend UI; profile offsets applied below |

### **Profile Port Offsets** (applied by `run.sh` + compose files)

| **Profile** | **SERVICE_BASE_PORT** | **SERVICE_FRONTEND_PORT** | **Effective Ports** |
|------------|----------------------|--------------------------|---------------------|
| **dev** | 8001 (8000 + 1) | 3001 (3000 + 1) | Backend: 8001, Frontend: 3001 |
| **qa** | 8002 (8000 + 2) | 3002 (3000 + 2) | Backend: 8002, Frontend: 3002 |
| **prod** | 8000 (8000 + 0) | 3000 (3000 + 0) | Backend: 8000 (internal), Frontend: 3000 (via proxy) |

### **Custom Port Overrides** (via `run.sh` flags)

```
# Use custom base port and frontend port
./run.sh dev core --base-port 9000 --frontend-port 3003
# → dev backend: 9001, dev frontend: 3003

./run.sh qa core --base-port 9000
# → qa backend: 9002, qa frontend: 3002 (frontend uses default)

./run.sh prod core --base-port 9000 --frontend-port 3003
# → prod backend: 9000 (internal), prod frontend: 3003
```

### **Port Summary Table**

| **Aspect** | **dev** | **qa** | **prod** |
|-----------|---------|--------|----------|
| **SERVICE_BASE_PORT** | 8001 (default) | 8002 (default) | 8000 (default) |
| **SERVICE_FRONTEND_PORT** | 3001 (default) | 3002 (default) | 3000 (default) |
| **Override via run.sh** | `--base-port N --frontend-port M` | `--base-port N --frontend-port M` | `--base-port N --frontend-port M` |
| **Custom example** | `./run.sh dev core --base-port 9000 --frontend-port 3003` | `./run.sh qa core --base-port 9000` | `./run.sh prod core --base-port 9000` |

### **How It Works**

1. `run.sh` exports `SERVICE_BASE_PORT` and `SERVICE_FRONTEND_PORT` as environment variables
2. Each profile's `docker-compose.yml` references these vars: `${SERVICE_BASE_PORT}` and `${SERVICE_FRONTEND_PORT}`
3. No arithmetic in compose files - the offsets are applied by `run.sh` setting the correct default values
4. Users can override defaults with `--base-port` and `--frontend-port` flags
5. All profiles shift together - changing `BASE_PORT` from 8000 to 9000 changes dev to 9001, qa to 9002, prod to 9000

### **Running Modes**

```
# Default ports (no flags)
./run.sh dev core       → backend: 8001, frontend: 3001
./run.sh qa core        → backend: 8002, frontend: 3002
./run.sh prod core      → backend: 8000 (internal), frontend: 3000

# Custom ports
./run.sh dev core --base-port 9000  → backend: 9001, frontend: 3001 (frontend default)
./run.sh dev core --base-port 9000 --frontend-port 3003  → backend: 9001, frontend: 3003
./run.sh qa core --base-port 9000  → backend: 9002, frontend: 3002 (frontend default)
./run.sh prod core --base-port 9000  → backend: 9000 (internal), frontend: 3000 (default)
```

## 📊 Port Scheme & Configuration

The port scheme uses a **base-port pattern** controlled via environment variables exported by `run.sh`. This provides maximum flexibility - change one variable and all ports shift together.

### **Environment Variables** (exported by `run.sh`)

| **Variable** | **Default** | **Description** |
|-------------|------------|-----------------|
| `SERVICE_BASE_PORT` | `8000` | Base port for API backend; profile offsets applied below |
| `SERVICE_FRONTEND_PORT` | `3000` | Base port for frontend UI; profile offsets applied below |

### **Profile Port Offsets** (applied by `run.sh` + compose files)

| **Profile** | **SERVICE_BASE_PORT** | **SERVICE_FRONTEND_PORT** | **Effective Ports** |
|------------|----------------------|--------------------------|---------------------|
| **dev** | 8001 (8000 + 1) | 3001 (3000 + 1) | Backend: 8001, Frontend: 3001 |
| **qa** | 8002 (8000 + 2) | 3002 (3000 + 2) | Backend: 8002, Frontend: 3002 |
| **prod** | 8000 (8000 + 0) | 3000 (3000 + 0) | Backend: 8000 (internal), Frontend: 3000 (via proxy) |

### **Custom Port Overrides** (via `run.sh` flags)

```bash
# Use custom base port and frontend port
./run.sh dev core --base-port 9000 --frontend-port 3003
# → dev backend: 9001, dev frontend: 3003

./run.sh qa core --base-port 9000
# → qa backend: 9002, qa frontend: 3002 (frontend uses default)

./run.sh prod core --base-port 9000 --frontend-port 3003
# → prod backend: 9000 (internal), prod frontend: 3003
```

### **Port Summary Table**

| **Aspect** | **dev** | **qa** | **prod** |
|-----------|---------|--------|----------|
| **SERVICE_BASE_PORT** | 8001 (default) | 8002 (default) | 8000 (default) |
| **SERVICE_FRONTEND_PORT** | 3001 (default) | 3002 (default) | 3000 (default) |
| **Override via run.sh** | `--base-port N --frontend-port M` | `--base-port N --frontend-port M` | `--base-port N --frontend-port M` |
| **Custom example** | `./run.sh dev core --base-port 9000 --frontend-port 3003` | `./run.sh qa core --base-port 9000` | `./run.sh prod core --base-port 9000` |

### **How It Works**

1. `run.sh` exports `SERVICE_BASE_PORT` and `SERVICE_FRONTEND_PORT` as environment variables
2. Each profile's `docker-compose.yml` references these vars: `${SERVICE_BASE_PORT}` and `${SERVICE_FRONTEND_PORT}`
3. No arithmetic in compose files - the offsets are applied by `run.sh` setting the correct default values
4. Users can override defaults with `--base-port` and `--frontend-port` flags
5. All profiles shift together - changing `BASE_PORT` from 8000 to 9000 changes dev to 9001, qa to 9002, prod to 9000

### **Running Modes**

```bash
# Default ports (no flags)
./run.sh dev core       → backend: 8001, frontend: 3001
./run.sh qa core        → backend: 8002, frontend: 3002
./run.sh prod core      → backend: 8000 (internal), frontend: 3000

# Custom ports
./run.sh dev core --base-port 9000  → backend: 9001, frontend: 3001 (frontend default)
./run.sh dev core --base-port 9000 --frontend-port 3003  → backend: 9001, frontend: 3003
./run.sh qa core --base-port 9000  → backend: 9002, frontend: 3002 (frontend default)
./run.sh prod core --base-port 9000  → backend: 9000 (internal), frontend: 3000 (default)
```

### **docker-compose.agent.game.yml Fix** (November 2026)

**Issue:** The original compose file contained a broken YAML anchor (`<<: *common-env`) that prevented `docker compose up` from executing. This was a Docker Compose version compatibility issue where environment variables were mixed between list and dict formats.

**Fix Applied** (3 changes):

1. **Added `build:` section** referencing `Dockerfile.agent` (enables `docker compose up --build`):
   ```yaml
   build:
     context: .
     dockerfile: Dockerfile.agent
   ```

2. **Changed environment from `<<: *common-env` YAML anchor to clean dictionary format**:
   ```yaml
   environment:
     OAM_AGENT: gameagnt
     OAM_ROLE: extraction
     DEPLOY_ENV: ${DEPLOY_ENV:-dev}
     DATABASE_URL: "sqlite:////host_db/database.db"
     PIPELINE_COOLDOWN: "3600"
     GAME_ENV: "production"
     GAME_ROOT_PATH: "${GAME_ROOT_PATH}"
   ```

3. **Fixed `depends_on` condition** from `service_healthy` to `service_started`:
   ```yaml
   depends_on:
     backend:
       condition: service_started  # ✅ Waits for backend to start
   ```

**Verification:** The fixed compose file loads successfully and `docker compose up -d --build` deploys all services (backend, db, extraction-agent, frontend). The `--game-data PATH` argument flow works end-to-end:

```bash
$ ./run.sh qa gameagnt --game-data "/path/to/SC/install"
# ✅ GAME_ROOT_PATH set → Agent scans path for SC environments
# ✅ Builds registered with backend → Version resolution LIVE≥13165946→4.10.3
```

**Files Modified:** `docker-compose.agent.game.yml`

Additional profile configurations may be added:

| **Profile** | **Purpose** | **When Used** |
|------------|-------------|---------------|
| **staging** | Pre-production validation | Final validation before prod deployment |
| **debug** | Enhanced debugging | Debugging complex issues |

Roadmap Items
