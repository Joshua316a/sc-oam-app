# Local Storage for Docker Environments

**Version:** 1.0  
**Date:** 2026-11-19  
**Project:** sc-oam-app  
**Status:** Complete  

---

## Table of Contents

1. [Purpose & Scope](#purpose--scope)
2. [Storage Architecture Overview](#storage-architecture-overview)
3. [Host Directory Structure](#host-directory-structure)
4. [Environment Naming & Project Isolation](#environment-naming--project-isolation)
5. [Docker Volume Mounts](#docker-volume-mounts)
6. [Storage Categories & Contents](#storage-categories--contents)
7. [Cross-Container Sharing](#cross-container-sharing)
8. [Data Categories Detail](#data-categories-detail)
   - [Environment Configuration](#environment-configuration)
   - [Theme Assets & Customization](#theme-assets--customization)
   - [Container Log Files](#container-log-files)
   - [Export & Report Data](#export--report-data)
   - [Database Backups](#database-backups)
   - [Future Categories](#future-categories)
9. [File Naming Conventions](#file-naming-conventions)
10. [Permissions & Security](#permissions--security)
11. [Environment Variables](#environment-variables)
12. [Migration & Backup Strategy](#migration--backup-strategy)
13. [Implementation Checklist](#implementation-checklist)

---

## Purpose & Scope

This document defines how the sc-oam-app frontend and backend containers store persistent data on the host operating system. The storage design ensures that:

- Data survives container restarts and Docker container recreation
- Multiple environment instances (dev, qa, prod) do not conflict with each other
- Containers on the same host can access shared host-side storage
- User-customizable assets (icons, themes) persist across environment rebuilds
- Operational data (logs, backups, exports) is accessible from the host without entering containers

---

## Storage Architecture Overview

The application uses Docker compose profiles to run multiple environments (dev, qa, prod) simultaneously on the same host. Each environment uses a unique Docker compose project name to prevent container name conflicts. All container data that must persist across restarts is stored on the host filesystem under a common root directory, then mounted into the relevant containers.

### Storage Hierarchy

```
OAM_DATA_ROOT/                          # Host environment root (OS-specific)
├── sc-oam-app-qa/                      # Environment project directory (qa)
│   ├── config/                         # QA environment configuration
│   │   ├── settings.json               # Application configuration
│   │   └── env-overrides.env           # Environment-specific env vars
│   ├── logos/                          # Custom brand images uploaded by user
│   │   ├── sc-oam-logo.svg             # Main application logo
│   │   └── background.png              # Background image
│   ├── logs/                           # Log files from all containers
│   │   ├── backend.log                 # Backend API logs
│   │   ├── frontend.log                # Frontend application logs
│   │   └── docker-entrypoint.log       # Container startup logs
│   ├── exports/                        # User-initiated export data
│   │   ├── features_20261119_143022.csv
│   │   └── inventory_20261119_143100.csv
│   └── backups/                        # Database backups
│       ├── daily_20261119_030000.db
│       └── weekly_20261115_020000.db
├── sc-oam-app-dev/                     # Development environment
│   ├── config/
│   ├── logos/
│   ├── logs/
│   ├── exports/
│   └── backups/
└── sc-oam-app-prod/                    # Production environment (if applicable)
    ├── config/
    ├── logos/
    ├── logs/
    ├── exports/
    └── backups/
```

---

## Environment Naming & Project Isolation

Each environment uses a unique Docker compose project name to prevent container name conflicts when running multiple environments simultaneously on the same host:

| Environment | Docker Compose Project Name | Container Prefix Example | Storage Directory |
|-------------|----------------------------|--------------------------|-------------------|
| Development | `sc-oam-app-dev` | `sc-oam-app-dev-backend-1` | `sc-oam-app-dev/` |
| QA | `sc-oam-app-qa` | `sc-oam-app-qa-backend-1` | `sc-oam-app-qa/` |
| Production | `sc-oam-app-prod` | `sc-oam-app-prod-backend-1` | `sc-oam-app-prod/` |

This project naming is set via the `--project-name` flag in `docker compose`, which is invoked via `run.sh`:

```bash
docker compose \
  -f docker-compose.yml \
  -f docker-compose.qa.yml \
  -f docker-compose.agent.core.yml \
  --project-name sc-oam-app-qa \
  up -d
```

This naming scheme ensures that:
- Container names are unique across environments on the same host
- Network names do not collide between environments
- Each environment's data is isolated in its own host directory

### Why Project-Level Isolation Matters

Without environment-specific project names, Docker compose would generate container names like `backend-1`, `frontend-1`, and `db-1` that collide when multiple environments run simultaneously. By using `--project-name sc-oam-app-qa`, all containers are prefixed with `sc-oam-app-qa-`, ensuring isolation.

---

## Docker Volume Mounts

Each container mounts only the host directories it needs. This separation ensures:

1. **Security**: Containers only access the host directories they need
2. **Isolation**: Environment A cannot access Environment B's data
3. **Persistence**: Data survives container recreation and image updates

### Mount Point Mapping

| Container | Host Path | Container Path | Purpose | Access |
|-----------|-----------|----------------|---------|--------|
| Frontend | `${OAM_DATA_DIR}/<env>/logos` | `/app/src/components/Layout/assets/` | Theme assets, logos | Read-only |
| Backend | `${OAM_DATA_DIR}/<env>/config` | `/app/config/` | Environment configuration | Read-write |
| Backend | `${OAM_DATA_DIR}/<env>/logs` | `/app/logs/` | Application logs | Read-write |
| Backend | `${OAM_DATA_DIR}/<env>/exports` | `/app/exports/` | Generated export files | Read-write |
| Backend | `${OAM_DATA_DIR}/<env>/backups` | `/app/backups/` | Database backups | Read-write |
| All | `${OAM_DATA_DIR}/<env>/logs` | `/app/logs/` | Container stdout/stderr | Read-write |

### Example Docker Compose Volume Mount

```yaml
frontend:
  build:
    context: ./web
    dockerfile: Dockerfile
    volumes:
      - ./web/dist:/usr/share/nginx/html:ro  # Built assets (build-time)
      - ${OAM_DATA_DIR}/<ENVIRONMENT>/logos:/usr/share/nginx/html/assets:ro  # Runtime logos
    ports:
      - "${SERVICE_FRONTEND_PORT}:80"
    networks:
      - oam-net

backend:
    build: .
    volumes:
      - ./api:/app/api:ro                  # Source code (read-only)
      - ${OAM_DATA_DIR}/<ENVIRONMENT>:/app/data:rw  # All environment data
      - ./api/core_lib:/app/core_lib:ro    # Core library (read-only)
    environment:
      - OAM_DATA_DIR=/app/data           # Tells backend where data lives
    networks:
      - oam-net
```

**Key Design Decisions:**

1. **Frontend containers mount logo assets read-only** - The frontend serves static assets including custom logos uploaded by the user. These are mounted read-only because the frontend should not write logo images.
2. **Backend mounts the full environment directory read-write** - The backend needs read-write access to store logs, generate exports, and read configuration.
3. **Source code is mounted read-only in development** - This enables edit-on-the-fly during development without rebuilding the image.

---

## Data Categories Detail

### Environment Configuration (`config/`)

| File | Purpose | Read/Write | Persistent |
|------|---------|------------|------------|
| `settings.json` | Application configuration (theme, port, features) | Read/Write | Yes |
| `env-overrides.env` | Environment-specific overrides not in docker-compose | Read/Write | Yes |
| `auth-tokens.json` | Auth tokens, session tokens (non-sensitive tokens) | Read/Write | Yes |

**Never stored here:** Passwords, private keys, OAuth client secrets. These must be stored in environment variables or Docker secrets.

### Theme Assets & Customization (`logos/`)

| File | Purpose | Read/Write |
|------|---------|------------|
| `logo.png` / `logo.svg` | Main application logo displayed in header | Read-only |
| `background.png` | Background image for Main Canvas | Read-only |
| `theme.json` | Color scheme, typography, layout preferences | Read/Write |

**Upload Flow:** User uploads image via UI → File saved to `logos/` directory → Frontend serves from mounted volume → Browser renders custom logo.

### Container Log Files (`logs/`)

| File | Purpose | Rotation |
|------|---------|----------|
| `backend.log` | Backend API request/response logging | Rotate at 10MB, keep 7 days |
| `frontend.log` | Frontend JavaScript errors, navigation events | Rotate at 10MB, keep 7 days |
| `docker-entrypoint.log` | Docker container startup and health checks | Rotate at 10MB, keep 3 days |

**Note:** The frontend container runs nginx. Nginx access logs are written to `/var/log/nginx/access.log` inside the container. For QA environments, these are captured by Docker's logging driver and can be viewed via `docker logs`. Application-level logs (React errors, user actions) are written to the host-mounted volume.

### Export Data (`exports/`)

| File Pattern | Purpose | Example |
|--------------|---------|---------|
| `features_YYYYMMDD_HHMMSS.csv` | Exported feature data | `features_20261119_143022.csv` |
| `inventory_YYYYMMDD_HHMMSS.csv` | Exported inventory items | `inventory_20261119_143022.csv` |
| `blueprints_YYYYMMDD_HHMMSS.csv` | Exported blueprint data | `blueprints_20261119_143022.csv` |

**Export Flow:** User clicks "Export Features" in UI → Backend generates CSV → File written to `exports/` directory on host → Browser downloads file via API endpoint.

### Database Backups (`backups/`)

| File Pattern | Purpose | Retention |
|--------------|---------|-----------|
| `daily_YYYYMMDD_HHMMSS.db` | Daily automated database backup | Keep 7 days |
| `weekly_YYYYMMDD_HHMMSS.db` | Weekly automated database backup | Keep 4 weeks |
| `manual_YYYYMMDD_HHMMSS.db` | User-initiated backup | Keep indefinitely |

**Backup Flow:** Scheduled job runs `pg_dump` or `sqlite3 .dump` → File written to `backups/` directory → User can download via UI or access directly on host.

---

## Cross-Container Sharing

The environment-specific project name ensures that containers from different environments do not share data unintentionally. However, within a single environment:

| Scenario | Behavior |
|----------|----------|
| Backend writes features export → Frontend serves it via API | Backend writes to shared `features/` directory, Frontend serves via HTTP API |
| Backend writes health logs → Frontend reads via API | Backend writes to `logs/`, Frontend exposes via `/api/health` endpoint |
| User uploads logo via Frontend → Backend reads it for templates | Frontend writes to `logos/`, Backend reads via shared mount |

**Important:** The backend container has write access to the full environment directory. The frontend container has read-only access to the logo directory. This separation of privileges prevents the frontend from accidentally modifying backend data.

### Shared Volume Layout

```
/Users/colin/Development/sc-oam-app/data/   <-- HOST DIRECTORY (OAM_DATA_DIR)
├── sc-oam-app-qa/                          # QA environment directory
│   ├── config/                             # Config files (read-write backend)
│   │   ├── settings.json
│   │   └── env-overrides.env
│   ├── logos/                              # Theme assets (read-only frontend)
│   │   ├── logo.png
│   │   └── background.png
│   ├── logs/                               # Log files (read-write backend/frontend)
│   │   ├── backend.log
│   │   ├── frontend.log
│   │   └── docker-entrypoint.log
│   ├── exports/                            # User exports (read-write backend)
│   │   ├── features_20261119_143022.csv
│   │   └── inventory_20261119_143100.csv
│   └── backups/                            # Database backups (read-write backend)
│       ├── daily_20261119_030000.db
│       └── weekly_20261115_020000.db
```

---

## Environment Variables

| Variable | Purpose | Example Value |
|----------|---------|---------------|
| `OAM_DATA_DIR` | Base directory for all OAM data | `/Users/colin/Library/Application Support/OAMv2` |
| `OAM_ENVIRONMENT` | Environment name (dev/qa/prod) | `qa` |
| `OAM_PROJECT_NAME` | Docker compose project name | `sc-oam-app-qa` |
| `OAM_LOG_LEVEL` | Application log level | `INFO` |
| `OAM_LOG_DIR` | Override log directory | `${OAM_DATA_DIR}/logs` |

### Example `.env` File

```ini
# Application
OAM_DATA_DIR=/Users/colin/Library/Application Support/OAMv2
OAM_ENVIRONMENT=qa
OAM_PROJECT_NAME=sc-oam-app-qa

# Backend
DATABASE_URL=sqlite:////app/data/oam.db
SECRET_KEY=change-me-in-production

# Frontend
VITE_API_BASE=http://localhost:8000/api
VITE_PORT=3000
```

---

## Migration & Backup Strategy

### Backup Strategy

| What | Frequency | Location | Retention |
|------|-----------|----------|-----------|
| Database | Daily automated | `backups/daily/` | 7 days |
| Database | Weekly automated | `backups/weekly/` | 4 weeks |
| Config | On change | `config/settings.json` | Keep last 5 versions |
| Logo/Brand | On change | `logos/` | Keep indefinitely |

### Recovery Procedure

1. Stop the QA environment: `docker compose -f docker-compose.qa.yml stop`
2. Locate backup in `sc-oam-app-qa/backups/`
3. Restore database: `sqlite3 /app/data/oam.db < backup_file.db`
4. Restart QA environment: `./run.sh qa core`

---

## Implementation Checklist

- [ ] Define `OAM_DATA_DIR` environment variable resolution logic:
  - Windows: `%LOCALAPPDATA%\OAMv2\`
  - macOS: `~/Library/Application Support/OAMv2/`
  - Linux: `~/.local/share/OAMv2/`
- Create directory structure with all subdirectories on first application launch
- Implement environment variable resolution for Docker compose (`PROJECT_NAME` for environment naming)
- Implement vault storage for sensitive credentials (not in plaintext files)
- Implement log rotation for log files (`logs/`)
- Implement backup rotation for backup directories (`backups/`)
- Implement cleanup routine for temp directory (`temp/`)
- Document environment variables for users
- Test on Windows, macOS, and Linux
- Document environment variable overrides for power users

---

## Appendix: Directory Layout Summary

```
/Users/colin/Library/Application Support/OAMv2/          (macOS example)
├── sc-oam-app-dev/
│   ├── config/
│   │   ├── settings.json
│   │   └── env-overrides.env
│   ├── logos/
│   │   ├── logo.png
│   │   └── background.png
│   ├── logs/
│   │   ├── backend.log
│   │   ├── frontend.log
│   │   └── docker-entrypoint.log
│   ├── exports/
│   │   ├── features_20261119_143022.csv
│   │   └── inventory_20261119_143100.csv
│   └── backups/
│       ├── daily_20261119_030000.db
│       └── weekly_20261115_020000.db
├── sc-oam-app-qa/
│   ├── config/
│   ├── logos/
│   ├── logs/
│   ├── exports/
│   └── backups/
└── sc-oam-app-prod/
    ├── config/
    ├── logos/
    ├── logs/
    ├── exports/
    └── backups/
```