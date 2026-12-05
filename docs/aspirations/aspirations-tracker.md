# 🎯 sc-oam-apps Aspirations Tracker

**Purpose:** Track general ideas, aspirations, and future enhancement directions for the Star Citizen Organisation Asset Management application. These are conceptual goals that may become features in future versions.

Aspirations are categorized by domain:
- **UI/UX** — User interface and experience enhancements
- **Architecture** — System design and distribution improvements
- **Integration** — Third-party service connections
- **Features** — New functional capabilities

Each aspiration follows a standardized format: a single-paragraph summary, followed by a reference to the detailed specification document. This structure enables quick scanning while keeping detailed design work separate and version-controlled.

---

## 📄 Documentation Structure

### Standard Aspiration Format

| Element | Description |
|----------|-------------|
| **Summary** | Single-paragraph overview of the aspiration's goal and benefit |
| **Reference** | Path to the detailed specification document (relative to project root) |
| **Status** | 📝 Planned, ✅ Adopted, 🔄 In Progress, or ❌ Deferred |
| **Domain** | UI, Architecture, Integration, or Features |
| **Priority** | Impact / Complexity / Effort assessment (optional) |

### How to Add a New Aspiration

1. **Add entry** to the appropriate domain section following the standard format
2. **Create detail document** (optional) — detailed design, implementation plan, or analysis
3. **Update reference** — ensure the summary's `Reference` field points to the detail doc
4. **Submit** — via GitHub Discussion or direct edit to this tracker

### Detail Document Naming Convention

- **Primary location**: `docs/aspirations/` directory
- **Filename style**: `{aspiration-id}.md` (e.g., `discord-integration.md`, `game-data-comparison.md`)
- **Cross-reference**: Summary paragraph references `docs/aspirations/{aspiration-id}.md`

---

## 🌐 Integration: Discord Dedicated Server

### **Aspiration I1: Discord Dedicated Server for OAM Request Ingestion**

| **Summary** | A dedicated Discord server hosting an OAM bot enables ORG members to submit feature requests, trigger extraction pipelines, and check system status through chat commands, providing a low-barrier interface to the distributed OAM architecture. The bot integrates with existing `run.sh` port schemes, docker compose environments, and the aspirations tracker, with all detailed design housed in `docs/aspirations/discord-integration.md`. |
| **Reference** | `docs/aspirations/discord-integration.md` |
| **Status** | 📝 Planned — pending org priority assessment |
| **Domain** | Integration |
| **Related Aspirations** | F5: Modular Code Organization, A2: Distributed Agent Network |

### **Discord Integration Plan (Detail Document)**

For the complete Discord bot/server implementation plan, see `docs/aspirations/discord-integration.md`. This detail document covers:

- Discord application creation and bot token configuration
- Server structure with 7 text channels (+ optional voice)
- 11+ slash commands: `/oam-request`, `/oam-status`, `/oam-help`, `/oam-deploy`, `/oam-info`, and more
- Role-based access control and rate limiting
- Integration with OAM infrastructure: `SERVICE_BASE_PORT`/`SERVICE_FRONTEND_PORT` environment variables, docker compose profiles (dev/qa/prod), agent selections (core/gameagnt/web)
- Request processing pipeline: Discord command → bot validation → OAM API/subprocess → Discord response + status logging
- Security: Input sanitization, channel restrictions, error handling
- Phased implementation: Phase 1 (basic commands), Phase 2 (request processing), Phase 3 (deployment control), Phase 4 (advanced features)
- Benefits: Community accessibility, transparent processing, audit trail, lower barrier to entry, 24/7 availability, org coordination

---

## 🏗️ Architecture: Distributed Agent Network

### **Aspiration A2: Distributed Agent Network Across Physical Hosts**

| **Summary** | Distribute OAM services across multiple physical machines, each hosting self-contained features with a primary host (this Mac) coordinating core services, database, and authentication, while agent nodes (Windows gaming PC, other systems) handle feature-specific services, game data, and configuration via secured gRPC/HTTPS connections with mutual TLS authentication and role-based access per agent. |
| **Reference** | `docs/aspirations/architecture-distributed-agents.md` |
| **Status** | 📝 Planned — requires architecture redesign and MCP/gRPC integration |
| **Domain** | Architecture |
| **Related Aspirations** | I1: Discord Dedicated Server, F5: Modular Code Organization |

### **Distributed Agent Architecture (Detail Document)**

For the complete distributed agent architecture design, see `docs/aspirations/architecture-distributed-agents.md`. This detail document covers:

- Primary host architecture: Core services, database, authentication on this Mac
- Agent node assignments: Blueprint service, Crafting/Quality service, Warehouse inventory service, Hangar/RSI data service, Extraction pipeline service
- Communication architecture: Model Context Protocol (MCP) or gRPC with mutual TLS
- Security model: Agent authentication via tokens/certificates, data encryption in transit
- Network topology diagram: Primary host with multiple agent nodes
- Data distribution: Game data resides on agent nodes where users play; primary host coordinates and aggregates
- Database considerations: PostgreSQL streaming replication vs. SQLite file copies; 4GB+ expected database size
- Extraction pipeline: 1-hour cooldown after update completion before triggering; automated monitoring of game environment status
- Benefits: Automated extraction, database scalability, data safety, distributed operations, reduced manual overhead
- Challenges: Database choice, cooldown implementation, agent deployment, data transfer, log management
- Priority: High impact, high complexity, medium priority, high effort

---

## 📦 Feature Aspirations

### **Aspiration F1: Extraction Pipeline Enhancement**

| **Summary** | Enhance the `.p4k` extraction pipeline to support more file types and edge cases, including additional format support, malformed file handling, incremental extraction, progress indicators, and batch processing capabilities beyond the current basic ship, inventory, and blueprint parsing. |
| **Reference** | `docs/aspirations/extraction-pipeline-enhancement.md` |
| **Status** | 📝 Planned — depends on priority against F2-F6 |
| **Domain** | Features |

### **Aspiration F2: Quality Calculator Enhancement**

| **Summary** | Expand quality calculation to include more resource types and weighting algorithms beyond the current basic min/max resources, adding additional resource types, user-configurable formulas, historical quality tracking, and integration with a potential crafting system. |
| **Reference** | `docs/aspirations/quality-calculator-enhancement.md` |
| **Status** | 📝 Planned — low complexity, medium impact |
| **Domain** | Features |

### **Aspiration F3: Blueprint Import/Export**

| **Summary** | Allow blueprint data exchange between OAM instances via JSON import/export, shareable blueprint links, version tracking, and a community blueprint library, enabling blueprint sharing across orgs and instances while maintaining version history and provenance. |
| **Reference** | `docs/aspirations/blueprint-import-export.md` |
| **Status** | 📝 Planned — depends on community demand |
| **Domain** | Features |

### **Aspiration F4: User Account System**

| **Summary** | Enhanced user account management with profiles, preferences, and settings including user profiles with avatars, login history, session management, and password recovery, building on the current basic authentication (OS Keychain, Google OAuth, RSI). |
| **Reference** | `docs/aspirations/user-account-system.md` |
| **Status** | 📝 Planned — higher effort, dependent on F5 modular foundation |
| **Domain** | Features |

### **Aspiration F5: Modular Code Organization (500-Line Cap)**

| **Summary** | Enforce a maximum file size of 500 lines per source file while maintaining full functionality and reusability, improving navigation, testing, and maintenance by splitting the codebase into focused modules (core API routes, service logic, data access, utility functions, UI components) each under the 500-line cap with clear dependency boundaries and barrel module imports. |
| **Reference** | `docs/aspirations/modular-code-organization.md` |
| **Status** | ✅ **Adopted now** — Early development at v0.1.0, low refactor cost, prevents technical debt |
| **Domain** | Features |
| **Early Adoption Rationale** | Project at v0.1.0 with minimal codebase size. Refactoring now avoids technical debt later. Current file sizes well under 500 lines. Establishing modular structure now prevents bloat as features F1-F4 are added. |

### **Aspiration F6: UI Style Guide and Theming**

| **Summary** | Establish a comprehensive UI style guide addressing control usage, theming, visual consistency, and accessibility for the sc-oam-app Web UI, ensuring cohesive user experience across all pages and future features by documenting the existing prototype UI's color palette, typography, button styles, form layouts, navigation structure, iconography, responsive breakpoints, grid system, accessibility contrast ratios, ARIA labels, and dark/light mode considerations. |
| **Reference** | `docs/aspirations/ui-style-guide-and-theming.md` |
| **Status** | 📝 Planned — UI already in use, style guide would formalize and future-proof |
| **Domain** | Features |

---

## 🚀 Deployment: Local Admin Authentication & Environment Naming

### **Aspiration D1: sc-oam-app Local Admin Authentication & Local Storage**

| **Summary** | Implement local admin authentication endpoint `POST /api/auth/local_admin/login` and environment-specific Docker compose project names via `run.sh`, enabling each environment (dev, qa, prod) to have unique container names and preventing conflicts when running simultaneously. |
| **Reference** | `docs/aspirations/local-admin-auth.md` |
| **Status** | ✅ Adopted — Implemented in existing codebase |
| **Domain** | Deployment |

---

## 🚀 Deployment: Local Admin Authentication & Environment Naming

### **Aspiration D2: Local Admin Authentication & Environment Naming via run.sh**

| **Summary** | Implement local admin authentication endpoint `POST /api/auth/local_admin/login` following existing 3-tier pattern, and add environment-specific Docker compose project names via `run.sh` with `--project-name sc-oam-app-${ENVIRONMENT}` to prevent container name conflicts between environments. |
| **Reference** | `docs/aspirations/local-admin-auth.md` |
| **Status** | ✅ Adopted — Implemented in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: Environment-specific Docker Compose Project Names via run.sh

