# 📋 Settings UI Checklist — OAMv2

## Purpose

Map OAMv2 features and capabilities to required settings, identify which settings tabs are needed, and distinguish between:

1. **Global/Shared Settings** — managed via the Settings UI, affect multiple containers or require central coordination
2. **Agent-Published Discovery Info** — runtime state agents expose (game environments, versions, etc.) so other agents can address the correct data set
3. **Agent-Internal Settings** — configuration that only matters to a single agent (parser detection, tool paths, etc.); **not exposed in the Settings UI**

This checklist is **environment-agnostic** — it applies equally to dev, QA, and production environments. Environment-specific port numbers, container names, and connection strings are NOT included here; those are handled by `run.sh` and Docker Compose profile configuration.

---

## 1. Container Allocation by Game Loop / Career Path

Based on user decisions:

| Container | Domain | Features Included | Touches Game Files? | Browser-Facing? | Direct DB Access? |
|---|---|---|---|---|---|
| **Game Agent** | Game file ingestion | `.p4k` pack reading, `Game2.dcb` parsing, extraction pipeline, game client directory access | ✅ Yes | ❌ No | ✅ Yes |
| **Core Backend** | Central orchestrator/scheduler | API routing, job scheduling, feature registry, auth state, backend control endpoints, agent coordination | ❌ No | ❌ No | ❌ No (API only) |
| **Web Agent** | UI / browser-facing | React frontend, Nginx, feature cards, settings canvas, logo animation | ❌ No | ✅ Yes | ❌ No (via Core API) |
| **Fleet Agent** | Fleet & Hangar | Ship management, hangar inventory, ship loadouts, vehicle loadout flow | ❌ No | ❌ No | ✅ Yes |
| **Warehouse Agent** | Inventory & Ownership | Item cataloguing, ownership tracking, management responsibilities | ❌ No | ❌ No | ✅ Yes |
| **Trading Agent** | Commerce | Commodities trading, player-to-player trading, market pricing | ❌ No | ❌ No | ✅ Yes |
| **Organisation Agent** | Org Management | Membership, roles, HR functions, org hierarchy, permissions | ❌ No | ❌ No | ✅ Yes |
| **RSI Agent** | RSI Integration | RSI account linking, RSI API data, Organisation combination option | ❌ No | ❌ No | ✅ Yes |
| **Financial Agent** | Economy | Pricing, banking, currency, wallet tracking | ❌ No | ❌ No | ✅ Yes |
| **Monitor Agent** (planned) | Observability | Health checks, resource monitoring, alerting | ❌ No | ❌ No | ✅ Yes (read-only) |

---

## 2. Settings Scope Model

### A. Settings UI — Global/Shared Settings Only

The Settings UI manages settings that either:
- Apply across multiple containers/agents, or
- Require central coordination and validation, or
- Need import/export as a single configuration bundle

**In scope for Settings UI:**
- General application settings (site name, language, theme, notifications)
- Core Backend orchestration settings (API URL, debug mode, SECRET_KEY)
- Network service registry (remote services, connection testing)
- Reference database connection (shared DB configuration)
- Authentication settings (Google OAuth, session management, admin accounts)
- Classification taxonomy (ILG mapping, item type → light group, category config)
- Version management (display, drift check)
- Deployment profiles (port offsets, container naming)
- Reporting and analytics configuration
- Knowledge base sources
- User preferences (per-user theme, saved states)

**Not in Settings UI (agent-internal):**
- Parser detection (svarog vs scdatatools) — Game Agent decides at startup
- Handle tag semantics (`0x0F` = pak-backed, `0xFF` = sub-object) — Game Agent internal
- ZSTD decompressor configuration — Game Agent internal
- Tool binary paths and fallback chain — Game Agent internal
- Any setting that only affects one agent's internal operation

### B. Agent-Published Discovery Information

Agents publish runtime state to Core Backend so other agents can discover and address the correct data set. This is **not user-configurable via the Settings UI** — it is observed and published.

