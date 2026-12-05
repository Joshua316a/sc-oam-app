# PostgreSQL Access Management

**Version:** 1.0  
**Date:** 2026-12-01  
**Project:** sc-oam-app  
**Status:** Complete  

---

## Overview

The sc-oam-app extraction pipeline requires Game Agents to connect directly to PostgreSQL for high-performance data ingestion (millions of rows per build). Game Agents can be deployed on any host on the LAN, so PostgreSQL must be accessible from remote hosts.

This document describes how PostgreSQL access is configured and managed, including the two access modes:

| Mode | Description | Use Case |
|------|-------------|----------|
| **Standard (Default)** | Any device on the LAN subnet can connect | Simple trusted LAN |
| **Advanced** | Only specific IP addresses can connect | Higher security, known Game Agent IPs |

Both modes support **runtime configuration** — add/remove IP addresses without restarting PostgreSQL.

---

## Architecture

```
┌─────────────────┐      ┌─────────────────┐      ┌─────────────────┐
│   Game Agent 1  │      │   Game Agent 2  │      │   Game Agent 3  │
│   192.168.1.10  │      │   192.168.1.11  │      │   192.168.1.12  │
└─────────┬───────┘      └─────────┬───────┘      └─────────┬───────┘
          │                        │                        │
          └───────────┬────────────┴────────────┬──────────┘
                      │                         │
                      ▼                         ▼
              ┌─────────────────────────────────────────┐
              │           PostgreSQL                    │
              │       192.168.1.50:5432                 │
              │   (pg_hba.conf controls access)         │
              └─────────────────────────────────────────┘
                      │
                      │ Backend API (port 8000)         │
                      │ manages IP allowlist            │
                      └──────────────────────────────→ Backend Container
                                                       (no DB connection needed)
```

### Key Design Decisions

| Component | Decision | Rationale |
|-----------|----------|-----------|
| **PostgreSQL access** | Direct TCP from Game Agents | Avoids proxy overhead for large data extraction |
| **Access control** | `pg_hba.conf` + SSL | Simple, effective, no application-layer overhead |
| **IP management** | Runtime API endpoints | Add/remove IPs without restarting PostgreSQL |
| **Config persistence** | `/etc/sc-oam/db-access.conf` | Survives container restarts |
| **Firewall** | LAN subnet to port 5432 only | Blocks WAN/internet access |

---

## Cross-Platform Game Agent Support

Game Agents can run on **Linux**, **macOS**, or **Windows** hosts. Each platform has different considerations for connecting to PostgreSQL and running the extraction pipeline.

### 1. Cross-Platform Connection Details

| Platform | Machine-ID Source | Game Data Path | PostgreSQL Connection | Notes |
|----------|-------------------|----------------|----------------------|-------|
| **Linux** | `/etc/machine-id` | `~/games/Star Citizen/LIVE/Data.p4k` | `postgresql+psycopg2://...@192.168.1.50:5432/...` | Native Docker support |
| **macOS** | `~/Library/Application Support/sc-oam-app/machine-id` | `~/Library/Application Support/Star Citizen/LIVE/Data.p4k` | `postgresql+psycopg2://...@192.168.1.50:5432/...` | Docker Desktop VM |
| **Windows** | `C:\Users\<user>\.config\sc-oam-app\machine-id` | `C:\Program Files\Roberts Space Industries\StarCitizen\LIVE\Data.p4k` | `postgresql+psycopg2://...@192.168.1.50:5432/...` | Docker Desktop WSL2 |

### Machine-ID Stability

The `agent_id` is derived from UUID5 using the machine-id as the namespace input. To ensure the agent_id is **stable across container restarts and reboots**:

- **Linux**: `/etc/machine-id` is persistent across reboots
- **macOS**: No standard `/etc/machine-id`; the agent creates and persists `~/.config/sc-oam-app/machine-id` on first run
- **Windows**: No standard machine-id file; the agent creates and persists `%USERPROFILE%\.config\sc-oam-app\machine-id` on first run