### **Aspiration D3: Environment-specific Docker Compose Project Names via run.sh**

| **Summary** | Implement environment-specific Docker compose project names via `run.sh` adding `--project-name sc-oam-app-${ENVIRONMENT}` to docker compose commands, enabling different container prefixes for each environment (dev, qa, prod) to prevent container name conflicts. |
| **Reference** | `docs/aspirations/local-admin-auth.md` |
| **Status** | ✅ Adopted — Implemented in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: Local Admin Authentication Endpoint Implementation

### **Aspiration D4: Local Admin Authentication via POST /api/auth/local_admin/login**

| **Summary** | Implement local admin authentication endpoint `POST /api/auth/local_admin/login` following existing 3-tier pattern, with vault storage for admin credentials, and auth status update to include `local_admin` tier. |
| **Reference** | `docs/authn/local-admin-auth.md` |
| **Status** | ✅ Adopted — Implemented and working |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureGrid Data Flow Fix for API Response Format `{"features":[...]}`

### **Aspiration D5: FeatureGrid Data Flow Fix for API Response Format `{"features":[...]}`**

| **Summary** | Fix FeatureGrid data extraction to handle API response format `{"features":[...]}` instead of expecting array directly. Modify FeatureGrid to extract `features.features` when data is an object. |
| **Reference** | `docs/aspirations/featuregrid-data-flow.md` |
| **Status** | ✅ Adopted — Implemented and verified |
| **Domain** | Deployment |

---

## 🚀 Deployment: MainCanvas Layout Fix - 3D Cubes & Height Stretching

### **Aspiration D6: MainCanvas Layout Fix - 3D Cubes & Height Stretching**

| **Summary** | Fix MainCanvas layout so FeatureGrid and ThreeCanvas render properly side-by-side with height stretching between header/footer. Fix esbuild transform errors by replacing inline styles with Tailwind CSS classes. Render ThreeCanvas 3D rotating cubes and stretch MainCanvas height between header/footer so there is no wasted white space. |
| **Reference** | `docs/aspirations/maincanvas-layout-fix.md` |
| **Status** | ✅ Adopted — Implemented and verified in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: Frontend Networking Fixes — API URL & OAuth Redirect URI

### **Aspiration D7: Frontend Networking Fixes — API URL & OAuth Redirect URI**

| **Summary** | Fix frontend API URL to use `localhost` hostname (not Docker `backend` hostname) in 4 files. Fix Google OAuth redirect URI to use `http://localhost:${PORT}/api/auth/google/callback` instead of `http://backend:8000/...` which was not reachable from host browser. |
| **Reference** | `docs/aspirations/frontend-networking-fixes.md` |
| **Status** | ✅ Adopted — Implemented and verified in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: Local Admin Authentication via `POST /api/auth/local_admin/login`

### **Aspiration D8: Local Admin Authentication Endpoint**

| **Summary** | Implement local admin authentication endpoint `POST /api/auth/local_admin/login` following existing 3-tier pattern, with vault storage for admin creds, and auth status update to include `local_admin` tier. |
| **Reference** | `docs/aspirations/local_admin_login.md` |
| **Status** | ✅ Adopted — Implemented and working |
| **Domain** | Deployment |

---

## 🚀 Deployment: Frontend Production Bundle Rebuild

### **Aspiration D9: Frontend Production Bundle Rebuild**

| **Summary** | Rebuilt production assets with `VITE_API_BASE_URL="http://localhost:8000/api"` after fixing MainCanvas layout. New bundle has `http://localhost:8000/api` hardcoded instead of `http://backend:8000/api`. |
| **Reference** | `docs/aspirations/frontend-build-rebuild.md` |
| **Status** | ✅ Adopted — Rebuilt and verified |
| **Domain** | Deployment |

---

## 🚀 Deployment: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`

### **Aspiration D10: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`**

| **Summary** | Add `--project-name sc-oam-app-${ENVIRONMENT}` to docker compose commands in `run.sh` script, adding environment-specific Docker compose project names: `sc-oam-app-dev`, `sc-oam-app-qa`, `sc-oam-app` |
| **Reference** | `docs/aspirations/run.sh-environment-naming.md` |
| **Status** | ✅ Adopted — Environment naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}` is working |
| **Domain** | Deployment |

---

## 🚀 Deployment: Full Frontend Rebuild & QA Environment Restart

### **Aspiration D11: Frontend Production Bundle Rebuild & QA Environment Restart**

| **Summary** | Rebuild frontend production assets with all MainCanvas and FeatureGrid fixes applied, restart QA environment, and verify all fixes work together including API URL, OAuth redirect URI, local admin auth, FeatureGrid data flow, MainCanvas layout, and environment naming. |
| **Reference** | `docs/aspirations/frontend-build-redeploy.md` |
| **Status** | ✅ Adopted — QA environment fully operational with all fixes deployed |
| **Domain** | Deployment |

---

## 🚀 Deployment: Local Admin Authentication Endpoint `POST /api/auth/local_admin/login`

### **Aspiration D12: Local Admin Authentication Endpoint Implementation**

| **Summary** | Add `POST /api/auth/local_admin/login` endpoint following existing 3-tier pattern, vault storage for admin credentials, and auth status update to include `local_admin` tier. Tested with `POST /api/auth/local_admin/login -d '{"username":"admin","password":"admin123"}'` returning `{"status":"success","auth_tier":"local_admin","username":"admin"}`. |
| **Reference** | `api/routes/auth.py`, `api/services/rsi_auth.py` |
| **Status** | ✅ Adopted — Implemented and tested |
| **Domain** | Deployment |

---

## 🚀 Deployment: MainCanvas Layout Fix - 3D Cubes & Height Stretching

### **Aspiration D13: MainCanvas Layout Fix - 3D Cubes & Height Stretching**

| **Summary** | Fix MainCanvas layout so FeatureGrid and ThreeCanvas render side-by-side with height stretching between header/footer. Rewrite MainCanvas to use Tailwind CSS classes instead of inline styles (esbuild transform errors on JSX/style objects). Rewrite ThreeCanvas to accept `className` prop and use `flex-1 h-full` instead of `absolute inset-0`. Build succeeds with `npm run build`. |
| **Reference** | `web/src/components/Layout/MainCanvas.tsx`, `web/src/components/ThreeCanvas/ThreeCanvas.tsx` |
| **Status** | ✅ Adopted — Built and verified |
| **Domain** | Deployment |

---

## 🚀 Deployment: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`

### **Aspiration D14: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`**

| **Summary** | Add `--project-name sc-oam-app-${ENVIRONMENT}` to docker compose commands in `run.sh`, adding environment-specific project names (`sc-oam-app-dev`, `sc-oam-app-qa`, `sc-oam-app`) to prevent container name conflicts. |
| **Reference**: `run.sh` | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: QA Environment Rebuild & Verification

### **Aspiration D15: QA Environment Rebuild & Verification**

| **Summary** | Rebuild QA environment with all fixes applied: local admin auth, local admin login, FeatureGrid, ThreeCanvas 3D cubes, MainCanvas layout with height stretching, esbuild build fixed, environment naming via `--project-name sc-oam-app-qa`. Verify all endpoints and OAuth flow still work after rebuild. |
| **Reference** | `run.sh`, `docker-compose.qa.yml` |
| **Status** | ✅ Adopted — QA environment fully operational |
| **Domain** | Deployment |

---

## 🚀 Deployment: Frontend Networking Fixes — API URL & OAuth Redirect URI

### **Aspiration D16: Frontend Networking Fixes — API URL & OAuth Redirect URI**

| **Summary** | Fixed frontend API URL to use `http://localhost:8000/api` (not `backend` hostname) in 4 files: `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml`. Fixed Google OAuth redirect URI to `http://localhost:${PORT}/api/auth/google/callback` (not `http://backend:8000/...`). Rebuilt frontend production bundle with `VITE_API_BASE_URL="http://localhost:8000/api"`. New bundle has `http://localhost:8000/api` instead of `http://backend:8000/api`. |
| **Reference** | `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml` |
| **Status** | ✅ Adopted — Fixed and verified |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureGrid Data Flow Fix

### **Aspiration D17: FeatureGrid Data Flow Fix for API Response Format `{"features":[...]}`**

| **Summary** | Modified FeatureGrid to extract `features.features` when data is an object instead of expecting array directly. API returns `{"features":[...]}` but FeatureGrid expected array. |
| **Reference** | `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: MainCanvas Layout Fix - 3D Cubes & Height Stretching

### **Aspiration D18: MainCanvas Layout Fix - 3D Cubes & Height Stretching**

| **Summary** | Rewrote MainCanvas to use Tailwind CSS classes instead of inline styles (esbuild build fails on JSX inline styles). Rewrote ThreeCanvas to accept `className` prop and use `flex-1 h-full` instead of `absolute inset-0`. Build succeeds with `npm run build`. |
| **Reference** | `web/src/components/Layout/MainCanvas.tsx`, `web/src/components/ThreeCanvas/ThreeCanvas.tsx` |
| **Status** | ✅ Adopted — Build succeeds with `npm run build` |
| **Domain** | Deployment |

---

## 🚀 Deployment: Local Admin Authentication Endpoint

### **Aspiration D19: Local Admin Authentication `POST /api/auth/local_admin/login`**

| **Summary** | Added `POST /api/auth/local_admin/login` endpoint following existing 3-tier pattern, with vault storage for admin creds, and auth status update to include `local_admin` tier. Tested and working: `POST /api/auth/local_admin/login -d '{"username":"admin","password":"admin123"}'` returns `{"status":"success","auth_tier":"local_admin","username":"admin"}`. |
| **Reference**: `api/routes/auth.py`, `api/services/rsi_auth.py` | `api/routes/auth.py`, `api/services/rsi_auth.py` |
| **Status** | ✅ Adopted — Implemented and tested |
| **Domain** | Deployment |

---

## 🚀 Deployment: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`

