# sc-oam-app Production Release Launcher — Design Documentation

**Version:** 1.0 (Draft)  
**Status:** Design Only — Not Implemented  
**Author:** Development Team  
**Date:** 2026-12-07

---

## 1. Overview

The **sc-oam-app Production Release Launcher** is a small, cross-platform distribution
tool that packages the sc-oam-app Docker containers for end-user consumption. It
replaces the current developer-facing `./run.sh` workflow with a guided,
zero-configuration installation experience suitable for non-technical users.

The launcher performs three primary functions:

1. **Environment validation** — Checks that Docker Desktop / Engine is installed
   and running; downloads and installs prerequisites if missing.
2. **Container provisioning** — Pulls pre-built sc-oam-app images from Docker Hub
   and configures them for the selected deployment mode.
3. **Application launch** — Starts the Docker containers and opens the user's
   default browser to the OAM landing page.

Three deployment modes are supported:

| Mode | Description |
|------|-------------|
| **Core Only** | Backend API + Frontend Web UI (no extraction capability) |
| **Game Agent Only** | Extraction agent that connects to a remote Core instance |
| **Core + Game Agent** | Full stack: Core backend, frontend, and local extraction agent |

---

## 2. Goals & Non-Goals

### Goals

| # | Goal |
|---|------|
| G1 | Single executable distributable (no source code, no build tools required) |
| G2 | Cross-platform: Windows, macOS, Linux |
| G3 | Zero-configuration for the common case (Core + Game Agent on localhost) |
| G4 | Idempotent — safe to re-run without breaking existing configuration |
| G5 | Clear error messages with actionable remediation steps |
| G6 | Automatic browser launch to the OAM landing page after startup |

### Non-Goals

| # | Non-Goal | Rationale |
|---|----------|-----------|
| NG1 | Building Docker images from source | Handled by CI/CD; launcher only pulls published images |
| NG2 | Managing PostgreSQL externally | Database is embedded in the Core stack via Docker Compose |
| NG3 | User authentication configuration | OAuth/RSI credentials configured post-install via the Web UI |
| NG4 | Production-grade HA / clustering | Single-host deployment only |
| NG5 | Windows Subsystem for Linux (WSL) kernel management | Docker Desktop handles WSL2 on Windows |

---

## 3. High-Level Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Host Operating System                     │
│  ┌───────────────────────────────────────────────────────┐  │
│  │             Release Launcher (Rust/Python)             │  │
│  │  ┌─────────┐  ┌──────────────┐  ┌─────────────────┐  │  │
│  │  │ Prereq  │  │  Downloader  │  │   Launcher      │  │  │
│  │  │ Checker │  │   Manager    │  │   Script        │  │  │
│  │  └─────────┘  └──────────────┘  └─────────────────┘  │  │
│  └───────────────────────────────────────────────────────┘  │
│                            │                                  │
│                            ▼                                  │
│  ┌───────────────────────────────────────────────────────┐  │
│  │                Docker Desktop / Engine                  │  │
│  │  ┌────────────────┐  ┌────────────────┐  ┌──────────┐  │  │
│  │  │   Core Backend │  │   Frontend UI  │  │ Game     │  │  │
│  │  │   (FastAPI)    │  │   (Nginx/React)│  │  Agent   │  │  │
│  │  │   port 8000    │  │    port 3000   │  │ port 18001│ │  │
│  │  └────────────────┘  └────────────────┘  └──────────┘  │  │
│  └───────────────────────────────────────────────────────┘  │
│                            │                                  │
│                            ▼                                  │
│  ┌───────────────────────────────────────────────────────┐  │
│  │              User's Default Browser                    │  │
│  │              http://localhost:3000/                     │  │
│  └───────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### Release Launcher Components

| Component | Responsibility |
|-----------|---------------|
| **Prerequisite Checker** | Detect Docker Desktop/Engine, Docker Compose, network connectivity |
| **Prerequisite Installer** | Download and launch Docker Desktop installer (platform-specific) |
| **Downloader Manager** | Pull Docker images from Docker Hub (`sc-oam-app/core`, `sc-oam-app/game-agent`) |
| **Configuration Manager** | Generate `.env`, `docker-compose.override.yml`, port assignments |
| **Launcher Script** | Execute `docker compose up`, monitor health, open browser |
| **Uninstaller** | Stop containers, remove volumes, delete installation directory |

---

## 4. Container Publishing Strategy

### Docker Hub Repository

| Image | Docker Hub Path | Description |
|-------|----------------|-------------|
| Core Backend + Frontend | `sc-oam-app/core` | FastAPI backend + Nginx frontend (single image) |
| Game Agent | `sc-oam-app/game-agent` | Python extraction agent |