**Important**: The `machine-id` file must be persisted across container restarts. If using Docker Desktop on macOS/Windows, mount `~/.config/sc-oam-app/machine-id` into the container so the agent_id doesn't change on restart.

### 2. File Path Differences

Star Citizen data paths differ by operating system:

| Platform | Data Path Pattern |
|----------|-------------------|
| **Linux** | `/home/<user>/.local/share/Star Citizen/LIVE/Data.p4k` or `/mnt/games/Star Citizen/LIVE/Data.p4k` |
| **macOS** | `~/Library/Application Support/Star Citizen/LIVE/Data.p4k` |
| **Windows** | `C:\Program Files\Roberts Space Industries\StarCitizen\LIVE\Data.p4k` |

The `GAME_ROOT_PATH` environment variable must point to the directory containing `Data.p4k`:
- Linux: `GAME_ROOT_PATH=/home/user/games/Star Citizen/LIVE`
- macOS: `GAME_ROOT_PATH=~/Library/Application Support/Star Citizen/LIVE`
- Windows: `GAME_ROOT_PATH=C:\Program Files\Roberts Space Industries\StarCitizen\LIVE`

### 3. File Path Separators

File paths extracted from Star Citizen `.p4k` archives use forward slashes (`/`) internally regardless of OS:
```
Data/Objects/space/3d/asteroid/round_rough_01/02300_01/round_rough_01_02300_01_mat_1001_ddna.dds.6
```

This is consistent across all platforms because the P4K archive format uses forward slashes internally.

### 4. Docker Desktop Considerations

When running the Game Agent in Docker Desktop on macOS or Windows:

- **Docker Desktop runs in a Linux VM** - file paths inside the container are Linux-style
- **Host file mounts** work but paths are translated by Docker Desktop
- **PostgreSQL access**: The Game Agent container connects to PostgreSQL on the host machine's LAN IP (`192.168.1.50`), not `localhost`
- **Machine-id persistence**: Mount `~/.config/sc-oam-app/machine-id` into the container so agent_id persists across container restarts

### 5. Example Game Agent Deployment by Platform

#### Linux (Native or Docker)
```bash
docker run -d \
  --name sc-oam-app-qa-gameagent \
  --network oam-shared \
  -e OAM_AGENT=gameagnt \
  -e OAM_ROLE=extraction \
  -e DEPLOY_ENV=qa \
  -e OAM_CORE_BACKEND_URL=http://backend:8000/api \
  -e GAME_ROOT_PATH=/game/data \
  -e DATABASE_URL="postgresql+psycopg2://oam_user:password@192.168.1.50:5432/sc_oam_qa?sslmode=require" \
  -e PYTHONUNBUFFERED=1 \
  -e AGENT_MODULE=game_agent \
  -e AGENT_CLASS=GameAgent \
  -v /Users/colin/Development/sc-oam-app/agents/game_agent/game_agent.py:/app/game_agent.py:ro \
  -v /Users/colin/Development/sc-oam-app/core:/app/core:ro \
  -v /Users/colin/Downloads/GameData:/game/data:ro \
  -v ~/.config/sc-oam-app/machine-id:/etc/machine-id:ro \
  sc-oam-app-qa-game-agent:latest
```

#### macOS (Docker Desktop)
```bash
docker run -d \
  --name sc-oam-app-qa-gameagent \
  --network oam-shared \
  -e OAM_AGENT=gameagnt \
  -e OAM_ROLE=extraction \
  -e DEPLOY_ENV=qa \
  -e OAM_CORE_BACKEND_URL=http://backend:8000/api \
  -e GAME_ROOT_PATH=/game/data \
  -e DATABASE_URL="postgresql+psycopg2://oam_user:password@192.168.1.50:5432/sc_oam_qa?sslmode=require" \
  -e PYTHONUNBUFFERED=1 \
  -e AGENT_MODULE=game_agent \
  -e AGENT_CLASS=GameAgent \
  -v /Users/colin/Development/sc-oam-app/agents/game_agent/game_agent.py:/app/game_agent.py:ro \
  -v /Users/colin/Development/sc-oam-app/core:/app/core:ro \
  -v /Users/colin/Downloads/Star\ Citizen/LIVE:/game/data:ro \
  -v ~/.config/sc-oam-app/machine-id:/etc/machine-id:ro \
  sc-oam-app-qa-game-agent:latest
```