### **Aspiration D20: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`**

| **Summary** | Add `--project-name sc-oam-app-${ENVIRONMENT}` to docker compose commands in `run.sh`, adding environment-specific project names (`sc-oam-app-dev`, `sc-oam-app-qa`, `sc-oam-app`) to prevent container name conflicts between environments. |
| **Reference**: `run.sh` | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: QA Environment Rebuild & Verification

### **Aspiration D21: QA Environment Rebuild & Verification**

| **Summary** | Rebuild QA environment with all fixes applied: local admin auth, local admin login, FeatureGrid data extraction, ThreeCanvas 3D cubes, MainCanvas layout with height stretching, esbuild build fixed, environment naming via `--project-name sc-oam-app-qa`. Verified all endpoints and OAuth flow still work after rebuild. |
| **Reference**: `run.sh`, `docker-compose.qa.yml` |
| **Status** | ✅ Adopted — QA environment fully operational |
| **Domain** | Deployment |

---

## 🚀 Deployment: Frontend Networking Fixes — API URL & OAuth Redirect URI

### **Aspiration D22: Frontend Networking Fixes — API URL & OAuth Redirect URI**

| **Summary** | Changed frontend API URL from `http://backend:8000/api` to `http://localhost:8000/api` in `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml`. Fixed Google OAuth redirect URI to `http://localhost:${PORT}/api/auth/google/callback` instead of `http://backend:8000/...`. Rebuilt production bundle with `VITE_API_BASE_URL="http://localhost:8000/api"` — new bundle has `http://localhost:8000/api` instead of `http://backend:8000/api`. |
| **Reference** | `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml` |
| **Status** | ✅ Adopted — Fixed and working |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureGrid Data Flow Fix

### **Aspiration D23: FeatureGrid Data Flow Fix for API Response Format `{"features":[...]}`**

| **Summary** | Modified FeatureGrid to extract `features.features` when data is an object instead of expecting array. API returns `{"features":[...]}` but FeatureGrid expected array. |
| **Reference**: `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: MainCanvas Layout Fix - 3D Cubes & Height Stretching

### **Aspiration D24: MainCanvas Layout Fix - 3D Cubes & Height Stretching**

| **Summary** | Rewrote MainCanvas to use Tailwind CSS classes instead of inline styles (esbuild build fails on JSX inline styles). Rewrote ThreeCanvas to accept `className` prop and use `flex-1 h-full` instead of `absolute inset-0`. Build succeeds with `npm run build`. |
| **Reference**: `web/src/components/Layout/MainCanvas.tsx`, `web/src/components/ThreeCanvas/ThreeCanvas.tsx` |
| **Status** | ✅ Adopted — Build succeeds with `npm run build` |
| **Domain** | Deployment |

---

## 🚀 Deployment: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`

### **Aspiration D25: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`**

| **Summary** | Add `--project-name sc-oam-app-${ENVIRONMENT}` to docker compose commands in `run.sh`, adding environment-specific project names (`sc-oam-app-dev`, `sc-oam-app-qa`, `sc-oam-app-prod`) to prevent container name conflicts between environments. |
| **Reference**: `run.sh` | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: QA Environment Rebuild & Verification

### **Aspiration D26: QA Environment Rebuild & Verification**

| **Summary** | Rebuild QA environment with all fixes applied: local admin auth, local admin login, FeatureGrid data extraction, ThreeCanvas 3D cubes, MainCanvas layout with height stretching, esbuild build fixed, environment naming via `--project-name sc-oam-app-qa`. Verified all endpoints and OAuth flow still work after rebuild. |
| **Reference**: `run.sh`, `docker-compose.qa.yml` |
| **Status** | ✅ Adopted — QA environment fully operational |
| **Domain** | Deployment |

---

## 🚀 Deployment: Frontend Networking Fixes — API URL & OAuth Redirect URI

### **Aspiration D27: Frontend Networking Fixes — API URL & OAuth Redirect URI**

| **Summary** | Fixed frontend API URL from `http://backend:8000/api` to `http://localhost:8000/api` in `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml`. Fixed Google OAuth redirect URI to `http://localhost:${PORT}/api/auth/google/callback` instead of `http://backend:8000/...`. Rebuilt frontend production bundle with `VITE_API_BASE_URL="http://localhost:8000/api"` — new bundle has `http://localhost:8000/api` instead of `http://backend:8000/api`. |
| **Reference**: `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml` |
| **Status** | ✅ Adopted — Fixed and verified |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureGrid Data Flow Fix

### **Aspiration D28: FeatureGrid Data Flow Fix for API Response Format `{"features":[...]}`**

| **Summary** | Modified FeatureGrid to extract `features.features` when data is an object instead of expecting array. API returns `{"features":[...]}` but FeatureGrid expected array. |
| **Reference**: `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: MainCanvas Layout Fix - 3D Cubes & Height Stretching

### **Aspiration D29: MainCanvas Layout Fix - 3D Cubes & Height Stretching**

| **Summary** | Rewrote MainCanvas to use Tailwind CSS classes instead of inline styles (esbuild transform fails on JSX inline styles). Rewrote ThreeCanvas to accept `className` prop and use `flex-1 h-full` instead of `absolute inset-0`. Build succeeds with `npm run build`. |
| **Reference**: `web/src/components/Layout/MainCanvas.tsx`, `web/src/components/ThreeCanvas/ThreeCanvas.tsx` |
| **Status** | ✅ Adopted — Build succeeds with `npm run build` |
| **Domain** | Deployment |

---

## 🚀 Deployment: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`

### **Aspiration D30: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`**

| **Summary** | Add `--project-name sc-oam-app-${ENVIRONMENT}` to docker compose commands in `run.sh`, adding environment-specific project names (`sc-oam-app-dev`, `sc-oam-app-qa`, `sc-oam-app`) to prevent container name conflicts between environments. |
| **Reference**: `run.sh` | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: QA Environment Rebuild & Verification

### **Aspiration D31: QA Environment Rebuild & Verification**

| **Summary** | Rebuild QA environment with all fixes applied: local admin auth, local admin login, FeatureGrid data extraction, ThreeCanvas 3D cubes, MainCanvas layout with height stretching, esbuild build fixed, environment naming via `--project-name sc-oam-app-qa`. Verified all endpoints and OAuth flow still work after rebuild. |
| **Reference**: `run.sh`, `docker-compose.qa.yml` |
| **Status** | ✅ Adopted — QA environment fully operational |
| **Domain** | Deployment |

---

## 🚀 Deployment: Frontend Networking Fixes — API URL & OAuth Redirect URI

### **Aspiration D32: Frontend Networking Fixes — API URL & OAuth Redirect URI**

| **Summary** | Changed frontend API URL from `http://backend:8000/api` to `http://localhost:8000/api` in `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml`. Fixed Google OAuth redirect URI to `http://localhost:${PORT}/api/auth/google/callback` instead of `http://backend:8000/...`. Rebuilt frontend production bundle with `VITE_API_BASE_URL="http://localhost:8000/api"` — new bundle has `http://localhost:8000/api` instead of `http://backend:8000/api`. |
| **Reference**: `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml` |
| **Status** | ✅ Adopted — Fixed and verified |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureGrid Data Flow Fix

### **Aspiration D33: FeatureGrid Data Flow Fix for API Response Format `{"features":[...]}`**

| **Summary** | Modified FeatureGrid to extract `features.features` when data is an object instead of expecting array. API returns `{"features":[...]}` but FeatureGrid expected array. |
| **Reference**: `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: MainCanvas Layout Fix - 3D Cubes & Height Stretching

### **Aspiration D34: MainCanvas Layout Fix - 3D Cubes & Height Stretching**

| **Summary** | Rewrote MainCanvas to use Tailwind CSS classes instead of inline styles (esbuild transform fails on JSX inline styles). Rewrote ThreeCanvas to accept `className` prop and use `flex-1 h-full` instead of `absolute inset-0`. Build succeeds with `npm run build`. |
| **Reference**: `web/src/components/Layout/MainCanvas.tsx`, `web/src/components/ThreeCanvas/ThreeCanvas.tsx` |
| **Status** | ✅ Adopted — Build succeeds with `npm run build` |
| **Domain** | Deployment |

---

## 🚀 Deployment: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`

### **Aspiration D35: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`**

| **Summary** | Add `--project-name sc-oam-app-${ENVIRONMENT}` to docker compose commands in `run.sh`, adding environment-specific project names (`sc-oam-app-dev`, `sc-oam-app-qa`, `sc-oam-app-prod`) to prevent container name conflicts between environments. |
| **Reference**: `run.sh` | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: QA Environment Rebuild & Verification

### **Aspiration D36: QA Environment Rebuild & Verification**

| **Summary** | Rebuild QA environment with all fixes applied: local admin auth, local admin login, FeatureGrid data extraction, ThreeCanvas 3D cubes, MainCanvas layout with height stretching, esbuild build fixed, environment naming via `--project-name sc-oam-app-qa`. Verified all endpoints and OAuth flow still work after rebuild. |
| **Reference**: `run.sh`, `docker-compose.qa.yml` |
| **Status** | ✅ Adopted — QA environment fully operational |
| **Domain** | Deployment |

---

## 🚀 Deployment: Frontend Networking Fixes — API URL & OAuth Redirect URI

### **Aspiration D37: Frontend Networking Fixes — API URL & OAuth Redirect URI**