| Agent | Publishes | Consumed By | Purpose |
|---|---|---|---|
| **Game Agent** | Detected game environments, version details, `.p4k` paths, DCB record versions | Fleet, Warehouse, Trading, Organisation, Financial, RSI | Other agents address the correct game data set |
| **Game Agent** | Extraction pipeline status, last extraction timestamp, record counts | Core Backend, Monitor | Job scheduling, health monitoring |
| **Core Backend** | Agent registry, endpoint mappings, feature routes | All agents | Agent discovery and dispatch |
| **Database** | Schema version, table counts, last migration | Core Backend, Monitor | Migration coordination |
| **Web Agent** | Frontend version, build ID, feature flags | Core Backend | Compatibility checking |

**Example flow:**
1. Game Agent starts, scans the host for Star Citizen installations
2. Game Agent publishes: `{ gameEnvironments: [{ path: "/Games/Star Citizen", version: "4.10.1", p4kCount: 156, dcbVersion: "v8" }] }`
3. Core Backend stores this in the agent registry
4. Fleet Agent queries Core Backend: "Which game environment should I use for ship data?"
5. Core Backend returns the published game environment info
6. Fleet Agent addresses the correct data set

### C. Agent-Internal Settings (Not in UI)

These settings exist only in each agent's `.env` or startup arguments. They are **never** exposed in the Settings UI.

| Agent | Internal Settings | Example |
|---|---|---|
| Game Agent | Parser choice, tool paths, handle tag routing, ZSTD buffer size | `svarog` vs `scdatatools` auto-detection |
| Fleet Agent | Ship data caching strategy, loadout validation rules | Internal cache TTL |
| Warehouse Agent | Item categorization algorithm, ownership resolution rules | Internal matching logic |
| Trading Agent | Market data polling interval, price change thresholds | Internal polling config |
| Organisation Agent | Role inheritance rules, membership validation | Internal org logic |
| RSI Agent | RSI API rate limits, token refresh strategy | Internal API client config |
| Financial Agent | Pricing model weights, banking transaction rules | Internal calculation logic |
| Monitor Agent | Health check timeouts, alert suppression rules | Internal monitoring config |
| Core Backend | Job queue worker count, scheduler interval | Internal orchestration config |
| Web Agent | Vite build config, Nginx cache settings | Internal frontend config |

---

## 3. Database Access Model

**Decision: Direct database access from containers that work on data content.**

| Access Pattern | Container | Rationale |
|---|---|---|
| **Direct DB** | Game Agent | Bulk extraction writes (P4K/DCB → DB), high-volume ingestion |
| **Direct DB** | Fleet Agent | Ship/hangar/loadout data reads and writes |
| **Direct DB** | Warehouse Agent | Inventory item cataloguing and ownership |
| **Direct DB** | Trading Agent | Commodities and player trading records |
| **Direct DB** | Organisation Agent | Membership, roles, org hierarchy |
| **Direct DB** | RSI Agent | RSI account data and linkage |
| **Direct DB** | Financial Agent | Pricing, banking, wallet records |
| **Direct DB (read-only)** | Monitor Agent | Health checks, resource monitoring |
| **Via Core Backend API** | Web Agent | UI traffic only — no direct DB credentials needed |

**Why:** Minimises overhead/load on Core Backend, leverages multi-user capabilities of PostgreSQL, allows each data-working container to operate independently.

**Settings implication:** Each data-working container needs its own `DATABASE_URL` (or equivalent) for direct connection — set via `.env` at startup, **not** via the Settings UI. Core Backend does NOT need database credentials for agent operations — only for its own internal state if any.

---

## 4. Settings Persistence Model

**Decision: Both — minimal agent settings + backend full configuration.**

| Layer | What | Where | Purpose | Managed Via |
|---|---|---|---|---|
| **Agent minimal settings** | `.env` or startup args per container | Agent container | Just enough to get into a running state — DB URL, API base URL, container role | Agent startup / `.env` file |
| **Backend full configuration** | Database (via Core Backend API) | Centralised | Full settings management via Settings UI — import/export, validation, live updates | Settings UI |
| **Agent-published discovery** | Runtime state published to Core Backend | Agent registry | Other agents discover and address correct data set | Agent runtime (auto-published) |