#### Windows (Docker Desktop)
```powershell
docker run -d `
  --name sc-oam-app-qa-gameagent `
  --network oam-shared `
  -e OAM_AGENT=gameagnt `
  -e OAM_ROLE=extraction `
  -e DEPLOY_ENV=qa `
  -e OAM_CORE_BACKEND_URL=http://backend:8000/api `
  -e GAME_ROOT_PATH="C:\game\data" `
  -e DATABASE_URL="postgresql+psycopg2://oam_user:password@192.168.1.50:5432/sc_oam_qa?sslmode=require" `
  -e PYTHONUNBUFFERED=1 `
  -e AGENT_MODULE=game_agent `
  -e AGENT_CLASS=GameAgent `
  -v C:\Users\%USERNAME%\Development\sc-oam-app\agents\game_agent\game_agent.py:/app/game_agent.py:ro `
  -v C:\Users\%USERNAME%\Development\sc-oam-app\core:/app/core:ro `
  -v C:\Users\%USERNAME%\Downloads\Star Citizen\LIVE:/game/data:ro `
  -v C:\Users\%USERNAME%\.config\sc-oam-app\machine-id:/etc/machine-id:ro `
  sc-oam-app-qa-game-agent:latest
```

---


```yaml
services:
  db:
    image: postgres:15-alpine
    ports:
      - "192.168.1.50:5432:5432"   # Bind to specific LAN IP only
    environment:
      POSTGRES_DB: sc_oam_qa
      POSTGRES_USER: oam_user
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:-changeme}
      DATABASE_URL: postgresql+psycopg2://oam_user:${POSTGRES_PASSWORD:-changeme}@192.168.1.50:5432/sc_oam_qa?sslmode=require
      DB_ACCESS_MODE: ${DB_ACCESS_MODE:-lan}     # lan | advanced
      DB_ALLOWED_IPS: ${DB_ALLOWED_IPS:-}        # comma-separated IPs for advanced mode
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./init-db.sh:/docker-entrypoint-initdb.d/01-init-db.sh:ro
      - ./server.crt:/etc/ssl/certs/server.crt:ro
      - ./server.key:/etc/ssl/certs/server.key:ro
    command: >
      sh -c "
        /docker-entrypoint-initdb.d/01-init-db.sh &&
        postgres
        -c listen_addresses='0.0.0.0'
        -c ssl=on
        -c ssl_cert_file='/etc/ssl/certs/server.crt'
        -c ssl_key_file='/etc/ssl/certs/server.key'
        -c ssl_min_protocol_version='TLSv1.2'
      "
```

---

## 4. Init Script: `/docker-entrypoint-initdb.d/01-init-db.sh`

This script runs at container startup and generates `pg_hba.conf` from environment variables or a persisted config file.