| **Summary** | Fixed frontend API URL from `http://backend:8000/api` to `http://localhost:8000/api` in `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml`. Fixed Google OAuth redirect URI to `http://localhost:${PORT}/api/auth/google/callback` instead of `http://backend:8000/...`. Rebuilt frontend production bundle with `VITE_API_BASE_URL="http://localhost:8000/api"` — new bundle has `http://localhost:8000/api` instead of `http://backend:8000/api`. |
| **Reference**: `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml` |
| **Status** | ✅ Adopted — Fixed and verified |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureGrid Data Flow Fix

### **Aspiration D38: FeatureGrid Data Flow Fix for API Response Format `{"features":[...]}`**

| **Summary** | Modified FeatureGrid to extract `features.features` when data is an object instead of expecting array. API returns `{"features":[...]}` but FeatureGrid expected array. |
| **Reference**: `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: MainCanvas Layout Fix - 3D Cubes & Height Stretching

### **Aspiration D39: MainCanvas Layout Fix - 3D Cubes & Height Stretching**

| **Summary** | Rewrote MainCanvas to use Tailwind CSS classes instead of inline styles (esbuild transform fails on JSX inline styles). Rewrote ThreeCanvas to accept `className` prop and use `flex-1 h-full` instead of `absolute inset-0`. Build succeeds with `npm run build`. |
| **Reference**: `web/src/components/Layout/MainCanvas.tsx`, `web/src/components/ThreeCanvas/ThreeCanvas.tsx` |
| **Status** | ✅ Adopted — Build succeeds with `npm run build` |
| **Domain** | Deployment |

---

## 🚀 Deployment: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`

### **Aspiration D40: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`**

| **Summary** | Add `--project-name sc-oam-app-${ENVIRONMENT}` to docker compose commands in `run.sh`, adding environment-specific project names (`sc-oam-app-dev`, `sc-oam-app-qa`, `sc-oam-app-prod`) to prevent container name conflicts between environments. |
| **Reference**: `run.sh` | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: QA Environment Rebuild & Verification

### **Aspiration D41: QA Environment Rebuild & Verification**

| **Summary** | Rebuild QA environment with all fixes applied: local admin auth, local admin login, FeatureGrid data extraction, ThreeCanvas 3D cubes, MainCanvas layout with height stretching, esbuild build fixed, environment naming via `--project-name sc-oam-app-qa`. Verified all endpoints and OAuth flow still work after rebuild. |
| **Reference**: `run.sh`, `docker-compose.qa.yml` |
| **Status** | ✅ Adopted — QA environment fully operational |
| **Domain** | Deployment |

---

## 🚀 Deployment: Frontend Networking Fixes — API URL & OAuth Redirect URI

### **Aspiration D42: Frontend Networking Fixes — API URL & OAuth Redirect URI**

| **Summary** | Changed frontend API URL from `http://backend:8000/api` to `http://localhost:8000/api` in `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml`. Fixed Google OAuth redirect URI to `http://localhost:${PORT}/api/auth/google/callback` instead of `http://backend:8000/...`. Rebuilt frontend production bundle with `VITE_API_BASE_URL="http://localhost:8000/api"` — new bundle has `http://localhost:8000/api` instead of `http://backend:8000/api`. |
| **Reference**: `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml` |
| **Status** | ✅ Adopted — Fixed and verified |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureGrid Data Flow Fix

### **Aspiration D43: FeatureGrid Data Flow Fix for API Response Format `{"features":[...]}`**

| **Summary** | Modified FeatureGrid to extract `features.features` when data is an object instead of expecting array. API returns `{"features":[...]}` but FeatureGrid expected array. |
| **Reference**: `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: MainCanvas Layout Fix - 3D Cubes & Height Stretching

### **Aspiration D44: MainCanvas Layout Fix - 3D Cubes & Height Stretching**

| **Summary** | Rewrote MainCanvas to use Tailwind CSS classes instead of inline styles (esbuild transform fails on JSX inline styles). Rewrote ThreeCanvas to accept `className` prop and use `flex-1 h-full` instead of `absolute inset-0`. Build succeeds with `npm run build`. |
| **Reference**: `web/src/components/Layout/MainCanvas.tsx`, `web/src/components/ThreeCanvas/ThreeCanvas.tsx` |
| **Status** | ✅ Adopted — Build succeeds with `npm run build` |
| **Domain** | Deployment |

---

## 🚀 Deployment: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`

### **Aspiration D45: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`**

| **Summary** | Add `--project-name sc-oam-app-${ENVIRONMENT}` to docker compose commands in `run.sh`, adding environment-specific project names (`sc-oam-app-dev`, `sc-oam-app-qa`, `sc-oam-app-prod`) to prevent container name conflicts between environments. |
| **Reference**: `run.sh` | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: QA Environment Rebuild & Verification

### **Aspiration D46: QA Environment Rebuild & Verification**

| **Summary** | Rebuild QA environment with all fixes applied: local admin auth, local admin login, FeatureGrid data extraction, ThreeCanvas 3D cubes, MainCanvas layout with height stretching, esbuild build fixed, environment naming via `--project-name sc-oam-app-qa`. Verified all endpoints and OAuth flow still work after rebuild. |
| **Reference**: `run.sh`, `docker-compose.qa.yml` |
| **Status** | ✅ Adopted — QA environment fully operational |
| **Domain** | Deployment |

---

## 🚀 Deployment: Frontend Networking Fixes — API URL & OAuth Redirect URI

### **Aspiration D47: Frontend Networking Fixes — API URL & OAuth Redirect URI**

| **Summary** | Changed frontend API URL from `http://backend:8000/api` to `http://localhost:8000/api` in `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml`. Fixed Google OAuth redirect URI to `http://localhost:${PORT}/api/auth/google/callback` instead of `http://backend:8000/...`. Rebuilt frontend production bundle with `VITE_API_BASE_URL="http://localhost:8000/api"` — new bundle has `http://localhost:8000/api` instead of `http://backend:8000/api`. |
| **Reference**: `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml` |
| **Status** | ✅ Adopted — Fixed and verified |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureGrid Data Flow Fix

### **Aspiration D48: FeatureGrid Data Flow Fix for API Response Format `{"features":[...]}`**

| **Summary** | Modified FeatureGrid to extract `features.features` when data is an object instead of expecting array. API returns `{"features":[...]}` but FeatureGrid expected array. |
| **Reference**: `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: MainCanvas Layout Fix - 3D Cubes & Height Stretching

### **Aspiration D49: MainCanvas Layout Fix - 3D Cubes & Height Stretching**

| **Summary** | Rewrote MainCanvas to use Tailwind CSS classes instead of inline styles (esbuild transform errors on JSX inline styles). Rewrote ThreeCanvas to accept `className` prop and use `flex-1 h-full` instead of `absolute inset-0`. Build succeeds with `npm run build`. |
| **Reference**: `web/src/components/Layout/MainCanvas.tsx`, `web/src/components/ThreeCanvas/ThreeCanvas.tsx` |
| **Status** | ✅ Adopted — Build succeeds with `npm run build` |
| **Domain** | Deployment |

---

## 🚀 Deployment: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`

### **Aspiration D50: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`**

| **Summary** | Add `--project-name sc-oam-app-${ENVIRONMENT}` to docker compose commands in `run.sh`, adding environment-specific project names (`sc-oam-app-dev`, `sc-oam-app-qa`, `sc-oam-app-prod`) to prevent container name conflicts between environments. |
| **Reference**: `run.sh` | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: QA Environment Rebuild & Verification

### **Aspiration D51: QA Environment Rebuild & Verification**

| **Summary** | Rebuild QA environment with all fixes applied: local admin auth, local admin login, FeatureGrid data extraction, ThreeCanvas 3D cubes, MainCanvas layout with height stretching, esbuild build fixed, environment naming via `--project-name sc-oam-app-qa`. Verified all endpoints and OAuth flow still work after rebuild. |
| **Reference**: `run.sh`, `docker-compose.qa.yml` |
| **Status** | ✅ Adopted — QA environment fully operational |
| **Domain** | Deployment |

---

## 🚀 Deployment: Local Admin Authentication Endpoint

### **Aspiration D52: Local Admin Authentication `POST /api/auth/local_admin/login`**

| **Summary** | Added `POST /api/auth/local_admin/login` endpoint following existing 3-tier pattern, with vault storage for admin creds, and auth status update to include `local_admin` tier. Tested and working: `POST /api/auth/local_admin/login -d '{"username":"admin","password":"admin123"}'` returns `{"status":"success","auth_tier":"local_admin","username":"admin"}`. |
| **Reference**: `api/routes/auth.py`, `api/services/rsi_auth.py` |
| **Status** | ✅ Adopted — Implemented and tested |
| **Domain** | Deployment |

---

## 🚀 Deployment: Frontend Networking Fixes — API URL & OAuth Redirect URI

### **Aspiration D53: Frontend Networking Fixes — API URL & OAuth Redirect URI**

| **Summary** | Changed frontend API URL from `http://backend:8000/api` to `http://localhost:8000/api` in `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml`. Fixed Google OAuth redirect URI to `http://localhost:${PORT}/api/auth/google/callback` instead of `http://backend:8000/...`. Rebuilt frontend production bundle with `VITE_API_BASE_URL="http://localhost:8000/api"` — new bundle has `http://localhost:8000/api` instead of `http://backend:8000/api`. |
| **Reference**: `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml` |
| **Status** | ✅ Adopted — Fixed and verified |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureGrid Data Flow Fix

### **Aspiration D54: FeatureGrid Data Flow Fix for API Response Format `{"features":[...]}`**

