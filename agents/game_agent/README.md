# OAM Game Agent — Extraction Agent

Standalone Game Agent that discovers the local Star Citizen installation,
registers with the Core OAMv2 backend via autodiscovery, and runs the
extraction pipeline on discovered game data.

## What It Does

1. **Discovers local Star Citizen installation** — Uses `GAME_ROOT_PATH` env var
   or auto-scans common SC install locations (via `core_lib.game_root`)
2. **Registers with Core backend** — Sends `POST /api/agents/register` on startup
3. **Sends heartbeats** — Periodic `PUT /api/agents/{id}/heartbeat` (every 15s)
4. **Reports discovered environments** — LIVE, PTU, etc. appear as capabilities
5. **Runs extraction pipeline** — 1-hour cooldown between extraction cycles
6. **Accepts Core configuration** — Core can set `extraction_cooldown` via agent config

## Directory Layout

```
agents/game_agent/
├── README.md                      # This file
├── agent_entrypoint.sh            # Common container entrypoint (from template)
├── game_agent.py                  # Game Agent implementation (extends OAMBaseAgent)
└── requirements.txt               # Python dependencies
```

## Prerequisites

- Star Citizen game client installed on this host (for extraction)
- Core OAMv2 backend running (for agent registration)
- Docker Compose (for containerized deployment)

## Extraction Pipeline

The Game Agent runs an extraction pipeline that **mirrors the Star Citizen game client process**:

### Pipeline Steps

| Step | Description |
|------|-------------|
| ① **Discover .p4k archives** | Scan each game environment (LIVE, PTU, etc.) recursively for `.p4k` archive files |
| ② **Enforce cooldown** | Game client enforces a post-update cooldown (default: 1 hour / 3600s). Extraction only runs after this cooldown has elapsed |
| ③ **Parse archives** | Each `.p4k` archive is parsed via `api/services/extraction.py` — validates magic bytes, reads chunk headers, extracts categorized records |
| ④ **Categorize data** | Extracted records are categorized: ships, inventory, blueprints, unknown |
| ⑤ **Deduplicate** | Records are deduplicated across multiple archives by `(name, category)` key |
| ⑥ **Create reference databases** | Separate SQLite databases are created per category per environment |
| ⑦ **Report results** | Extraction results are saved to `~/.config/sc-oam-app/agents/{agent_id}-extraction-results.json` for Core backend to query |

### Game Client Behavior Mirrored

The extraction pipeline is designed to match how the Star Citizen game client handles data:

- **Post-update cooldown**: After game patches update `.p4k` archives, the agent waits for the cooldown period before extracting — this ensures the game client has finished writing files
- **Change detection**: The agent tracks `.p4k` file modification times; if archives change between cycles, extraction is triggered
- **Environment isolation**: Each game environment (LIVE, PTU) is extracted separately into its own reference database

### Configuration

| Setting | Default | Configurable By |
|---------|---------|-----------------|
| Extraction cooldown | 3600s (1 hour) | Core backend via agent config |
| Heartbeat interval | 15s | `OAM_HEARTBEAT_INTERVAL` env var |
| Output directory | `~/.config/sc-oam-app/extraction/databases/` | Fixed |

### Core Configuration

The Core backend can configure the extraction cooldown via:

```json
POST /api/agents/{agent_id}/config
{
  "extraction_cooldown": 7200
}
```

Configuration is persisted to:
```
~/.config/sc-oam-app/agents/{agent_id}-core-config.json
```

### Extraction Results

Results are saved to:
```
~/.config/sc-oam-app/agents/{agent_id}-extraction-results.json
```

Example output:
```json
{
  "environments": {
    "LIVE": {
      "status": "success",
      "p4k_files_scanned": 42,
      "records_extracted": {
        "ships": 150,
        "inventory": 2300,
        "blueprints": 89,
        "unknown": 5
      },
      "databases_created": {
        "LIVE_ships": "/home/user/.config/sc-oam-app/extraction/databases/reference_LIVE_ships.db",
        "LIVE_inventory": "/home/user/.config/sc-oam-app/extraction/databases/reference_LIVE_inventory.db",
        "LIVE_blueprints": "/home/user/.config/sc-oam-app/extraction/databases/reference_LIVE_blueprints.db"
      }
    }
  },
  "total_p4k_files": 42,
  "total_records": {"ships": 150, "inventory": 2300, "blueprints": 89, "unknown": 5},
  "databases_created": {...},
  "extraction_timestamp": 1795508350.7991867
}
```