```bash
#!/bin/bash
set -e

CONFIG_FILE="/etc/sc-oam/db-access.conf"
PG_HBA_CONF="/etc/postgresql/pg_hba.conf"

# Read config or use defaults
DB_ACCESS_MODE="${DB_ACCESS_MODE:-lan}"
DB_ALLOWED_IPS="${DB_ALLOWED_IPS:-}"

# Override from config file if it exists
if [ -f "$CONFIG_FILE" ]; then
    . "$CONFIG_FILE"
fi

echo "=== Generating pg_hba.conf ==="
echo "Mode: $DB_ACCESS_MODE"
echo "Allowed IPs: ${DB_ALLOWED_IPS:-none (LAN mode)}"

# Write pg_hba.conf
cat > "$PG_HBA_CONF" << EOF
# PostgreSQL Host-Based Authentication
# Auto-generated at container startup - DO NOT EDIT DIRECTLY
# Mode: ${DB_ACCESS_MODE}

# Local Docker network (Core backend)
host    sc_oam_qa       oam_user        172.18.0.0/16           md5

EOF

if [ "${DB_ACCESS_MODE}" = "advanced" ] && [ -n "${DB_ALLOWED_IPS}" ]; then
    echo "# Advanced mode - specific Game Agent IPs only" >> "$PG_HBA_CONF"
    IFS=',' read -ra IP_ARRAY <<< "${DB_ALLOWED_IPS}"
    for ip in "${IP_ARRAY[@]}"; do
        trimmed_ip=$(echo "$ip" | xargs)
        if [ -n "$trimmed_ip" ]; then
            echo "host    sc_oam_qa       oam_user        ${trimmed_ip}/32           md5" >> "$PG_HBA_CONF"
        fi
    done
else
    echo "# Standard mode - entire LAN subnet" >> "$PG_HBA_CONF"
    echo "host    sc_oam_qa       oam_user        192.168.1.0/24          md5" >> "$PG_HBA_CONF"
fi

echo "# Deny everything else" >> "$PG_HBA_CONF"
echo "host    all             all             0.0.0.0/0               reject" >> "$PG_HBA_CONF"

echo "=== pg_hba.conf ==="
cat "$PG_HBA_CONF"
echo "=== Done ==="
```

---

## 5. PostgreSQL Data Location

### Where PostgreSQL Data Lives

**PostgreSQL data files live on the host machine's Docker volume**, NOT on Game Agent hosts. Game Agents connect to PostgreSQL over TCP/IP - they never access PostgreSQL data files directly.

```
┌─────────────────┐      ┌─────────────────────────────────────────┐
│   Game Agent 1    │      │           PostgreSQL Server           │
│   Windows Host    │      │   Docker Container on Host Machine    │
│   192.168.1.10    │      │                                       │
│                   │      │   PostgreSQL Data Files:              │
│                   │      │   /var/lib/postgresql/data/           │
│                   │      │   (inside Docker container)           │
│                   │      │   OR on Docker volume                 │
│                   └──────┘                                       │
                      │                                           │
                      │ TCP/IP: 192.168.1.50:5432                 │
                      └───────────────────────────────────────────┘
```

### Key Points

| Aspect | Details |
|--------|---------|
| **PostgreSQL data location** | Docker volume or bind mount on the host machine (e.g., `/var/lib/postgresql/data/` inside the container) |
| **Game Agent connection** | TCP/IP to PostgreSQL server port 5432 |
| **Game Agent direct file access** | **Never** - Game Agents never read PostgreSQL data files directly |
| **Docker Desktop (Mac/Windows)** | PostgreSQL runs inside a Linux VM; Game Agent connects via `docker.host.internal` or host IP |
| **Docker Desktop (Linux)** | PostgreSQL runs natively; Game Agent connects via Docker bridge network IP |

### Connection String Example

All Game Agents connect using the same pattern, regardless of host OS:

```python
DATABASE_URL = "postgresql+psycopg2://oam_user:password@192.168.1.50:5432/sc_oam_qa?sslmode=require"
```

- **Host**: The Docker host's LAN IP (e.g., `192.168.1.50`)
- **Port**: `5432` (PostgreSQL default)
- **Database**: `sc_oam_qa`
- **Authentication**: `oam_user` / derived password
- **SSL**: Required (`sslmode=require`)

### Why Direct PostgreSQL Access?

Game Agents extract millions of rows from Star Citizen `.p4k` archives. Sending this data through the backend API as an intermediary would:

1. **Double the network I/O** - Game Agent → Backend → PostgreSQL
2. **Add latency** - Each row would pass through two network hops
3. **Create a bottleneck** - The backend would become a throughput bottleneck