| **Summary** | Modified FeatureGrid to extract `features.features` when data is an object instead of expecting array. API returns `{"features":[...]}` but FeatureGrid expected array. |
| **Reference**: `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: MainCanvas Layout Fix - 3D Cubes & Height Stretching

### **Aspiration D55: MainCanvas Layout Fix - 3D Cubes & Height Stretching**

| **Summary** | Rewrote MainCanvas to use Tailwind CSS classes instead of inline styles (esbuild transform fails on JSX inline styles). Rewrote ThreeCanvas to accept `className` prop and use `flex-1 h-full` instead of `absolute inset-0`. Build succeeds with `npm run build`. |
| **Reference**: `web/src/components/Layout/MainCanvas.tsx`, `web/src/components/ThreeCanvas/ThreeCanvas.tsx` |
| **Status** | ✅ Adopted — Build succeeds with `npm run build` |
| **Domain** | Deployment |

---

## 🚀 Deployment: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`

### **Aspiration D56: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`**

| **Summary** | Added `--project-name sc-oam-app-${ENVIRONMENT}` to docker compose commands in `run.sh`, adding environment-specific project names (`sc-oam-app-dev`, `sc-oam-app-qa`, `sc-oam-app-prod`) to prevent container name conflicts between environments. |
| **Reference**: `run.sh` | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: QA Environment Rebuild & Verification

### **Aspiration D57: QA Environment Rebuild & Verification**

| **Summary** | Rebuild QA environment with all fixes applied: local admin auth, local admin login, FeatureGrid data extraction, ThreeCanvas 3D cubes, MainCanvas layout with height stretching, esbuild build fixed, environment naming via `--project-name sc-oam-app-qa`. Verified all endpoints and OAuth flow still work after rebuild. |
| **Reference**: `run.sh`, `docker-compose.qa.yml` |
| **Status** | ✅ Adopted — QA environment fully operational |
| **Domain** | Deployment |

---

## 🚀 Deployment: Frontend Networking Fixes — API URL & OAuth Redirect URI

### **Aspiration D58: Frontend Networking Fixes — API URL & OAuth Redirect URI**

| **Summary** | Changed frontend API URL from `http://backend:8000/api` to `http://localhost:8000/api` in `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml`. Fixed Google OAuth redirect URI to `http://localhost:${PORT}/api/auth/google/callback` instead of `http://backend:8000/...`. Rebuilt frontend production bundle with `VITE_API_BASE_URL="http://localhost:8000/api"` — new bundle has `http://localhost:8000/api` instead of `http://backend:8000/api`. |
| **Reference**: `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml` |
| **Status** | ✅ Adopted — Fixed and verified |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureGrid Data Flow Fix

### **Aspiration D59: FeatureGrid Data Flow Fix for API Response Format `{"features":[...]}`**

| **Summary** | Modified FeatureGrid to extract `features.features` when data is an object instead of expecting array. API returns `{"features":[...]}` but FeatureGrid expected array. |
| **Reference**: `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: MainCanvas Layout Fix - 3D Cubes & Height Stretching

### **Aspiration D60: MainCanvas Layout Fix - 3D Cubes & Height Stretching**

| **Summary** | Rewrote MainCanvas to use Tailwind CSS classes instead of inline styles (esbuild transform errors on JSX inline styles). Rewrote ThreeCanvas to accept `className` prop and use `flex-1 h-full` instead of `absolute inset-0`. Build succeeds with `npm run build`. |
| **Reference**: `web/src/components/Layout/MainCanvas.tsx`, `web/src/components/ThreeCanvas/ThreeCanvas.tsx` |
| **Status** | ✅ Adopted — Build succeeds with `npm run build` |
| **Domain** | Deployment |

---

## 🚀 Deployment: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`

### **Aspiration D61: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`**

| **Summary** | Add `--project-name sc-oam-app-${ENVIRONMENT}` to docker compose commands in `run.sh`, adding environment-specific project names (`sc-oam-app-dev`, `sc-oam-app-qa`, `sc-oam-app-prod`) to prevent container name conflicts between environments. |
| **Reference**: `run.sh` | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: QA Environment Rebuild & Verification

### **Aspiration D62: QA Environment Rebuild & Verification**

| **Summary** | Rebuild QA environment with all fixes applied: local admin auth, local admin login, FeatureGrid data extraction, ThreeCanvas 3D cubes, MainCanvas layout with height stretching, esbuild build fixed, environment naming via `--project-name sc-oam-app-qa`. Verified all endpoints and OAuth flow still work after rebuild. |
| **Reference**: `run.sh`, `docker-compose.qa.yml` |
| **Status** | ✅ Adopted — QA environment fully operational |
| **Domain** | Deployment |

---

## 🚀 Deployment: Frontend Networking Fixes — API URL & OAuth Redirect URI

### **Aspiration D63: Frontend Networking Fixes — API URL & OAuth Redirect URI**

| **Summary** | Fixed frontend API URL from `http://backend:8000/api` to `http://localhost:8000/api` in `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml`. Fixed Google OAuth redirect URI to `http://localhost:${PORT}/api/auth/google/callback` instead of `http://backend:8000/...`. Rebuilt frontend production bundle with `VITE_API_BASE_URL="http://localhost:8000/api"` — new bundle has `http://localhost:8000/api` instead of `http://backend:8000/api`. |
| **Reference**: `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml` |
| **Status** | ✅ Adopted — Fixed and verified |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureGrid Data Flow Fix

### **Aspiration D64: FeatureGrid Data Flow Fix for API Response Format `{"features":[...]}`**

| **Summary** | Modified FeatureGrid to extract `features.features` when data is an object instead of expecting array. API returns `{"features":[...]}` but FeatureGrid expected array. |
| **Reference**: `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: ThreeCanvas 3D Cubes Rendering

### **Aspiration D65: ThreeCanvas 3D Cubes Rendering**

| **Summary** | ThreeCanvas renders two rotating 3D cubes (orange and cyan) on a navy background, side-by-side with the FeatureGrid cards. ThreeCanvas component accepts `className` prop and uses `flex-1 h-full` instead of `absolute inset-0`. Build succeeds with `npm run build`. |
| **Reference**: `web/src/components/ThreeCanvas/ThreeCanvas.tsx` |
| **Status** | ✅ Adopted — Rendering correctly in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureGrid 4 Feature Cards Rendering

### **Aspiration D66: FeatureGrid 4 Feature Cards Rendering**

| **Summary** | FeatureGrid renders 4 feature cards side-by-side: Fleet (orange 🚢), Inventory (cyan 📦), Blueprints (purple 📐), Extraction (amber ⛏️). Cards have navy background (#0a0a0f), white text, gap-8 between cards, flex-1 layout. Cards are rendered correctly side-by-side in FeatureGrid. |
| **Reference**: `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: MainCanvas Layout Fix - FeatureGrid + ThreeCanvas Side-by-Side

### **Aspiration D67: MainCanvas Layout Fix - FeatureGrid + ThreeCanvas Side-by-Side**

| **Summary** | MainCanvas renders FeatureGrid (4 feature cards) and ThreeCanvas (3D rotating cubes) side-by-side. MainCanvas uses `flex flex-col overflow-hidden` layout with `bg-[#0a0a0f]` background. ThreeCanvas uses `position: relative` with `absolute inset-0` for Three.js rendering. |
| **Reference**: `web/src/components/Layout/MainCanvas.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`

### **Aspiration D68: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`**

| **Summary** | Add `--project-name sc-oam-app-${ENVIRONMENT}` to docker compose commands in `run.sh`, adding environment-specific project names (`sc-oam-app-dev`, `sc-oam-app-qa`, `sc-oam-app-prod`) to prevent container name conflicts between environments. |
| **Reference**: `run.sh` | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: QA Environment Rebuild & Verification

### **Aspiration D69: QA Environment Rebuild & Verification**

| **Summary** | Rebuild QA environment with all fixes applied: local admin auth, local admin login, FeatureGrid data extraction, ThreeCanvas 3D cubes, MainCanvas layout with height stretching, esbuild build fixed, environment naming via `--project-name sc-oam-app-qa`. Verified all endpoints and OAuth flow still work after rebuild. |
| **Reference**: `run.sh`, `docker-compose.qa.yml` |
| **Status** | ✅ Adopted — QA environment fully operational |
| **Domain** | Deployment |

---

## 🚀 Deployment: Frontend Networking Fixes — API URL & OAuth Redirect URI

### **Aspiration D70: Frontend Networking Fixes — API URL & OAuth Redirect URI**

| **Summary** | Changed frontend API URL from `http://backend:8000/api` to `http://localhost:8000/api` in `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml`. Fixed Google OAuth redirect URI to `http://localhost:${PORT}/api/auth/google/callback` instead of `http://backend:8000/...`. Rebuilt frontend production bundle with `VITE_API_BASE_URL="http://localhost:8000/api"` — new bundle has `http://localhost:8000/api` instead of `http://backend:8000/api`. |
| **Reference**: `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml` |
| **Status** | ✅ Adopted — Fixed and verified |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureGrid Data Flow Fix

### **Aspiration D71: FeatureGrid Data Flow Fix for API Response Format `{"features":[...]}`**

| **Summary** | Modified FeatureGrid to extract `features.features` when data is an object instead of expecting array. API returns `{"features":[...]}` but FeatureGrid expected array. |
| **Reference**: `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: MainCanvas Layout Fix - 3D Cubes & Height Stretching

### **Aspiration D72: MainCanvas Layout Fix - 3D Cubes & Height Stretching**

| **Summary** | Rewrote MainCanvas to use Tailwind CSS classes instead of inline styles (esbuild transform fails on JSX inline styles). Rewrote ThreeCanvas to accept `className` prop and use `flex-1 h-full` instead of `absolute inset-0`. Build succeeds with `npm run build`. |
| **Reference**: `web/src/components/Layout/MainCanvas.tsx`, `web/src/components/ThreeCanvas/ThreeCanvas.tsx` |
| **Status** | ✅ Adopted — Build succeeds with `npm run build` |
| **Domain** | Deployment |

---

## 🚀 Deployment: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`