### Tagging Convention

Every release produces two tags per image:

| Tag | Meaning | Example |
|-----|---------|---------|
| `v<major>.<minor>.<patch>` | Immutable release version | `sc-oam-app/core:v1.0.0` |
| `latest` | Most recent stable release | `sc-oam-app/core:latest` |

### Multi-Architecture Support

Images are built for:

| Architecture | Docker Platform Tag |
|--------------|---------------------|
| Linux AMD64 | `linux/amd64` |
| Linux ARM64 | `linux/arm64` |
| Windows AMD64 | `windows/amd64` (Docker Desktop WSL2) |
| macOS ARM64 | `linux/arm64` (Docker Desktop on Apple Silicon) |

Docker Hub manifest lists (`docker manifest`) are used so `docker pull sc-oam-app/core:v1.0.0` automatically selects the correct architecture.

---

## 5. Release Package Components

### Distribution Format

| Platform | Format | Extension | Installation |
|----------|--------|-----------|--------------|
| Windows | ZIP archive | `.zip` | Extract + run `sc-oam-launcher.exe` |
| macOS | Disk Image | `.dmg` | Drag `sc-oam-launcher.app` to Applications |
| Linux | Tarball | `.tar.gz` | Extract + run `./sc-oam-launcher` |
| Linux | AppImage | `.AppImage` | `chmod +x` + run (optional) |

### Bundle Contents

```
sc-oam-launcher-{platform}-{arch}-v{version}/
├── sc-oam-launcher          # (or .exe / .app)   Main executable
├── launcher.toml            # Default configuration
├── compose/
│   ├── docker-compose.core.yml       # Core-only stack
│   ├── docker-compose.game-agent.yml # Game Agent-only stack
│   ├── docker-compose.core-agent.yml # Core + Game Agent stack
│   └── docker-compose.override.yml   # User customizations (generated)
├── .env.example                    # Environment variable template
├── uninstall                       # (or uninstall.exe) Cleanup tool
├── README.md                       # Quick start guide
└── LICENSE                         # License text
```

---

## 6. Prerequisites Management

### 6.1 Docker Desktop / Engine Detection

The launcher checks for Docker in this order:

1. **Docker Desktop** (Windows/macOS): Check `docker desktop version` or `docker context ls`
2. **Docker Engine** (Linux): Check `docker version` and dockerd socket
3. **Docker Compose v2**: Check `docker compose version` (included with Desktop)

### 6.2 Prerequisite Installation

| Platform | Missing Prereq | Installer Source | Method |
|----------|---------------|------------------|--------|
| Windows | Docker Desktop | `desktop.docker.com/win/main/amd64/Docker%20Desktop%20Installer.exe` | Download + silent install (`install.exe --accept-eula`) |
| macOS | Docker Desktop | `desktop.docker.com/mac/main/amd64/Docker.dmg` | Download + mount + copy to /Applications |
| Linux | Docker Engine | `get.docker.com` | `curl -fsSL get.docker.com -o get-docker.sh && sh get-docker.sh` |
| All | Docker Compose v2 | Bundled with Docker Desktop | N/A (included) |

**User consent:** The launcher must never install software without explicit user confirmation. It presents a dialog:

> "Docker Desktop is required but not installed. Download and install Docker Desktop now? (~450 MB)"

### 6.3 Post-Installation Verification

After installation, the launcher waits for Docker to be ready:

```bash
# Poll until Docker responds
docker info --format '{{.ServerVersion}}'
# Timeout after 120 seconds
```

---

## 7. Deployment Modes

### Mode 1: Core Only

**Use case:** Users who want the OAM Web UI and API but do not need extraction capability (e.g., they receive databases from another agent).

**Stack:**
- `sc-oam-app/core` (backend + frontend on same image)

**Ports:**
| Service | Host Port | Container Port |
|---------|-----------|----------------|
| Backend API | 8000 | 8000 |
| Frontend UI | 3000 | 80 (Nginx) |

**Volumes:**
- `sc-oam-app-core-data` — PostgreSQL data

**Configuration:**
- `DEPLOY_ENV=production`
- `OAM_AGENT=core`
- `OAM_ROLE=primary`

### Mode 2: Game Agent Only

**Use case:** Users running extraction on a separate machine from Core (e.g., a dedicated PC with Star Citizen installed, connecting to a remote Core server).

**Stack:**
- `sc-oam-app/game-agent`

**Required Configuration:**
- `OAM_CORE_BACKEND_URL` — URL of remote Core backend (e.g., `http://192.168.1.50:8000/api`)
- `GAME_ROOT_PATH` — Path to Star Citizen `Data.p4k` archives

**Ports:**
- None published to host (agent connects outbound to Core)