**Flow:**
1. Container starts with minimal `.env` settings (DB URL, API URL, role)
2. Container registers with Core Backend (auto-discovery or manual UI)
3. Container publishes runtime state (game environments, versions, etc.) to Core Backend
4. Core Backend pushes full shared configuration to container via API
5. Settings UI manages shared configuration centrally

---

## 5. Core Backend Role: Dispatcher

**Decision: Both manual UI and automatic network discovery.**

- **Manual:** Settings UI allows administrators to register agents, set endpoints, configure routes
- **Automatic:** Core Backend discovers agents on the network, agents self-register on startup
- **Discovery:** Agents publish runtime state (game environments, versions); Core Backend stores in agent registry
- **Dispatch:** Core Backend coordinates agent access, schedules jobs, dispatches tasks to correct containers based on published discovery info

---

## 6. Settings UI Tab Checklist

### Currently Implemented (4 tabs)

| Tab | Implemented | Settings Covered | Scope | Status |
|---|---|---|---|---|
| **General** | ✅ Yes | Site name, language, items per page, date format, notifications, auto-logout, theme, version display | Global (Web + all) | Implemented |
| **Network Settings & Services** | ✅ Yes | Remote service registry, connection testing, service discovery configuration | Global | Implemented (UI only — no backend API yet) |
| **Reference DB** | ✅ Yes | Database connection (host, port, name, credentials), auto-sync, sync interval | Global (shared DB config) | Implemented |
| **Authentication** | ✅ Yes (admin-only) | Google OAuth Client ID/Secret, Redirect URI, session timeout, max sessions, admin accounts, user permission management (what each account can view/edit/access) | Global (Core/Auth) | Implemented (UI only — no backend API yet) |

### Recommended Additional Global Tabs

| Tab | Settings Covered | Scope | Priority | Rationale |
|---|---|---|---|---|
| **Core Agent** | API base URL, port, debug mode, CORS origins, SECRET_KEY | Global (Core Backend) | P0 | Central orchestrator configuration |
| **Classification** | ILG mapping, item type → light group, category config, unclassified bucket, size/grade/manufacturer/tag filtering | Global (shared taxonomy) | P0 | Classification is shared across Fleet, Warehouse, Trading |
| **Version Management** | Version display, drift check, version compatibility matrix | Global (all agents) | P0 | Version info published by agents, displayed centrally |
| **Reporting** | Report scheduling, export formats (CSV/JSON/PDF), analytics tracking | Global (Core Backend) | P2 | Cross-agent reporting |
| **Knowledge Base** | Knowledge base sources, recipe management, guide URLs | Global (Core Backend) | P2 | Shared knowledge across agents |
| **Deployment** | Profile selection, port offsets, container naming | Global (all containers) | P2 | Multi-environment management |

### Tabs NOT in Settings UI (Agent-Internal)

These settings exist only in each agent's `.env` — **not** in the Settings UI:

| Agent | Internal Settings (Not in UI) |
|---|---|
| Game Agent | Parser detection (svarog vs scdatatools), handle tag semantics, ZSTD decompressor config, tool paths, fallback chain |
| Fleet Agent | Ship data caching strategy, loadout validation rules, internal cache TTL |
| Warehouse Agent | Item categorization algorithm, ownership resolution rules, internal matching logic |
| Trading Agent | Market data polling interval, price change thresholds, third-party tool credentials (UEX API keys, tokens) |
| Organisation Agent | Role inheritance rules, membership validation logic |
| RSI Agent | RSI API rate limits, token refresh strategy |
| Financial Agent | Pricing model weights, banking transaction rules, third-party tool credentials (UEX pricing data source) |
| Monitor Agent | Health check timeouts, alert suppression rules |
| Core Backend | Job queue worker count, scheduler interval |
| Web Agent | Vite build config, Nginx cache settings |

### Settings Categories Needing Backend API Support