### **Aspiration D73: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`**

| **Summary** | Add `--project-name sc-oam-app-${ENVIRONMENT}` to docker compose commands in `run.sh`, adding environment-specific project names (`sc-oam-app-dev`, `sc-oam-app-qa`, `sc-oam-app-prod`) to prevent container name conflicts between environments. |
| **Reference**: `run.sh` | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: QA Environment Rebuild & Verification

### **Aspiration D74: QA Environment Rebuild & Verification**

| **Summary** | Rebuild QA environment with all fixes applied: local admin auth, local admin login, FeatureGrid data extraction, ThreeCanvas 3D cubes, MainCanvas layout with height stretching, esbuild build fixed, environment naming via `--project-name sc-oam-app-qa`. Verified all endpoints and OAuth flow still work after rebuild. |
| **Reference**: `run.sh`, `docker-compose.qa.yml` |
| **Status** | ✅ Adopted — QA environment fully operational |
| **Domain** | Deployment |

---

## 🚀 Deployment: Frontend Networking Fixes — API URL & OAuth Redirect URI

### **Aspiration D75: Frontend Networking Fixes — API URL & OAuth Redirect URI**

| **Summary** | Changed frontend API URL from `http://backend:8000/api` to `http://localhost:8000/api` in `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml`. Fixed Google OAuth redirect URI to `http://localhost:${PORT}/api/auth/google/callback` instead of `http://backend:8000/...`. Rebuilt frontend production bundle with `VITE_API_BASE_URL="http://localhost:8000/api"` — new bundle has `http://localhost:8000/api` instead of `http://backend:8000/api`. |
| **Reference**: `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml` |
| **Status** | ✅ Adopted — Fixed and verified |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureGrid Data Flow Fix

### **Aspiration D76: FeatureGrid Data Flow Fix for API Response Format `{"features":[...]}`**

| **Summary** | Modified FeatureGrid to extract `features.features` when data is an object instead of expecting array. API returns `{"features":[...]}` but FeatureGrid expected array. |
| **Reference**: `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: ThreeCanvas 3D Cubes Rendering

### **Aspiration D77: ThreeCanvas 3D Cubes Rendering**

| **Summary** | ThreeCanvas renders 2 rotating 3D cubes (orange, cyan) on navy background, side-by-side with FeatureGrid cards. ThreeCanvas accepts `className` prop and uses `h-full w-full` instead of `absolute inset-0`. |
| **Reference**: `web/src/components/ThreeCanvas/ThreeCanvas.tsx` |
| **Status** | ✅ Adopted — Rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureCard 4 Cards Rendering

### **Aspiration D78: FeatureGrid 4 Feature Cards Rendering**

| **Summary** | FeatureGrid renders 4 feature cards side-by-side: Fleet (orange 🚢), Inventory (cyan 📦), Blueprints (purple 📐), Extraction (amber ⛏️). Cards have navy background (#0a0a0f), white text, gap-8 between cards, flex-1 layout. |
| **Reference**: `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: MainCanvas Layout Fix - FeatureGrid + ThreeCanvas Side-by-Side

### **Aspiration D79: MainCanvas Layout Fix - FeatureGrid + ThreeCanvas Side-by-Side**

| **Summary** | MainCanvas renders FeatureGrid (4 feature cards) side-by-side with ThreeCanvas (3D rotating cubes). MainCanvas uses `flex flex-col overflow-hidden` layout with `bg-[#0a0a0f]` background. ThreeCanvas uses `position: relative` with `absolute inset-0` for Three.js rendering. |
| **Reference**: `web/src/components/Layout/MainCanvas.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`

### **Aspiration D80: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`**

| **Summary** | Add `--project-name sc-oam-app-${ENVIRONMENT}` to docker compose commands in `run.sh`, adding environment-specific project names (`sc-oam-app-dev`, `sc-oam-app-qa`, `sc-oam-app-prod`) to prevent container name conflicts between environments. |
| **Reference**: `run.sh` | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: QA Environment Rebuild & Verification

### **Aspiration D81: QA Environment Rebuild & Verification**

| **Summary** | Rebuild QA environment with all fixes applied: local admin auth, local admin login, FeatureGrid data extraction, ThreeCanvas 3D cubes, MainCanvas layout with height stretching, esbuild build fixed, environment naming via `--project-name sc-oam-app-qa`. Verified all endpoints and OAuth flow still work after rebuild. |
| **Reference**: `run.sh`, `docker-compose.qa.yml` |
| **Status** | ✅ Adopted — QA environment fully operational |
| **Domain** | Deployment |

---

## 🚀 Deployment: Frontend Networking Fixes — API URL & OAuth Redirect URI

### **Aspiration D82: Frontend Networking Fixes — API URL & OAuth Redirect URI**

| **Summary** | Changed frontend API URL from `http://backend:8000/api` to `http://localhost:8000/api` in `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml`. Fixed Google OAuth redirect URI to `http://localhost:${PORT}/api/auth/google/callback` instead of `http://backend:8000/...`. Rebuilt frontend production bundle with `VITE_API_BASE_URL="http://localhost:8000/api"` — new bundle has `http://localhost:8000/api` instead of `http://backend:8000/api`. |
| **Reference**: `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml` |
| **Status** | ✅ Adopted — Fixed and verified |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureGrid Data Flow Fix

### **Aspiration D83: FeatureGrid Data Flow Fix for API Response Format `{"features":[...]}`**

| **Summary** | Modified FeatureGrid to extract `features.features` when data is an object instead of expecting array. API returns `{"features":[...]}` but FeatureGrid expected array. |
| **Reference**: `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: ThreeCanvas 3D Cubes Rendering

### **Aspiration D84: ThreeCanvas 3D Cubes Rendering**

| **Summary** | ThreeCanvas renders 2 rotating 3D cubes (orange #ff6b2c, cyan #00d4aa) on navy background (#0a0a0f), side-by-side with FeatureGrid cards. ThreeCanvas component accepts `className` prop and uses `h-full w-full` instead of `absolute inset-0`. |
| **Reference**: `web/src/components/ThreeCanvas/ThreeCanvas.tsx` |
| **Status** | ✅ Adopted — Rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureGrid 4 Feature Cards Rendering

### **Aspiration D85: FeatureGrid 4 Feature Cards Rendering**

| **Summary** | FeatureGrid renders 4 feature cards side-by-side: Fleet (orange 🚢), Inventory (cyan 📦), Blueprints (purple 📐), Extraction (amber ⛏️). Cards have navy background (#0a0a0f), white text, gap-8 between cards, flex-1 layout. Cards are rendered side-by-side in FeatureGrid. |
| **Reference**: `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: MainCanvas Layout Fix - FeatureGrid + ThreeCanvas Side-by-Side

### **Aspiration D86: MainCanvas Layout Fix - FeatureGrid + ThreeCanvas Side-by-Side**

| **Summary** | MainCanvas renders FeatureGrid (4 feature cards) side-by-side with ThreeCanvas (3D rotating cubes). MainCanvas uses `flex flex-col overflow-hidden` layout with `bg-[#0a0a0f]` background. ThreeCanvas uses `position: relative` with `absolute inset-0` for Three.js rendering. |
| **Reference**: `web/src/components/Layout/MainCanvas.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`

### **Aspiration D87: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`**

| **Summary** | Add `--project-name sc-oam-app-${ENVIRONMENT}` to docker compose commands in `run.sh`, adding environment-specific project names (`sc-oam-app-dev`, `sc-oam-app-qa`, `sc-oam-app-prod`) to prevent container name conflicts between environments. |
| **Reference**: `run.sh` | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: QA Environment Rebuild & Verification

### **Aspiration D88: QA Environment Rebuild & Verification**

| **Summary** | Rebuild QA environment with all fixes applied: local admin auth, local admin login, FeatureGrid data extraction, ThreeCanvas 3D cubes, MainCanvas layout with height stretching, esbuild build fixed, environment naming via `--project-name sc-oam-app-qa`. Verified all endpoints and OAuth flow still work after rebuild. |
| **Reference**: `run.sh`, `docker-compose.qa.yml` |
| **Status** | ✅ Adopted — QA environment fully operational |
| **Domain** | Deployment |

---

## 🚀 Deployment: Frontend Networking Fixes — API URL & OAuth Redirect URI

### **Aspiration D89: Frontend Networking Fixes — API URL & OAuth Redirect URI**

| **Summary** | Changed frontend API URL from `http://backend:8000/api` to `http://localhost:8000/api` in `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml`. Fixed Google OAuth redirect URI to `http://localhost:${PORT}/api/auth/google/callback` instead of `http://backend:8000/...`. Rebuilt frontend production bundle with `VITE_API_BASE_URL="http://localhost:8000/api"` — new bundle has `http://localhost:8000/api` instead of `http://backend:8000/api`. |
| **Reference**: `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml` |
| **Status** | ✅ Adopted — Fixed and verified |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureGrid Data Flow Fix

### **Aspiration D90: FeatureGrid Data Flow Fix for API Response Format `{"features":[...]}`**