Direct PostgreSQL access allows the Game Agent to stream extracted data directly into the database tables, maximizing throughput for large builds (1M+ records per extraction).

### Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `GET /api/database/config` | GET | Get current PostgreSQL access configuration |
| `POST /api/database/config` | POST | Set access mode and allowed IPs (persisted to disk) |
| `POST /api/database/reload` | POST | Signal PostgreSQL to reload `pg_hba.conf` |
| `POST /api/database/access-ips` | POST | Add a single IP to the allowed list |
| `DELETE /api/database/access-ips/{ip}` | DELETE | Remove a single IP from the allowed list |

### `api/routes/agents.py` — Implementation

```python
# ── Database Access Management ───────────────────────────────────────

import json
import subprocess
import os
from pathlib import Path

# Config file for persistence (survives container restarts)
DB_CONFIG_FILE = "/etc/sc-oam/db-access.conf"


def _read_db_config() -> dict:
    """Read current DB access config from file."""
    config = {
        "access_mode": "lan",
        "allowed_ips": [],
    }
    if os.path.exists(DB_CONFIG_FILE):
        try:
            with open(DB_CONFIG_FILE, "r") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("DB_ACCESS_MODE="):
                        config["access_mode"] = line.split("=", 1)[1]
                    elif line.startswith("DB_ALLOWED_IPS="):
                        ips_str = line.split("=", 1)[1]
                        config["allowed_ips"] = [ip.strip() for ip in ips_str.split(",") if ip.strip()]
        except Exception:
            pass
    return config


def _write_db_config(access_mode: str, allowed_ips: list) -> None:
    """Write DB access config to file for persistence."""
    os.makedirs(os.path.dirname(DB_CONFIG_FILE), exist_ok=True)
    with open(DB_CONFIG_FILE, "w") as f:
        f.write(f"DB_ACCESS_MODE={access_mode}\n")
        f.write(f"DB_ALLOWED_IPS={','.join(allowed_ips)}\n")


def _reload_postgresql() -> bool:
    """Signal PostgreSQL to reload pg_hba.conf."""
    try:
        result = subprocess.run(
            ["docker", "exec", "sc-oam-app-qa-core-db-1", "pg_ctl", "reload", "-D", "/var/lib/postgresql/data"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        return result.returncode == 0
    except Exception:
        return False


@router.get("/api/database/config")
async def get_db_access_config() -> Dict[str, Any]:
    """Get current DB access configuration."""
    config = _read_db_config()
    return {
        "access_mode": config["access_mode"],
        "allowed_ips": config["allowed_ips"],
        "lan_subnet": "192.168.1.0/24",
    }


@router.post("/api/database/config")
async def update_db_access_config(payload: Dict[str, Any]) -> Dict[str, Any]:
    """
    Update PostgreSQL access configuration at runtime.
    
    Payload:
    {
        "access_mode": "lan" | "advanced",
        "allowed_ips": ["192.168.1.10", "192.168.1.11"]  # only for advanced
    }
    """
    access_mode = payload.get("access_mode", "lan")
    allowed_ips = payload.get("allowed_ips", [])
    
    if access_mode not in ("lan", "advanced"):
        raise HTTPException(status_code=400, detail="access_mode must be 'lan' or 'advanced'")
    
    if access_mode == "advanced" and not allowed_ips:
        raise HTTPException(status_code=400, detail="allowed_ips required when access_mode is 'advanced'")
    
    # Validate IP format
    import ipaddress
    for ip in allowed_ips:
        try:
            ipaddress.ip_address(ip.strip())
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid IP address: {ip}")
    
    _write_db_config(access_mode, allowed_ips)
    
    return {
        "status": "ok",
        "access_mode": access_mode,
        "allowed_ips": allowed_ips,
        "message": "Configuration saved. Call POST /api/database/reload to apply.",
    }


@router.post("/api/database/reload")
async def reload_db_config() -> Dict[str, Any]:
    """Signal PostgreSQL to reload pg_hba.conf after config changes."""
    import subprocess
    try:
        result = subprocess.run(
            ["docker", "exec", "sc-oam-app-qa-core-db-1", "pg_ctl", "reload", "-D", "/var/lib/postgresql/data"],
            capture_output=True,
            text=True,
            timeout=15,
        )
        if result.returncode != 0:
            raise HTTPException(status_code=500, detail=f"Reload failed: {result.stderr}")
        return {"status": "ok", "message": "PostgreSQL configuration reloaded"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/database/access-ips")
async def add_allowed_ip(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Add a single IP to the allowed list (advanced mode only)."""
    ip = payload.get("ip", "").strip()
    if not ip:
        raise HTTPException(status_code=400, detail="ip is required")
    
    import ipaddress
    try:
        ipaddress.ip_address(ip)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid IP address: {ip}")
    
    config = _read_db_config()
    if config["access_mode"] != "advanced":
        raise HTTPException(status_code=400, detail="access_mode must be 'advanced' to add individual IPs")
    
    if ip in config["allowed_ips"]:
        return {"status": "ok", "message": f"IP {ip} already allowed", "allowed_ips": config["allowed_ips"]}
    
    config["allowed_ips"].append(ip)
    _write_db_config(config["access_mode"], config["allowed_ips"])
    
    return {
        "status": "ok",
        "message": f"IP {ip} added. Call POST /api/database/reload to apply.",
        "allowed_ips": config["allowed_ips"],
    }


@router.delete("/api/database/access-ips/{ip}")
async def remove_allowed_ip(ip: str) -> Dict[str, Any]:
    """Remove a single IP from the allowed list."""
    config = _read_db_config()
    
    if config["access_mode"] != "advanced":
        raise HTTPException(status_code=400, detail="access_mode must be 'advanced' to remove individual IPs")
    
    if ip not in config["allowed_ips"]:
        return {"status": "ok", "message": f"IP {ip} not in allowed list", "allowed_ips": config["allowed_ips"]}
    
    config["allowed_ips"].remove(ip)
    _write_db_config(config["access_mode"], config["allowed_ips"])
    
    return {
        "status": "ok",
        "message": f"IP {ip} removed. Call POST /api/database/reload to apply.",
        "allowed_ips": config["allowed_ips"],
    }
```