## Quick Start

### Option 1: With run.sh (recommended)

```bash
# Start Core backend first
./run.sh dev core

# Start Game Agent (development)
./run.sh dev gameagnt

# Or QA
./run.sh qa gameagnt
```

### Option 2: Standalone docker compose

```bash
# Build the agent image
docker build -f Dockerfile.agent -t sc-oam-app-agent:latest .

# Run on the QA network
docker compose -f docker-compose.yml -f docker-compose.qa.yml \
  -f docker-compose.agent.game_agent.yml up -d

# Set GAME_ROOT_PATH to your SC install
GAME_ROOT_PATH="/path/to/StarCitizen/LIVE" \
docker compose -f docker-compose.yml -f docker-compose.qa.yml \
  -f docker-compose.agent.game_agent.yml up -d
```

### Option 3: Run directly (no Docker)

```bash
cd agents/game_agent
pip install -r requirements.txt
GAME_ROOT_PATH="/path/to/StarCitizen/LIVE" \
OAM_AGENT=gameagnt \
OAM_ROLE=extraction \
DEPLOY_ENV=dev \
OAM_CORE_BACKEND_URL=http://localhost:8000/api \
python game_agent.py
```

## Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OAM_AGENT` | Agent type | `gameagnt` |
| `OAM_ROLE` | Agent role | `extraction` |
| `DEPLOY_ENV` | dev \| qa \| prod | `dev` |
| `OAM_AGENT_ID` | Unique agent identifier | Auto-generated |
| `OAM_AGENT_HOST` | Hostname/IP where agent runs | Auto-detected |
| `OAM_AGENT_PORT` | Port agent listens on | `8000` |
| `OAM_CORE_BACKEND_URL` | Core backend base URL | `http://backend:8000/api` |
| `OAM_HEARTBEAT_INTERVAL` | Seconds between heartbeats | `15` |
| `GAME_ROOT_PATH` | Path to Star Citizen install | Auto-detected |

## How Autodiscovery Works

1. Game Agent starts → `OAMBaseAgent.start()` creates a UDP broadcast socket
2. Agent broadcasts `"Hello, I am a gameagnt Agent"` on UDP port `37020`
   every 5 seconds, along with its structured identity (agent_id, host, port,
   capabilities, etc.)
3. Core backend listens on port `37020`, hears the greeting, and registers
   the agent from the broadcast payload — no hardcoded Core IP needed
4. Agent sends periodic heartbeats via `PUT /api/agents/{id}/heartbeat`
   (to the discovered Core URL, or `OAM_CORE_BACKEND_URL` as fallback)
5. Frontend Settings → Agents tab shows the discovered agent
6. Settings → Core Agent → Network Services can add it as a tracked service

### What You Don't Need to Do

Because `OAMBaseAgent` handles broadcasting automatically, you **do not need**
to:
- Hardcode Core's IP address or URL in your agent code
- Call any registration function manually
- Write broadcast logic in your `run()` method

Just subclass `OAMBaseAgent`, implement `run()`, and the broadcast happens
automatically. Core hears `"Hello, I am a gameagnt Agent"` and knows a Game
Agent is on the network.

## Game Discovery

On startup and every 30s, the agent:
1. Checks `GAME_ROOT_PATH` env var
2. Falls back to `core_lib.detect_game_root()` (auto-scans common locations)
3. Calls `core_lib.discover_game_environments()` to find LIVE, PTU, etc.
4. Reports each environment as a capability: `game-env:LIVE`, `game-env:PTU`

## Core Configuration

The Core backend can configure this agent via agent config endpoints.
Configuration is persisted to:
```
~/.config/sc-oam-app/agents/{agent_id}-core-config.json
```

## Verifying It Works

```bash
# Check agent is registered
curl -s http://localhost:8000/api/agents/list | python3 -m json.tool

# Check specific agent
curl -s http://localhost:8000/api/agents/{agent_id} | python3 -m json.tool

# Check discovery endpoint
curl -s http://localhost:8000/api/agents/discover | python3 -m json.tool
```

Look for your agent with `agent_type: gameagnt` and `capabilities`
containing `game-env:LIVE` or similar.

## Related Files

- `core_lib/oam_agent_base.py` — Base agent class (registration, heartbeats, etc.)
- `core_lib/game_root.py` — Game installation detection
- `api/services/extraction.py` — Extraction pipeline (p4k parsing, database creation)
- `templates/agent/README.md` — General agent template guide
- `docker-compose.agent.game_agent.yml` — Docker Compose service definition