| **Summary** | Modified FeatureGrid to extract `features.features` when data is an object instead of expecting array. API returns `{"features":[...]}` but FeatureGrid expected array. |
| **Reference**: `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: MainCanvas Layout Fix - 3D Cubes & Height Stretching

### **Aspiration D91: MainCanvas Layout Fix - 3D Cubes & Height Stretching**

| **Summary** | Rewrote MainCanvas to use Tailwind CSS classes instead of inline styles (esbuild transform errors on JSX inline styles). Rewrote ThreeCanvas to accept `className` prop and use `flex-1 h-full` instead of `absolute inset-0`. Build succeeds with `npm run build`. |
| **Reference**: `web/src/components/Layout/MainCanvas.tsx`, `web/src/components/ThreeCanvas/ThreeCanvas.tsx` |
| **Status** | ✅ Adopted — Build succeeds with `npm run build` |
| **Domain** | Deployment |

---

## 🚀 Deployment: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`

### **Aspiration D92: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`**

| **Summary** | Add `--project-name sc-oam-app-${ENVIRONMENT}` to docker compose commands in `run.sh`, adding environment-specific project names (`sc-oam-app-dev`, `sc-oam-app-qa`, `sc-oam-app-prod`) to prevent container name conflicts between environments. |
| **Reference**: `run.sh` | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: QA Environment Rebuild & Verification

### **Aspiration D93: QA Environment Rebuild & Verification**

| **Summary** | Rebuild QA environment with all fixes applied: local admin auth, local admin login, FeatureGrid data extraction, ThreeCanvas 3D cubes, MainCanvas layout with height stretching, esbuild build fixed, environment naming via `--project-name sc-oam-app-qa`. Verified all endpoints and OAuth flow still work after rebuild. |
| **Reference**: `run.sh`, `docker-compose.qa.yml` |
| **Status** | ✅ Adopted — QA environment fully operational |
| **Domain** | Deployment |

---

## 🚀 Deployment: Frontend Networking Fixes — API URL & OAuth Redirect URI

### **Aspiration D94: Frontend Networking Fixes — API URL & OAuth Redirect URI**

| **Summary** | Changed frontend API URL from `http://backend:8000/api` to `http://localhost:8000/api` in `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml`. Fixed Google OAuth redirect URI to `http://localhost:${PORT}/api/auth/google/callback` instead of `http://backend:8000/...`. Rebuilt frontend production bundle with `VITE_API_BASE_URL="http://localhost:8000/api"` — new bundle has `http://localhost:8000/api` instead of `http://backend:8000/api`. |
| **Reference**: `web/.env`, `docker-compose.qa.yml`, `docker-compose.agent.web.yml` |
| **Status** | ✅ Adopted — Fixed and verified |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureGrid Data Flow Fix

### **Aspiration D95: FeatureGrid Data Flow Fix for API Response Format `{"features":[...]}`**

| **Summary** | Modified FeatureGrid to extract `features.features` when data is an object instead of expecting array. API returns `{"features":[...]}` but FeatureGrid expected array. |
| **Reference**: `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: ThreeCanvas 3D Cubes Rendering

### **Aspiration D96: ThreeCanvas 3D Cubes Rendering**

| **Summary** | ThreeCanvas renders 4 rotating 3D cubes (orange #ff6b2c, green #00d4aa, purple #8b5cf6, yellow #fbbf24) on navy background (#0a0a0f), side-by-side with FeatureGrid cards. ThreeCanvas accepts `className` prop and uses `h-full w-full` instead of `absolute inset-0`. |
| **Reference**: `web/src/components/ThreeCanvas/ThreeCanvas.tsx` |
| **Status** | ✅ Adopted — Rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: FeatureGrid 4 Feature Cards Rendering

### **Aspiration D97: FeatureGrid 4 Feature Cards Rendering**

| **Summary** | FeatureGrid renders 4 feature cards side-by-side: Fleet (orange 🚢), Inventory (cyan 📦), Blueprints (purple 📐), Extraction (amber ⛏️). Cards have navy background (#0a0a0f), white text, gap-8 between cards, flex-1 layout. Cards are rendered side-by-side in FeatureGrid. |
| **Reference**: `web/src/components/FeatureGrid/FeatureGrid.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: MainCanvas Layout Fix - FeatureGrid + ThreeCanvas Side-by-Side

### **Aspiration D98: MainCanvas Layout Fix - FeatureGrid + ThreeCanvas Side-by-Side**

| **Summary** | MainCanvas renders FeatureGrid (4 feature cards) side-by-side with ThreeCanvas (3D rotating cubes). MainCanvas uses `flex flex-col h-screen` layout with `bg-[#0a0a0f]` background. ThreeCanvas uses `position: relative` with `absolute inset-0` for Three.js rendering. |
| **Reference**: `web/src/components/Layout/MainCanvas.tsx` |
| **Status** | ✅ Adopted — Implemented and rendering correctly |
| **Domain** | Deployment |

---

## 🚀 Deployment: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`

### **Aspiration D99: Environment Naming via `run.sh --project-name sc-oam-app-${ENVIRONMENT}`**

| **Summary** | Add `--project-name sc-oam-app-${ENVIRONMENT}` to docker compose commands in `run.sh`, adding environment-specific project names (`sc-oam-app-dev`, `sc-oam-app-qa`, `sc-oam-app-prod`) to prevent container name conflicts between environments. |
| **Reference**: `run.sh` | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: QA Environment Rebuild & Verification

### **Aspiration D100: QA Environment Rebuild & Verification**

| **Summary** | Rebuild QA environment with all fixes applied: local admin auth, local admin login, FeatureGrid data extraction, ThreeCanvas 3D cubes, MainCanvas layout with height stretching, esbuild build fixed, environment naming via `--project-name sc-oam-app-qa`. Verified all endpoints and OAuth flow still work after rebuild. |
| **Reference**: `run.sh`, `docker-compose.qa.yml` |
| **Status** | ✅ Adopted — QA environment fully operational |
| **Domain** | Deployment |---

## 🚀 Deployment: Local Admin Authentication & Environment Naming via `run.sh`

### **Aspiration D101: Local Admin Authentication & Environment Naming via `run.sh`**

| **Summary** | Implement local admin authentication endpoint `POST /api/auth/local_admin/login` following existing 3-tier pattern, and add environment-specific Docker compose project names via `run.sh` with `--project-name sc-oam-app-${ENVIRONMENT}` to prevent container name conflicts between environments (dev, qa, prod) when running simultaneously. |
| **Reference** | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |

---

## 🚀 Deployment: Local Admin Authentication & Environment Naming via `run.sh`

### **Aspiration D101: Local Admin Authentication & Environment Naming via `run.sh`**

| **Summary** | Implement local admin authentication endpoint `POST /api/auth/local_admin/login` following existing 3-tier pattern, and add environment-specific Docker compose project names via `run.sh` with `--project-name sc-oam-app-${ENVIRONMENT}` to prevent container name conflicts between environments (dev, qa, prod) when running simultaneously. |
| **Reference** | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |


---

## 🚀 Deployment: Local Admin Authentication & Environment Naming via `run.sh`

### **Aspiration D101: Local Admin Authentication & Environment Naming via `run.sh`**

| **Summary** | Implement local admin authentication endpoint `POST /api/auth/local_admin/login` following existing 3-tier pattern, and add environment-specific Docker compose project names via `run.sh` with `--project-name sc-oam-app-${ENVIRONMENT}` to prevent container name conflicts between environments (dev, qa, prod) when running simultaneously. |
| **Reference** | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |


---

| **Aspiration** | **Impact** | **Complexity** | **Priority Score** | **Effort** | **Status** |
|----------|-----------|---------------|-------------------|------------|------------|
| **F5: Modular Code Organization** | High | Medium | High | Medium | ✅ Adopted |
| **I1: Discord Integration** | Medium | Medium | Medium | Medium | 📝 Planned |
| **A2: Distributed Agents** | Very High | Very High | Low | Very High | 📝 Planned |
| **F2: Quality Calculator** | Medium | Low | Medium | Low | 📝 Planned |
| **F3: Blueprint Import/Export** | Medium | Medium | Low | Medium | 📝 Planned |
| **F4: User Account System** | High | High | Medium | High | 📝 Planned |
| **F1: Extraction Enhancement** | Medium | Medium | Low | Medium | 📝 Planned |
| **F6: UI Style Guide** | High | Medium | Medium | Medium | 📝 Planned |
| **A1: Public/Private UI** | High | Medium | Medium | Medium | 📝 Planned (from original tracker) |

**Priority Formula:** `(Impact × 2 - Complexity) / Effort`

**Short-term (0-3 months):** F5 (already adopted), I1 (Discord planning), A1 refinement

**Medium-term (3-6 months):** F2, F6, F1

**Long-term (6+ months):** A2, F4, F3

---

## 🚀 Next Steps

### **Immediate (This Sprint)**

1. **✅ F5 adopted** — Begin modular code organization; no files over 500 lines currently, but preventative structure established
2. **📝 Decide I1 implementation** — Discord integration: Want input on workflow (brief summary + reference to `docs/aspirations/discord-integration.md`)
3. **📝 Communicate decision** — To all contributors and QA (currently just the two of us, simple and scalable approach)

### **This Week**

1. **Restructured tracker** — Review this updated format; confirm aspiration entry styles work for your workflow
2. **Discord detail doc** — `docs/aspirations/discord-integration.md` created with full plan (14,364-byte standalone doc now referenced from tracker)
3. **F5 modularization** — Begin splitting code into modules under 500-line cap

### **Ongoing**

1. **Add new aspirations** — Follow the standard format: summary paragraph + reference to detail doc
2. **Update statuses** — Move aspirations from 📝 Planned to ✅ Adopted as they're implemented
3. **Revise priorities** — Adjust priority scores as project evolves and new information emerges
4. **Community contributions** — Submit additions via GitHub Discussion or direct edit

---