---

## 6. Game Agent — No Changes Needed

The Game Agent already reads `DATABASE_URL` from environment variables. No code changes needed.

### Environment Variable

```python
# agents/game_agent/game_agent.py
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://oam_user:password@192.168.1.50:5432/sc_oam_qa?sslmode=require"
)

engine = create_engine(DATABASE_URL, pool_size=5, max_overflow=10)
```

Each Game Agent connects with its own `DATABASE_URL` environment variable pointing to the PostgreSQL host IP.

### Docker Compose for Game Agent

```yaml
# docker-compose.agent.game.yml
services:
  game-agent:
    build:
      context: .
      dockerfile: Dockerfile.agent
    entrypoint: /app/agent_entrypoint.sh
    command: ""
    environment:
      - OAM_AGENT=gameagnt
      - OAM_ROLE=extraction
      - DEPLOY_ENV=qa
      - OAM_AGENT_HOST=game-agent
      - OAM_AGENT_PORT=8000
      - OAM_CORE_BACKEND_URL=http://backend:8000/api
      - OAM_HEARTBEAT_INTERVAL=15
      - GAME_ROOT_PATH=/game/data
      - DATABASE_URL=postgresql+psycopg2://oam_user:password@192.168.1.50:5432/sc_oam_qa?sslmode=require
    volumes:
      - ./agents/game_agent:/app:ro
      - ./core:/app/core:ro
      - ./path/to/game/data:/game/data:ro
```

---

## 7. Multi-Database Architecture

sc-oam-app supports multiple extracted databases from different Star Citizen builds/environments. All data is stored in shared PostgreSQL tables, with each row tagged by `database_tag` to identify which database it belongs to.