| Setting Category | Endpoint Needed | Current Status |
|---|---|---|
| General settings | `GET/PUT /api/settings` | ❌ Not implemented |
| Network settings | `GET/PUT /api/settings/network` | ❌ Not implemented |
| Agent matrix (env → agent type → host:port) | `AGENT_ENDPOINT_MATRIX` in SettingsCanvas | ✅ Implemented |
| Network services → discovered agents linking | Settings → Core Agent → Network Services | ✅ Implemented |
| Reference DB settings | `GET/PUT /api/settings/reference-db` | ❌ Not implemented |
| Authentication settings | `GET/PUT /api/settings/auth` | ❌ Not implemented |
| Core Agent settings | `GET/PUT /api/settings/core-agent` | ❌ Not implemented |
| Classification settings | `GET/PUT /api/settings/classification` | ❌ Not implemented |
| Version management | `GET/PUT /api/settings/version` | ❌ Not implemented |
| Agent registration/discovery | `POST /api/agents/register`, `GET /api/agents/list` | ✅ Implemented (autodiscovery via OAMBaseAgent) |
| Agent-published discovery query | `GET /api/agents/discover` | ✅ Implemented |
| Extraction pipeline (game client mirror) | `api/services/extraction.py` + GameAgent | ✅ Implemented |
| Extraction results query | `~/.config/sc-oam-app/agents/{id}-extraction-results.json` | ✅ Implemented |
| Connection test | `POST /api/settings/network/test` | ❌ Not implemented |
| Service discovery | `GET /api/settings/network/discover` | ❌ Not implemented |
| Reporting settings | `GET/PUT /api/settings/reporting` | ❌ Not implemented |
| Knowledge base settings | `GET/PUT /api/settings/knowledge-base` | ❌ Not implemented |

---

## 7. Backend API Priority

1. **P0:** `GET/PUT /api/settings` — Save/load all global settings
2. **P0:** `POST /api/agents/register` — Agent registration (autodiscovery via OAMBaseAgent) ✅ **Implemented**
3. **P0:** `GET /api/agents/discover` — Query published agent discovery info ✅ **Implemented**
4. **P0:** `GET/PUT /api/settings/classification` — ILG mapping, category config, size/grade/manufacturer/tag filtering
5. **P0:** `GET/PUT /api/settings/version` — Version display, drift check
6. **P1:** `POST /api/settings/network/test` — Connection testing for remote services
7. **P1:** `GET /api/settings/network/discover` — Service discovery on network
8. **P1:** `GET/PUT /api/settings/reporting` — Report scheduling, export formats, analytics
9. **P1:** `GET/PUT /api/settings/knowledge-base` — Knowledge base sources, recipe management
10. **P2:** `GET/PUT /api/settings/{agent}` — Per-agent shared settings (only settings that affect multiple containers)

---

## 8. Authentication Model

**Decision: Tiered authentication with Google OAuth primary for users, internal OS account for Admin. Authentication settings are the primary area requiring Admin rights, managing user-level access permissions.**

### Authentication Tiers

| Tier | Method | Purpose | Access Level |
|---|---|---|---|
| **User (Primary)** | Google OAuth | Primary login method for all users | User-level access to features |
| **Admin (Secondary)** | Internal OS Account | Backend-managed OS account, secondary login | Admin access to settings, user permission management, system operations |
| **RSI (Optional)** | Google OAuth OR Username/Password | RSI account linking and pledge data access | User-level with RSI-specific features |

### Authentication Flow

1. **User Login:** User authenticates via Google OAuth → receives user-level access token with assigned permissions
2. **Admin Login:** Admin authenticates via internal OS account (backend-managed) → receives admin-level access token with full permission management
3. **RSI Login:** User authenticates via Google OAuth OR Username/Password → links RSI account for pledge/hangar data

### Authentication Tab — Primary Admin Rights Management

The Authentication tab is the **main area requiring Admin rights**. It manages:

| Setting Category | Settings Covered | Scope | Admin Required |
|---|---|---|---|
| **OAuth Configuration** | Google OAuth Client ID, Client Secret, Redirect URI | Global | Yes |
| **Admin OS Account** | Admin username, password, session timeout | Global | Yes |
| **RSI Configuration** | RSI Google OAuth, RSI Username/Password, API rate limits | Global | Yes |
| **Third-Party Tool Accounts** | UEX account credentials, other community tool API keys/tokens, pricing model data sources | Global | Yes |
| **User Permission Management** | Per-user permission assignments: which settings tabs each user can view/edit, which features each user can access, which agents each user can manage | Per-user | Yes (Admin manages all) |
| **Token Vault / Keychain** | Encrypted token storage, key rotation for all credential types | Global | Yes |

### User Permission Categories

The Authentication tab manages per-user permissions across:

| Permission Category | What It Controls | Default for Users | Default for Admin |
|---|---|---|---|
| **Settings Tab Access** | Which settings tabs a user can view | General, User Preferences | All tabs |
| **Settings Tab Edit** | Which settings tabs a user can modify | User Preferences only | All tabs |
| **Feature Access** | Which OAM features a user can use (Fleet, Warehouse, Trading, etc.) | All core features | All features |
| **Agent Management** | Which agents a user can register, configure, or remove | None | All agents |
| **Data Access** | Which data sets (game environments) a user can access | Published game environments | All data sets |

### Access Implications

| Tier | Can View Settings Tabs | Can Edit Settings Tabs | Can Manage User Permissions | Can Access Admin Features |
|---|---|---|---|---|
| User (Google OAuth) | General, User Preferences, Version Management (view) | User Preferences only | ❌ No | ❌ No |
| Admin (Internal OS) | All tabs | All tabs (as permitted per tab) | ✅ Yes — full permission management | ✅ Yes |
| RSI (OAuth or User/Pass) | General, User Preferences, Version Management (view) | User Preferences only | ❌ No | ❌ No (unless also Admin) |

---

## 9. Access Control Model

All tabs (top-level and function sub-tabs) are visible and clickable to ALL users at all times (authenticated or not). Edit permission depends on auth tier:

| Level | Visibility | Clickable | Edit Permission |
|-------|-----------|-----------|-----------------|
| Top-level tabs | All users | ✅ Always | All authenticated (except Authentication/Account Management) |
| Function sub-tabs | All users | ✅ Always | All authenticated (except Authentication/Account Management) |

**Access Rules:**
- **Tabs:** All tabs (top-level and function sub-tabs) are always clickable regardless of auth tier
- **Settings:** All settings are viewable by all users
- **Authentication & Account Management:** Only editable by Admin tier (all other settings editable by any authenticated user)
- **Apply Button:** Disabled unless user is authenticated (logged in as User, Admin, or RSI)
- **Non-admin authenticated users:** Can edit all settings EXCEPT Authentication and Account Management (those fields are read-only/disabled)
- **Admin users:** Can view and edit all tabs and settings including Authentication and Account Management

**Tab Structure:**

| Top-Level Tab | Sub-Tabs |
|--------------|----------|
| General | General Settings, User Preferences, Authentication Settings, OCR Settings, Reference DB Content, Reporting Settings, Knowledge Base Settings, Deployment Settings |
| Core Agent | API Settings, Debug Settings, Network Services |
| Game Agent | Game Data Path, Extraction Settings |
| Fleet Agent | Fleet Management, Loadout Tracking |
| Warehouse Agent | Inventory Settings, Ownership Tracking |
| Trading Agent | Market Settings, Player Trading |
| Organisation Agent | Membership, Role System |
| RSI Agent | RSI Settings, Admin Account |
| Financial Agent | Price Feed, Banking Settings |

**Network Services Tab** (sub-tab under Core Agent):
- Add/Remove network services with name, type, host, port
- Enable/Disable service toggle
- Connect/Disconnect status toggle
- Test connection button
- Remove service button
- Editable by authenticated users (Admin tier for full edit, read-only for non-admin)

---

## 10. Container Mapping for Settings