**Configuration:**
- `DEPLOY_ENV=production`
- `OAM_AGENT=gameagnt`
- `OAM_ROLE=extraction`

### Mode 3: Core + Game Agent (Default)

**Use case:** Single-machine deployment where the user runs everything locally.

**Stack:**
- `sc-oam-app/core` (backend + frontend)
- `sc-oam-app/game-agent` (extraction agent)

**Ports:**
| Service | Host Port | Container Port |
|---------|-----------|----------------|
| Backend API | 8000 | 8000 |
| Frontend UI | 3000 | 80 (Nginx) |
| Game Agent | 18001 | 18001 |

**Volumes:**
- `sc-oam-app-core-data` — PostgreSQL data
- `sc-oam-app-game-data` — Star Citizen `Data.p4k` (bind mount from host)

**Configuration:**
- `DEPLOY_ENV=production`
- `OAM_AGENT=core` / `OAM_AGENT=gameagnt`
- Game Agent connects to Core via `http://backend:8000/api` (Docker network)

---

## 8. Configuration Model

### Configuration Priority (Highest to Lowest)

1. Command-line flags (`--port`, `--environment`, `--mode`)
2. Environment variables (`OAM_*`, `VITE_*`)
3. `launcher.toml` (user configuration file)
4. `compose/*.override.yml` (generated by launcher)
5. Image defaults (baked into Docker images)

### launcher.toml (User Configuration)

```toml
[general]
mode = "core-agent"          # core | agent | core-agent
install_dir = "~/.sc-oam-app"
data_dir = "~/.sc-oam-app/data"

[core]
backend_port = 8000
frontend_port = 3000
environment = "production"

[agent]
game_root_path = "/games/Star Citizen/LIVE"
core_backend_url = "http://localhost:8000/api"
auto_extract = false

[browser]
auto_open = true
browser = "default"           # default | chrome | firefox | edge | safari
```

### Environment Variable Template (`.env`)

```env
# Core
DEPLOY_ENV=production
OAM_AGENT=core
OAM_ROLE=primary
DATABASE_URL=postgresql+psycopg2://oam_user:password@db:5432/sc_oam_qa
SECRET_KEY=<auto-generated>
ENABLE_EXTRACTION_PIPELINE=true

# Game Agent
OAM_CORE_BACKEND_URL=http://backend:8000/api
GAME_ROOT_PATH=/game/data
OAM_ROLE=extraction
OAM_AUTO_EXTRACT=false
OAM_MAX_DATABASES=10
```

---

## 9. Launcher Script

### Startup Flow

```
1. Parse command-line arguments
2. Load launcher.toml (or create defaults)
3. Check prerequisites (Docker)
4. If missing: prompt user to install Docker Desktop
5. Pull required Docker images
6. Generate docker-compose.override.yml with user ports
7. Start Docker Compose (detached)
8. Poll health endpoints until ready (up to 60 seconds)
9. Open default browser to http://localhost:3000/
10. Print summary to console
11. Exit (containers continue running)
```

### CLI Interface

```bash
# Interactive mode (default)
sc-oam-launcher

# Non-interactive mode for scripting
sc-oam-launcher --mode core-agent --ports 8000,3000 --no-browser

# Show status of running containers
sc-oam-launcher status

# Stop all containers
sc-oam-launcher stop

# Uninstall everything
sc-oam-launcher uninstall

# Show help
sc-oam-launcher --help
```

### Browser Launch Behavior

| Platform | Method |
|----------|--------|
| Windows | `ShellExecute` or `start` command |
| macOS | `open` command |
| Linux | `xdg-open` or `gnome-open` |

If the default browser cannot be determined, the launcher prints the URL and instructs the user to open it manually.

---

## 10. Health Checks & Readiness

The launcher polls the following endpoints before declaring success:

| Endpoint | Expected Response | Timeout |
|----------|-------------------|---------|
| `http://localhost:8000/health` | `{"status":"ok"}` | 60 seconds |
| `http://localhost:3000/` | HTTP 200 (HTML) | 60 seconds |
| `http://localhost:8000/api/features` | JSON array | 60 seconds |

If health checks fail, the launcher:

1. Displays container logs (last 50 lines)
2. Offers to retry, show logs, or abort
3. Writes a diagnostic report to `~/.sc-oam-app/logs/launcher-{timestamp}.log`

---

## 11. Error Handling & Recovery