### Database Schema

| Table | `database_tag` Column | Description |
|-------|----------------------|-------------|
| `raw_entries` | `VARCHAR`, indexed | File metadata from `.p4k` archives |
| `parsed_content` | `VARCHAR`, indexed | Parsed XML/socpak content |
| `oam_records` | `VARCHAR`, indexed | DCB records from Game2.dcb |
| `extraction_databases` | N/A (metadata table) | Registration table for extracted databases |

### How It Works

1. **Extraction Phase**: When a Game Agent extracts a build, each record written to `raw_entries`, `parsed_content`, or `oam_records` is tagged with `database_tag = database_tag` (e.g., `4.10.2-LIVE-12913470_2026-12-01T20:50.db`).

2. **Table Viewer**: When a database is "opened" in the UI, all table queries include `WHERE database_tag = '4.10.2-LIVE-12913470_2026-12-01T20:50.db'`, ensuring only that database's data is shown.

3. **Backup**: Backups export only rows where `database_tag = <selected database tag>`.

4. **Delete**: Closing/deleting a database removes only rows with matching `database_tag`.

### Example Data Layout

| Table | database_tag | Row Count | Description |
|-------|--------------|-----------|-------------|
| `raw_entries` | `4.10.2-LIVE-12913470_2026-12-01T20:50.db` | 1,370,000 | File metadata from LIVE build |
| `raw_entries` | `4.9.0-OLD-12248363_2026-11-30T11:36.db` | 500,000 | File metadata from OLD build |
| `oam_records` | `4.10.2-LIVE-12913470_2026-12-01T20:50.db` | 117,709 | DCB records from LIVE build |
| `oam_records` | `4.9.0-OLD-12248363_2026-11-30T11:36.db` | 85,000 | DCB records from OLD build |

### Query Example

To browse tables for database `4.10.2-LIVE-12913470_2026-12-01T20:50.db`:

```sql
-- List tables for this database
SELECT COUNT(*) as cnt FROM raw_entries WHERE database_tag = '4.10.2-LIVE-12913470_2026-12-01T20:50.db';

-- Browse rows for this database only
SELECT * FROM raw_entries 
WHERE database_tag = '4.10.2-LIVE-12913470_2026-12-01T20:50.db'
ORDER BY id
LIMIT 50 OFFSET 0;
```

---

## 8. Deployment Examples
Any device on the LAN subnet (`192.168.1.0/24`) can connect.

```bash
docker run -d \
  -e DATABASE_URL="postgresql+psycopg2://oam_user:password@192.168.1.50:5432/sc_oam_qa?sslmode=require" \
  -e GAME_ROOT_PATH=/game/data \
  -e AGENT_MODULE=game_agent \
  -e AGENT_CLASS=GameAgent \
  -v /Users/colin/Development/sc-oam-app/agents/game_agent/game_agent.py:/app/game_agent.py:ro \
  -v /Users/colin/Development/sc-oam-app/core:/app/core:ro \
  -v /Users/colin/Downloads/GameData:/game/data:ro \
  sc-oam-app-qa-game-agent:latest
```

### Advanced Mode
Only specific Game Agent IPs can connect.

```bash
# Step 1: Set advanced mode with allowed IPs
curl -X POST http://localhost:8000/api/database/config \
  -H "Content-Type: application/json" \
  -d '{"access_mode": "advanced", "allowed_ips": ["192.168.1.10", "192.168.1.11"]}'

# Step 2: Reload PostgreSQL
curl -X POST http://localhost:8000/api/database/reload

# Step 3: Game Agents connect with their IPs in the allowed list
docker run -d \
  -e DATABASE_URL="postgresql+psycopg2://oam_user:password@192.168.1.50:5432/sc_oam_qa?sslmode=require" \
  -e GAME_ROOT_PATH=/game/data \
  sc-oam-app-qa-game-agent:latest
```

### Add/Remove IPs at Runtime

