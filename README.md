# sc-oam-app v0.2.0

**Org Asset Manager API & Web UI** — A modern, API-first replacement for the Org Asset Manager (OAM) Tkinter-based application.

Built with **FastAPI** for the backend and **React + Vite + Tailwind** for the frontend.

---
<a href="docs/getting-started/overview.md">▶️ Getting Started</a> ·
<a href="docs/contributing/overview.md">👥 Contributing</a> ·
<a href="docs/ai-agents/overview.md">🤖 AI Agent Onboarding</a> ·
<a href="docs/api-reference/overview.md">🔌 API Reference</a> ·
<a href="docs/troubleshooting/overview.md">🔧 Troubleshooting</a> ·
<a href="docs/deployment/overview.md">📦 Deployment</a> ·
<a href="docs/architecture/overview.md">🏗️ Architecture</a>

---

## 🎯 What Is This Project?

sc-oam-app is a complete rewrite of the Org Asset Manager, moving from a Tkinter-based desktop application to a modern **API separation layer + Web UI** architecture.

**Note:** The Tkinter-based desktop application has been deprecated. This version is a modern API-first architecture with Docker-based deployment.

## 🚀 Launch Profiles (v2.0.0)

The `run.sh` launcher now supports **profile-based** and **CLI-based** launching with exclusive mode:

### Launch Modes

| Mode | Command | Description |
|------|---------|-------------|
| **Profile mode** | `./run.sh --profile qa-core` | Loads pre-configured profile (CLI args ignored) |
| **CLI mode** | `./run.sh qa gameagnt --game-data /path` | Custom setup via command-line args |
| **Exclusive error** | `./run.sh --profile qa-core --game-data /path` | ❌ Profile and CLI args cannot be mixed |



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

### Profile JSON Format

Profiles live in `profiles/` directory and use a nested sectional structure:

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
                "game_data": "/path/to/game"
            }
        }
    ]
}
```

### Available Profiles

| Profile | Platform | Core | Game Agent |
|---------|----------|------|------------|
| `qa-core` / `qa-gameagent` | qa | ✅ | ✅ |
| `dev-core` | dev | ✅ | ❌ |
| `prod-core` | prod | ✅ | ❌ |

### Cross-Platform Support

`run.sh` is a 3-line shim that delegates to `engine.py` (Python):

```bash
# run.sh (and run.bat, run.ps1 equivalents)
exec python3 /path/to/engine.py "$@"
```

This ensures consistent behavior across macOS, Linux, and Windows.

### Quick Start

```bash
# Using profiles (recommended)
./run.sh --profile qa-core

# Using CLI arguments
./run.sh qa gameagnt --game-data /Users/username/Downloads/GameData
```

| Aspect | Description |
|--------|-------------|
| **Purpose** | Manage Star Citizen org assets: blueprints, crafting, warehouse inventory, hangar fleet |
| **Architecture** | FastAPI backend + React/Vite/Tailwind frontend |
| **Database** | SQLite (default) → PostgreSQL (plug-and-play) |
| **Target** | Single-user local development → Multi-user VPS deployment |
| **License** | MIT |

---

## 🏁 Quick Start — 5 Minutes to Running

### Prerequisites
- [Python 3.10+](https://python.org)
- [Node.js 18+](https://nodejs.org)
- [Git](https://git-scm.com)

### macOS / Linux

```bash
# 1. Clone & enter project
git clone https://github.com/your-org/sc-oam-app.git
cd sc-oam-app

# 2. Backend setup
python -m venv .venv
source .venv/bin/activate          # Linux/macOS
# .venv\Scripts\activate           # Windows PowerShell

pip install -r requirements.txt
pip install -r requirements-dev.txt

cp .env.example .env
# Edit .env if needed (DB_URL, SECRET_KEY, etc.)

# 3. Run backend
uvicorn app:app --reload          # Visit: http://127.0.0.1:8000/docs
```



### Feature Overview (v1.1.0-planned)

sc-oam-app will feature a three-tier authentication system:

| Feature | Description |
|---------|-------------|
| **Google OAuth** | Primary user authentication via "Login with Google" |
| **RSI Integration** | Access pledge hangar data via PyRSI library |
| **OS Keychain** | Admin/power user operations with OS-native storage |

### macOS / Linux

```bash
# 1. Clone & enter project
git clone https://github.com/your-org/sc-oam-app.git
cd sc-oam-app

# 2. Backend setup
python -m venv .venv
source .venv/bin/activate          # Linux/macOS

pip install -r requirements.txt
pip install -r requirements-dev.txt

cp .env.example .env
# Edit .env if needed (add GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET)

# 3. Run backend
uvicorn app:app --reload          # Visit: http://127.0.0.1:8000/docs
```

### Windows

```powershell
# 1. Clone & enter project
git clone https://github.com/your-org/sc-oam-app.git
cd sc-oam-app

# 2. Backend setup
python -m venv .venv
\.venv\Scripts\activate

pip install -r requirements.txt
pip install -r requirements-dev.txt

copy .env.example .env
# Edit .env if needed
```

### Frontend (all OS)

```bash
# In a separate terminal
cd web
npm install          # Install dependencies
npm run dev          # Visit: http://127.0.0.1:3000
```

### Verify It Works

| Service | URL |
|---------|-----|
| **FastAPI docs** | http://127.0.0.1:8000/docs |
| **React dev server** | http://127.0.0.1:3000 |
| **Health check** | http://127.0.0.1:8000/health |