| Error Scenario | User-Facing Message | Remediation |
|---------------|---------------------|-------------|
| Docker not installed | "Docker Desktop is required..." | Offer to download/install |
| Docker not running | "Docker is not running. Please start Docker Desktop." | Instruct user to start Docker |
| Port 8000 already in use | "Port 8000 is already in use by another application." | Suggest alternative port via `--ports` flag |
| Image pull failed | "Unable to download container images. Check your internet connection." | Retry, check network, use offline mode if images pre-cached |
| Container crashed | "The OAM container exited unexpectedly. See logs." | Show logs, offer to restart |
| Game Agent can't reach Core | "Game Agent cannot connect to Core at {URL}." | Verify Core is running, check firewall/network |

---

## 12. Security Considerations

| Concern | Mitigation |
|---------|------------|
| Docker Desktop installation | User must explicitly consent; download from official Docker website only |
| Container images | Signed Docker Hub images; verify digest on pull |
| `.env` secrets | Generated `SECRET_KEY` is random per-install; never logged |
| Game Agent PostgreSQL credentials | Deterministic per-machine (UUID5 from machine-id); stored in container only |
| Port conflicts | User-configurable; launcher detects and warns before binding |
| Auto-open browser | Only opens localhost URL; no external URLs |

---

## 13. File Layout (Post-Installation)

```
~/.sc-oam-app/                    # Installation directory (configurable)
├── launcher.toml                 # User configuration
├── .env                          # Runtime environment variables
├── compose/
│   ├── docker-compose.core.yml
│   ├── docker-compose.game-agent.yml
│   ├── docker-compose.core-agent.yml
│   └── docker-compose.override.yml  # Generated by launcher
├── data/                         # Persistent data
│   ├── postgres/                 # PostgreSQL data volume
│   └── game-data/                # Star Citizen p4k archives (bind mount)
├── logs/
│   └── launcher-*.log            # Launcher diagnostic logs
├── backups/                      # Database backups (user-initiated)
└── uninstall                     # Uninstaller executable
```

---

## 14. Build & Release Process

### CI/CD Pipeline

1. **Push to `main` branch** → Triggers Docker build
2. **Docker Build** → Multi-arch build via Docker Buildx
3. **Docker Hub Push** → Tags: `v{version}` and `latest`
4. **GitHub Release** → Create release with assets:
   - `sc-oam-launcher-windows-amd64-v{version}.zip`
   - `sc-oam-launcher-macos-amd64-v{version}.dmg`
   - `sc-oam-launcher-linux-amd64-v{version}.tar.gz`
   - `sc-oam-launcher-linux-arm64-v{version}.tar.gz`
   - `CHANGELOG.md`
   - `SHA256SUMS`

### Versioning

Semantic Versioning (SemVer): `MAJOR.MINOR.PATCH`

- **MAJOR:** Breaking changes to configuration or deployment modes
- **MINOR:** New features (new deployment mode, new platform)
- **PATCH:** Bug fixes, documentation updates

---

## 15. Future Considerations

| Feature | Description | Priority |
|---------|-------------|----------|
| **Auto-updater** | Check Docker Hub for new versions and offer to update | Medium |
| **WSL2 integration** | Detect and configure WSL2 on Windows automatically | Medium |
| **Headless mode** | Fully unattended install via config file | Low |
| **Multiple Core instances** | Run multiple environments (dev/qa/prod) side-by-side | Low |
| **System service** | Install as Windows service / macOS LaunchAgent / systemd | Low |
| **Telemetry** | Optional anonymous usage statistics | Low |

---

## 16. Appendix: Example User Journey

### Scenario: First-Time Install (Core + Game Agent)

1. User downloads `sc-oam-launcher-windows-amd64-v1.0.0.zip`
2. Extracts and runs `sc-oam-launcher.exe`
3. Launcher detects Docker Desktop is not installed
4. Dialog: "Install Docker Desktop? (~450 MB)" → User clicks Yes
5. Downloads and runs Docker Desktop installer
6. User completes Docker Desktop setup (may require reboot)
7. User re-runs `sc-oam-launcher.exe`
8. Launcher detects Docker, pulls `sc-oam-app/core:v1.0.0` and `sc-oam-app/game-agent:v1.0.0`
9. Launcher generates `docker-compose.override.yml` with ports 8000/3000/18001
10. Launcher starts containers via Docker Compose
11. Launcher polls `http://localhost:8000/health` until ready
12. Launcher opens default browser to `http://localhost:3000/`
13. Console: "sc-oam-app is running! Open http://localhost:3000/ in your browser."

### Scenario: Re-run After Reboot

1. User runs `sc-oam-launcher.exe`
2. Launcher detects Docker is running
3. Launcher detects containers already exist
4. Launcher starts existing containers (no re-pull)
5. Launcher opens browser to `http://localhost:3000/`
6. Console: "sc-oam-app is already running."

---

**End of Design Document**

*This document is a design specification only. No implementation has been started.*