```bash
# Add a new Game Agent IP
curl -X POST http://localhost:8000/api/database/access-ips \
  -H "Content-Type: application/json" \
  -d '{"ip": "192.168.1.15"}'

# Remove a Game Agent IP
curl -X DELETE http://localhost:8000/api/database/access-ips/192.168.1.11

# Reload PostgreSQL to apply changes
curl -X POST http://localhost:8000/api/database/reload

# View current config
curl http://localhost:8000/api/database/config
```

---

## 9. Testing

```bash
# Check current config
curl http://localhost:8000/api/database/config

# Test connection from a Game Agent host
psql "host=192.168.1.50 port=5432 dbname=sc_oam_qa user=oam_user password=password sslmode=require"

# From an unauthorized IP (should fail)
psql "host=192.168.1.99 port=5432 dbname=sc_oam_qa user=oam_user password=password sslmode=require"
# Should fail with: no pg_hba.conf entry
```

---

## 10. Security Checklist

| Layer | Standard Mode | Advanced Mode |
|-------|--------------|---------------|
| Docker port | `192.168.1.50:5432` (LAN IP only) | Same |
| `pg_hba.conf` | `192.168.1.0/24` md5 | Specific IPs `/32` md5 |
| SSL | Required (`sslmode=require`) | Required |
| Firewall | LAN subnet to 5432 | LAN subnet to 5432 |
| Credentials | `oam_user` / strong password | Same |
| Config changes | Runtime via API | Runtime via API |
| Restart required | No (`pg_ctl reload`) | No (`pg_ctl reload`) |

---

## 10. Firewall Configuration (ufw example)

```bash
# Default deny incoming
ufw default deny incoming

# Allow SSH
ufw allow 22/tcp

# Allow PostgreSQL ONLY from LAN subnet
ufw allow from 192.168.1.0/24 to any port 5432

# Block everything else on 5432
ufw deny 5432/tcp

ufw enable
```

---

## 11. Troubleshooting

| Issue | Cause | Fix |
|-------|-------|-----|
| Connection refused | PostgreSQL not listening on LAN IP | Check `listen_addresses='0.0.0.0'` in Docker compose |
| Connection timeout | Firewall blocking port 5432 | Check UFW rules |
| SSL handshake failed | Client not using `sslmode=require` | Add `?sslmode=require` to `DATABASE_URL` |
| pg_hba.conf rejected IP | IP not in allowed list | Add IP via `POST /api/database/access-ips` then reload |
| Changes not taking effect | Forgot to reload PostgreSQL | Call `POST /api/database/reload` |

---

## 12. Migration from Standard to Advanced

```bash
# 1. Switch to advanced mode
curl -X POST http://localhost:8000/api/database/config \
  -H "Content-Type: application/json" \
  -d '{"access_mode": "advanced", "allowed_ips": ["192.168.1.10", "192.168.1.11"]}'

# 2. Reload PostgreSQL
curl -X POST http://localhost:8000/api/database/reload

# 3. Verify config
curl http://localhost:8000/api/database/config
```

---

## 13. Migration from Advanced to Standard

```bash
# Switch back to LAN-wide access
curl -X POST http://localhost:8000/api/database/config \
  -H "Content-Type: application/json" \
  -d '{"access_mode": "lan", "allowed_ips": []}'

# Reload PostgreSQL
curl -X POST http://localhost:8000/api/database/reload
```

---

## Summary

| Requirement | Solution |
|-------------|----------|
| PostgreSQL accessible from LAN | Publish port on specific LAN IP (`192.168.1.50:5432`) |
| Multiple Game Agents | Each connects independently via `DATABASE_URL` |
| IP restriction | `pg_hba.conf` with `md5` auth per IP/subnet |
| Runtime configuration | API endpoints to add/remove IPs without restart |
| Persistence | Config file (`/etc/sc-oam/db-access.conf`) survives restarts |
| SSL encryption | `ssl=on`, `sslmode=require` on client |
| Firewall | LAN subnet only to port 5432 |