| Settings Tab | Primary Container | Config Source | Agent-Published Discovery |
|---|---|---|---|
| General | Web (frontend) | `.env` + backend API | Frontend version, build ID |
| Core Agent | Core (backend) | `.env` + backend API | Agent registry, endpoint mappings |
| Classification | Warehouse Agent | `.env` + backend API | Classification taxonomy version |
| Version Management | All | `.env` + backend API | Game Agent: game environments, DCB versions |
| Reporting | Core (backend) | `.env` + backend API | Report job status |
| Knowledge Base | Core (backend) | `.env` + backend API | KB source availability |
| Deployment | All containers | `run.sh` + Docker Compose | Container health status |
| Network Services | Core (backend) | Backend API | Agent endpoint mappings |
| Authentication | Core (backend) | Backend API + OAuth provider | Auth tier status |
| User Preferences | Web (frontend) | `localStorage` + backend API | User theme preference |

---

## 11. Agent-Published Discovery Example

**Game Agent publishes to Core Backend:**

```json
{
  "agentId": "game-agent-01",
  "agentType": "game",
  "host": "192.168.1.50",
  "publishedAt": "2026-11-23T10:00:00Z",
  "gameEnvironments": [
    {
      "path": "/Games/Star Citizen",
      "version": "4.10.1.11644",
      "buildId": "12660092",
      "p4kCount": 156,
      "dcbVersion": "v8",
      "lastExtraction": "2026-11-23T09:00:00Z",
      "recordCounts": { "ships": 245, "inventory": 12840, "blueprints": 312 }
    }
  ],
  "capabilities": ["p4k-extraction", "dcb-parsing", "ocr-integration"]
}
```

**Fleet Agent queries Core Backend:**

```
GET /api/settings/agents/discover?agentType=game&capability=p4k-extraction
```

**Core Backend returns the published game environment info**, and Fleet Agent addresses the correct data set.

---

## 12. What's Implemented vs What's Needed

### Implemented ✅
- [x] SettingsCanvas component with 4 tabs (General, Network Services, Reference DB, Authentication)
- [x] Core services pre-loaded as read-only local services (Core Backend, Core DB, Core Frontend)
- [x] Network service table with add/remove/toggle/connect
- [x] Import/export settings as JSON
- [x] Cancel/Apply workflow with dirty tracking
- [x] Tab-based access control (Authentication admin-only)
- [x] Pre-deploy and post-build verification scripts
- [x] CollapsibleGroupBox components (5 groups at 80% width)

### Not Implemented ❌

- [ ] Backend `/api/settings` endpoint (PUT and GET)
- [ ] Backend `/api/settings/network` endpoint
- [ ] Backend `/api/settings/network/test` endpoint
- [ ] Backend `/api/settings/network/discover` endpoint
- [ ] Backend `/api/settings/agents/register` endpoint
- [ ] Backend `/api/settings/agents/discover` endpoint
- [ ] Backend `/api/settings/classification` endpoint
- [ ] Backend `/api/settings/version` endpoint
- [ ] Core Agent settings tab
- [ ] Classification settings tab (ILG, light group, category config)
- [ ] Version Management settings tab
- [ ] Reporting settings tab
- [ ] Knowledge Base settings tab
- [ ] Deployment profile settings tab
- [ ] Persistent auth state (beyond localStorage)
- [ ] Admin account management (placeholder only)
- [ ] Agent minimal `.env` template generation
- [ ] Agent-published discovery storage and query

**Agent-internal (not exposed as settings — handled inside each agent):**
- Game Agent: parser detection (svarog vs scdatatools), handle tag semantics, ZSTD decompressor, tool paths
- Fleet Agent: ship data caching, loadout validation
- Warehouse Agent: item categorization algorithm, ownership resolution
- Trading Agent: market polling interval, price thresholds
- Organisation Agent: role inheritance rules, membership validation
- RSI Agent: RSI API rate limits, token refresh
- Financial Agent: pricing model weights, banking rules
- Monitor Agent: health check timeouts, alert suppression
- Core Backend: job queue worker count, scheduler interval
- Web Agent: Vite build config, Nginx cache settings

---

**Last Updated**: 2026-11-23  
**Maintained by**: Primary User  
**Version**: v0.1.0 settings UI checklist  
**Environment Agnostic**: Yes — applies to dev, QA, and production equally