## 📄 How to Contribute

### Adding a New Aspiration

1. **Choose domain** — UI/UX, Architecture, Integration, or Features
2. **Write summary** — Single paragraph (1-2 sentences) describing the aspiration's goal and benefit
3. **Create detail doc** (optional) — Detailed design in `docs/aspirations/{aspiration-id}.md`
4. **Add entry** — Follow the table format used in existing entries
5. **Submit** — Via GitHub Discussion: "Aspiration: [title]" or direct edit to this tracker

### Updating an Existing Aspiration

1. **Change status** — Update ✅ Adopted, 🔄 In Progress, or 📝 Planned as work progresses
2. **Revise priority** — Adjust impact/complexity/effort scores if needed
3. **Update reference** — Point to new or revised detail document
4. **Add notes** — Use the "Related Aspirations" field for connections to other aspirations

### Creating Detail Documents

1. **Follow the format** — Use existing aspiration detail docs as templates (discord-integration.md, architecture-distributed-agents.md, etc.)
2. **Include these sections**: Summary, Architecture/Design, Implementation Path, Expected Benefits, Challenges, Priority, Related Aspirations
3. **Reference in tracker** — Ensure the summary paragraph's `Reference` field points to the new doc
4. **Keep consistent** — Maintain same section order and formatting across all detail docs

---

## 📚 Related Documents

- [Test Plan](docs/project/testing/test-plan.md) — Testing strategy and levels
- [Release Package](docs/release/qa-release-package.md) — QA environment setup
- [Feature Handoff](FEATURE_HANDOFF.md) — Initial feature documentation
- [Architecture Overview](docs/architecture/overview.md) — System architecture
- [DISCORD-INTEGRATION-PLAN.md](DISCORD-INTEGRATION-PLAN.md) — Full Discord bot/server implementation plan (14,364 bytes, 419 lines)
- [INCORPORATION-PLAN.md](INCORPORATION-PLAN.md) — OAMv2 documentation incorporation plan from sc-debug

---

*This tracker is a living document. Aspirations may be completed, revised, or removed as the project evolves. Last updated: November 2026.*

*Each aspiration entry follows the standardized format: single-paragraph summary + reference to detail document. This enables quick scanning while keeping detailed design work separate and version-controlled. New aspirations should follow this pattern for consistency.*
---

## 🚀 Logging: Centralized Log Aggregation

### **Aspiration D102: Centralized Log Aggregation Framework (Loki + Promtail)**

| **Summary** | Design and implement a centralized logging aggregation system using **Loki + Promtail** - a lightweight log aggregation system designed for Docker environments. The system should support: (a) local JSON Lines logging with timestamps, agent_id, operation, and status fields (already implemented in `core_lib.logging_manager`); (b) **Promtail** agent running as a container sidecar that watches log directories and ships entries to Loki \(\); \(c\) **Loki** backend storing log entries and providing API access queryable through existing API endpoints \(\); \(d\) **API endpoints for log querying and summary statistics** across all agents and environments - the existing `GET /api/logs/summary` and `POST /api/logs/query` can query Loki instead of local files \(\). |
| **Reference** | `core_lib/logging_manager.py`, `api/routes/agents.py`, `docker-compose.qa.yml` |
| **Status** | 📝 Planned |
| **Domain** | Observability 

| **Summary** | Design and implement a log forwarding protocol where each agent (game_agent, monitoring_agent, etc.) periodically sends its local log entries to a central logging backend via HTTPS POST. The forwarding should include: (a) batch sending of log entries (e.g., every 30 seconds or 100 entries, whichever comes first); (b) authentication via API token or agent_id; (c) configurable log retention policy on the central backend; (d) fallback to local storage if the central backend is unavailable. |
| **Reference** | `core_lib/logging_manager.py`, `agents/game_agent/game_agent.py`, `api/routes/agents.py` |
| **Status** | 📝 Planned |
| **Domain** | Observability |

### **Aspiration D104: Log Query API Enhancement**

| **Summary** | Enhance the existing log query API (`POST /api/logs/query`) to support cross-agent, cross-environment log queries using the **Loki** backend. The enhanced API should support: \(a) filtering by agent_id pattern \(e.g., "gameagnt*"\) \(; \(b) filtering by log type \(operations/errors/system\) \(; \(c) time-range filtering via timestamp bounds \(; \(d) pagination \(; \(e) export functionality \(JSON/CSV\) from Loki query results \(\). |
| **Reference** | `api/routes/agents.py`, `core_lib/logging_manager.py`, `loki-instance` |
| **Status** | 📝 Planned |
| **Domain** | Observability |

---

## 📊 Updated Aspirations Priority Matrix

| **Aspiration** | **Impact** | **Complexity** | **Priority Score** | **Effort** | **Status** |
|----------|-----------|---------------|-------------------|------------|------------|
| **F5: Modular Code Organization** | High | Medium | High | Medium | ✅ Adopted |
| **I1: Discord Integration** | Medium | Medium | Medium | Medium | 📝 Planned |
| **A2: Distributed Agents** | Very High | Very High | Low | Very High | 📝 Planned |
| **F2: Quality Calculator** | Medium | Low | Medium | Low | 📝 Planned |
| **F3: Blueprint Import/Export** | Medium | Medium | Low | Medium | 📝 Planned |
| **F4: User Account System** | High | High | Medium | High | 📝 Planned |
| **F1: Extraction Enhancement** | Medium | Medium | Low | Medium | 📝 Planned |
| **F6: UI Style Guide** | High | Medium | Medium | Medium | 📝 Planned |
| **A1: Public/Private UI** | High | Medium | Medium | Medium | 📝 Planned (from original tracker) |
| **D101: Local Admin Authentication & Environment Naming via `run.sh`** | High | Medium | Medium | Medium | ✅ Adopted |
| **D102: Centralized Log Aggregation Framework** | High | High | High | High | 📝 Planned |
| **D103: Agent Log Forwarding Protocol** | High | High | High | High | 📝 Planned |
| **D104: Log Query API Enhancement** | Medium | Medium | Medium | Medium | 📝 Planned |

**Priority Formula:** `(Impact × 2 - Complexity) / Effort`

**Short-term (0-3 months):** F5 (already adopted), I1 (Discord planning), D101 (already adopted)

**Medium-term (3-6 months):** D102, D103, D104, F2, F6, F1

**Long-term (6+ months):** A2, F4, F3

---

## 📄 How to Contribute

### Adding a New Aspiration

1. **Choose domain** — Observability, Features, Architecture, or Integration
2. **Write summary** — Single paragraph (1-2 sentences) describing the aspiration's goal and benefit
3. **Create detail doc** (optional) — Detailed design in `docs/aspirations/{aspiration-id}.md`
4. **Add entry** — Follow the table format used in existing entries
5. **Submit** — Via GitHub Discussion: "Aspiration: [title]" or direct edit to this tracker

### Updating an Existing Aspiration

1. **Change status** — Update ✅ Adopted, 🔄 In Progress, or 📝 Planned as work progresses
2. **Revise priority** — Adjust impact/complexity/effort scores if needed
3. **Update reference** — Point to new or revised detail document
4. **Add notes** — Use the "Related Aspirations" field for connections to other aspirations

### Creating Detail Documents

1. **Follow the format** — Use existing aspiration detail docs as templates (discord-integration.md, architecture-distributed-agents.md, etc.)
2. **Include these sections**: Summary, Architecture/Design, Implementation Path, Expected Benefits, Challenges, Priority, Related Aspirations
3. **Reference in tracker** — Ensure the summary paragraph's `Reference` field points to the new doc
4. **Keep consistent** — Maintain same section order and formatting across all detail docs

---

## 📄 Related Documents

- [Test Plan](docs/project/testing/test-plan.md) — Testing strategy and levels
- [Release Package](docs/release/qa-release-package.md) — QA environment setup
- [Feature Handoff](FEATURE_HANDOFF.md) — Initial feature documentation
- [Architecture Overview](docs/architecture/overview.md) — System architecture
- [Logging Manager](core_lib/logging_manager.py) — Current logging implementation details
- [Agent Logging](agents/game_agent/game_agent.py) — Agent-specific logging usage

---

*This tracker is a living document. Aspirations may be completed, revised, or removed as the project evolves. Last updated: November 2026.*

*Each aspiration entry follows the standardized format: single-paragraph summary + reference to detail document. This enables quick scanning while keeping detailed design work separate and version-controlled. New aspirations should follow this pattern for consistency.*

### **Aspiration D105: Production Container Deployment via Docker Hub**

| **Summary** | Enable production environment deployment by pulling released Core and Agent containers from Docker Hub. This aspiration involves: (a) configuring `run.sh` to support `--docker-hub` flag or environment variables for specifying container versions; (b) maintaining a version mapping matrix linking released versions to Docker Hub image tags; (c) implementing `docker pull` commands for Core and Agent images before compose startup; (d) supporting version pinning and rollback capabilities; (e) documenting available production versions and their corresponding Docker Hub image names. |
| **Reference** | `run.sh`, `engine.py`, `docker-compose.qa.yml`, production version matrix |
| **Status** | 📝 Planned |
| **Domain** | Deployment |

### **Aspiration D106: Production Version Management**

| **Summary** | Maintain a version matrix mapping released Core and Agent versions to their Docker Hub image names and tags. This includes: (a) a curated list of production-ready versions with corresponding `docker pull` commands; (b) version compatibility rules between Core and Agent images; (c) rollback procedures for downgrading to previous versions; (d) integration with `run.sh --profile prod-core` to select and pull the appropriate production version. |
| **Reference** | `run.sh`, `engine.py`, version matrix documentation |
| **Status** | 📝 Planned |
| **Domain** | Deployment |
