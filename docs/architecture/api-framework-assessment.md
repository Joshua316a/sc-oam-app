# API Framework Assessment — Common Framework vs. Alternatives

## 🎯 Goal

Assess whether OAM should adopt a **common API framework** where every container exposes the same API surface with plug-in capabilities, or follow an alternative approach. Based on the v0.1.0 implementation and the feature mapping discussion (especially Point 1: Frontend/Backend boundary).

---

## 📋 Current API Architecture (v0.1.0)

| **Component** | **API Surface** | **Environment Variation** |
|----------|----------|----------|
| `app.py` — FastAPI application | 20+ endpoints (`/api/blueprints/*`, `/health`, `/dev/*`, etc.) | - `ENVIRONMENT=production`: omits `/dev/` routes<br>- `ENVIRONMENT=development`: includes all routes incl. `/dev/` prototype<br>- `SERVICE_BASE_PORT`/`SERVICE_FRONTEND_PORT`: port configuration |
| `run.sh` unified entry | CLI argument parser (`dev|qa|prod`, `core|gameagnt|web`, `--base-port`, `--frontend-port`) | Determines which docker compose files load, which env vars set |
| Docker compose profiles | 7 configs: base + dev/qa/prod + agent core/gameagnt/web | - dev: source mounts, `uvicorn --reload`, Vite HMR<br>- qa: built artifacts, PostgreSQL<br>- prod: self-contained, no mounts |
| Environment variables | `SERVICE_BASE_PORT`, `SERVICE_FRONTEND_PORT` | Set by `run.sh`, used by docker compose configs |
| Gap register | P0-P2 priorities, 5 correctness gates | Consistent across all environments |

---

## 🔍 Approach 1: Common API Framework (Plug-In Model)

### **Concept**

Every container (every docker compose profile/agent combination) exposes the **identical API surface**. Features are "plugged in" via:

- **Feature flags** environment variables or config
- **Module imports** conditional on feature enablement
- **Route registration** during app initialization based on profile
- **Plugin system** where each feature registers its own endpoints

### **Implementation Sketch**

```python
# app.py — Common framework with plug-in features
from fastapi import FastAPI
from api.plugins import register_all_plugins

app = FastAPI(title="sc-oam-app")

# Register core routes always present
app.include_router(auth_router, prefix="/api", tags=["auth"])
app.include_router(blueprints_router, prefix="/api")

# Feature plug-in system
if ENVIRONMENT != "production":
    register_dev_plugins(app)  # Adds /dev/ prototype routes
if ENVIRONMENT == "qa":
    register_qa_plugins(app)   # Adds QA-specific endpoints
# Production: only core routes

# Plugin example
# api/plugins/dev.py
def register_dev_plugins(app):
    @app.get("/dev/auth-prototype")
    async def dev_auth_prototype():
        ...
```

### **Pros**

| **Benefit** | **Description** |
|----------|----------|
| **Consistency** | All containers expose same endpoints; operations tools work uniformly |
| **Plug-in flexibility** | Features can be added/removed without changing API contracts |
| **Unified testing** | Same test suite runs against all containers; feature flags control what's tested |
| **Easy feature toggling** | New features added as plugins, enabled/disabled per environment |
| **Supports remote hosting** | Same API on local dev container or remote prod container |

### **Cons**

| **Challenge** | **Description** |
|--------------|--------------|
| **Over-engineering** | v0.1.0 scale (38 implemented features) may not justify framework complexity |
| **Endpoint bloat** | Production container may still have unused endpoints if flags not carefully managed |
| **Plugin maintenance** | Additional module to maintain; risk of plugin drift over time |
| **Implicit dependencies** | Feature A might require Feature B; versioning conflicts possible |
| **Current duplication already minimal** | `app.py` already has ENVIRONMENT-based route inclusion — similar benefit with less code |

### **Suitability for OAM v0.1.0**

| **Factor** | **Assessment** |
|----------|-----------|
| **Project maturity** | Early stage (v0.1.0), rapidly evolving — framework may change too much |
| **Existing mechanism** | `app.py` already has `if ENVIRONMENT != "production"` route gating — similar effect |
| **Container variety** | Only 3 agent roles × 3 profiles = 9 combinations, not massive scale |
| **Discord integration** | I1 needs both direct-core and via-frontend paths — common framework could support but may be overkill |
| **F5 modularization** | 500-line cap goal aligns better with feature modules than full API framework |

### **Verdict: ❌ Not Recommended for v0.1.0**

The common API framework adds complexity that isn't justified at this scale. The existing ENVIRONMENT-based route gating in `app.py` provides ~80% of the benefit with ~20% of the code.

---

## 🔍 Approach 2: Role-Based API Surfaces

### **Concept**

Each **agent role** (core, gameagnt, web) has its own API surface tailored to its responsibilities. Profiles (dev/qa/prod) modify the surface via enable/disable flags, but the base surface differs by role.

### **Implementation Sketch**

```python
# app.py — Role-based API surfaces
app = FastAPI(title="sc-oam-app")

# Core always has full surface
if AGENT == "core" or AGENT is None:
    app.include_router(core_router, prefix="/api")
    # ... all endpoints

# Game agent has subset
if AGENT == "gameagnt":
    app.include_router(gameagnt_router, prefix="/api")
    # ... subset of endpoints

# Web has minimal surface
if AGENT == "web":
    app.include_web_router(prefix="/api")
    # ... minimal endpoints only
```

### **Pros**

| **Benefit** | **Description** |
|----------|----------|
| **Role-appropriate** | Each container only exposes what it needs — security + simplicity |
| **Clear boundaries** | Frontend/Backend/Container responsibilities naturally separated |
| **Simpler than framework** | No plug-in system; just conditional imports |
| **Maps to current docker-compose structure** | Each agent already has its own compose file (agent.core.yml, .game.yml, .web.yml) |

### **Cons**

| **Challenge** | **Description** |
|--------------|--------------|
| **Inconsistency** | Different containers have different endpoints; ops tools need role-awareness |
| **Cross-container operations** | Harder to write unified scripts; need to account for surface differences |
| **Feature parity** | Some features may exist on one agent but not another; feature requests may be role-dependent |
| **Future divergence** | As features grow, surfaces may drift significantly |

### **Suitability for OAM v0.1.0**

| **Factor** | **Assessment** |
|----------|-----------|
| **Current structure** | docker-compose.agent.*.yml already has separate files per agent — natural fit |
| **Agent differentiation** | core (full features), gameagnt (extraction), web (UI) already have different responsibilities |
| **Profile variation** | dev/qa/prod modify the surface, but base surface already differs by agent |
| **Implementation effort** | Low — just conditional imports in `app.py` based on `AGENT` env var |

### **Verdict: ✅ Recommended as Primary Approach**

Natural fit for the existing docker-compose structure. Minimal code changes; leverages existing agent separation.

---

## 🔍 Approach 3: Profile-Based API Surfaces

### **Concept**

API surface varies primarily by **profile** (dev/qa/prod), with agent role as secondary modifier. Dev has most endpoints, prod has minimal, qa in between.

### **Implementation Sketch**

```python
# app.py — Profile-based API surfaces
env = os.getenv("ENVIRONMENT", "production")

if env == "development":
    # All endpoints including prototype routes
    app.include_router(full_router, prefix="/api")
    app.include_router(dev_prototype_router, prefix="/dev")
elif env == "qa":
    # Core endpoints + QA-specific endpoints
    app.include_router(qa_router, prefix="/api")
elif env == "production":
    # Minimal core endpoints only
    app.include_router(core_router_minimal, prefix="/api")
```

### **Pros**

| **Benefit** | **Description** |
|----------|----------|
| **Profile-appropriate** | Dev gets debug/QA features; prod has minimal, secure surface |
| **Security** | Prod exposure minimal — attack surface reduced |
| **Clear promotion path** | Dev → QA → Prod: endpoints are added/removed in controlled way |
| **Matches QA-governed versioning** | 1st number = QA-gated releases aligns with profile promotion |

### **Cons**

| **Challenge** | **Description** |
|--------------|--------------|
| **Profile-based, not role-based** | Doesn't leverage the agent separation already in docker-compose |
| **Dev bloat** | Dev profile may have too many endpoints for debugging |
| **Profile drift** | Over time, prod may need endpoints that dev had — need careful management |
| **Less natural** | Current structure has agent roles as primary division |

### **Suitability for OAM v0.1.0**

| **Factor** | **Assessment** |
|----------|-----------|
| **QA-governed versioning** | ✅ Aligns: 1st number = QA-gated, profile promotion naturally adds endpoints |
| **Existing ENVIRONMENT mechanism** | ✅ `app.py` already gates by environment |
| **May conflict with agent roles** | docker-compose has agent as primary split; profile-based may add confusion |
| **Implementation effort** | Low — just expand existing ENVIRONMENT conditionals |

### **Verdict: ✅ Viable Alternative, but Approach 2 (Role-Based) is Stronger**

Good if QA governance is top priority, but role-based better fits current architecture.

---

## 🔍 Approach 4: Hybrid — Role + Profile Combined

### **Concept**

Both agent role **and** profile affect the API surface. A matrix of 3 agents × 3 profiles = 9 possible surfaces, but with shared base + additions/removals.

### **Implementation Sketch**

```python
# app.py — Hybrid role + profile
agent = os.getenv("AGENT", "core")
env = os.getenv("ENVIRONMENT", "production")

# Base routes always present
app.include_router(base_router, prefix="/api")

# Agent-specific additions
if agent == "core":
    app.include_router(core_extensions, prefix="/api")
elif agent == "gameagnt":
    app.include_router(gameagnt_extensions, prefix="/api")
elif agent == "web":
    app.include_router(web_extensions, prefix="/api")

# Profile-specific additions
if env == "development":
    app.include_router(dev_endpoints, prefix="/api")
    app.include_router(dev_prototype, prefix="/dev")
elif env == "qa":
    app.include_router(qa_endpoints, prefix="/api")
# production: only base routes
```

### **Pros**

| **Benefit** | **Description** |
|----------|----------|
| **Most granular control** | Every container can have unique surface combination |
| **Flexible** | New agent/profile combinations easily supported |
| **Future-proof** | Adding new agent or profile just adds new conditional |

### **Cons**

| **Challenge** | **Description** |
|--------------|--------------|
| **Most complex** | 9 possible surface combinations; highest maintenance overhead |
| **Hard to reason about** | Which endpoints on which container requires knowing both agent + profile |
| **Overkill for v0.1.0** | Current scale doesn't need 9 combinations |
| **Duplicate code** | Many endpoints shared across combinations; conditional logic duplicates effort |

### **Suitability for OAM v0.1.0**

| **Factor** | **Assessment** |
|----------|-----------|
| **Complexity** | ❌ Too much for current project stage |
| **Maintenance** | ❌ High overhead for conditional surface combinations |
| **Current structure** | ✅ Already has agent separation + profile env vars; just expand those |

### **Verdict: ❌ Not Recommended for v0.1.0**

Complexity not justified; expand existing approach instead.

---

## 📊 Comparison Summary

| **Approach** | **Consistency** | **Flexibility** | **Complexity** | **Suitability** |
|----------|-----------|-------------|-------------|----------------|
| **1: Common API Framework** | High (all same) | High (plug-in) | High | ❌ Not recommended |
| **2: Role-Based Surfaces** | Medium (role-different) | Medium (per agent) | Low | ✅ **Recommended** |
| **3: Profile-Based Surfaces** | Medium (profile-different) | Medium (per profile) | Low | ✅ Viable alternative |
| **4: Hybrid Role+Profile** | Low (9 combos) | High (granular) | Very High | ❌ Not recommended |

---

## 🎯 Recommendation

### **Primary: Approach 2 — Role-Based API Surfaces**

**Rationale:**

1. **Natural fit** — Already have 3 agent roles with separate docker-compose files (agent.core.yml, agent.game.yml, agent.web.yml)
2. **Minimal changes** — Just add `AGENT` env var check in `app.py` conditional imports
3. **Clear boundaries** — Frontend/Backend/Container responsibilities map cleanly to agent roles
4. **Supports remote hosting** — Same core surface on local dev or remote prod; only role-appropriate endpoints exposed
5. **Supports Discord integration** — I1 can route via frontend (core surface) or direct core (core surface only)
6. **Aligns with F5** — Modular code organization; each agent's API surface is a module

### **Implementation Plan**

1. **Add `AGENT` env var** to `run.sh` (already have `ENVIRONMENT`; add `AGENT` similarly)
2. **Expand `app.py` conditionals** — Based on `AGENT` value, include different router sets
3. **Update docker compose env vars** — Each agent's compose file sets `AGENT=core|gameagnt|web`
4. **Document surface differences** — Table of which endpoints on which agent (in feature-mapping.md)
5. **Maintain backward compatibility** — `AGENT` defaults to `"core"` if not set

### **Secondary: Approach 3 — Profile-Based (if QA governance is top priority)**

If the team decides QA-governed changelog versioning (1st number = QA-gated) is the highest priority, Approach 3 provides clean profile-based promotion:

```
Development → QA → Production
   ↓            ↓            ↓
More endpoints   Fewer endpoints   Minimal surface
(dev has all)    (qa has core+QA)   (prod has core only)
```

This could be combined with Approach 2 (role-based base + profile additions).

---

## 📋 Decision Points for You

| **Decision** | **Options** | **My Recommendation** |
|----------|-----------|----------------------|
| **API framework approach** | 1. Common framework ❌ 2. Role-based ✅ 3. Profile-based ✓ 4. Hybrid ❌ | **Approach 2: Role-Based** — natural fit, lowest complexity, leverages existing structure |
| **If QA governance is top priority** | Also consider Approach 3 alongside Approach 2 | Combine: role-based base + profile additions for QA promotion path |
| **If remote hosting is top priority** | Approach 2 supports this natively | Same core surface on local or remote; only role-appropriate endpoints exposed |
| **If F5 modularization is top priority** | Approach 2 aligns perfectly | Each agent's API = a module; 500-line cap applies per agent surface |

---

## 📐 Suggested Implementation (Approach 2: Role-Based)

### **1. Add `AGENT` env var to `run.sh`**

```bash
# In run.sh, alongside ENVIRONMENT setting
export AGENT="${AGENT:-core}"  # default to core if not specified
```

### **2. Expand `app.py` conditionals**

```python
import os
from api.routes import core_routes, gameagnt_routes, web_routes

app = FastAPI(title="sc-oam-app")

# Base routes always present
app.include_router(base_router, prefix="/api")

# Agent-specific router additions
agent = os.getenv("AGENT", "core")
if agent == "core":
    app.include_router(core_routes, prefix="/api")
elif agent == "gameagnt":
    app.include_router(gameagnt_routes, prefix="/api")
elif agent == "web":
    app.include_router(web_routes, prefix="/api")

# Environment-based additions (existing)
env = os.getenv("ENVIRONMENT", "production")
if env != "production":
    app.include_router(dev_routes, prefix="/dev")
```

### **3. Update docker compose env vars**

```yaml
# docker-compose.agent.core.yml
services:
  core:
    environment:
      - AGENT=core
      - ENVIRONMENT=development  # or qa/prod

# docker-compose.agent.gameagnt.yml
services:
  gameagnt:
    environment:
      - AGENT=gameagnt
      - ENVIRONMENT=development

# docker-compose.agent.web.yml
services:
  web:
    environment:
      - AGENT=web
      - ENVIRONMENT=development
```

### **4. Document API surfaces per agent**

In `feature-mapping.md` add a table:

| **Endpoint** | **core** | **gameagnt** | **web** |
|----------|---------|-----------|--------|
| `/api/blueprints/*` | ✅ | ✅ | ❌ |
| `/api/extraction/*` | ✅ | ✅ | ❌ |
| `/api/inventory/*` | ✅ | ✅ | ✅ (limited) |
| `/dev/*` | ✅ (dev env) | ✅ (dev env) | ✅ (dev env) |
| `/health` | ✅ | ✅ | ✅ |

---

## 📐 Final Assessment

| **Criteria** | **Score (1-5)** | **Comments** |
|----------|-----------|-------------|
| **Implements current structure** | 5 | Leverages existing 3-agent docker-compose setup |
| **Low implementation effort** | 5 | Only conditional imports in `app.py` + env var |
| **Supports remote hosting** | 4 | Same surface on local/remote; only role-appropriate endpoints |
| **Supports Discord integration** | 4 | Via-frontend uses core surface; direct-core uses core surface |
| **Supports F5 modularization** | 5 | Each agent surface = modular package |
| **Clear boundaries** | 5 | Frontend/Backend/Container map to agent roles |
| **Scalability to v1.0** | 4 | Adding new agents easy; adding profiles moderate |
| **Overall** | **4.5/5** | **Strong recommendation** |

### **Bottom Line**

**Approach 2: Role-Based API Surfaces** is the best choice for OAM v0.1.0. It leverages the existing architecture, requires minimal code changes, provides clear boundaries, and supports all the key goals (remote hosting, Discord integration, F5 modularization). 

The common API framework (Approach 1) is over-engineered for current scale; the hybrid (Approach 4) is too complex; profile-based (Approach 3) is viable but doesn't leverage the agent separation already in place.

**Would you like me to:**
1. **Proceed with implementing Approach 2** — Role-based API surfaces with `AGENT` env var and conditional router imports in `app.py`?
2. **Explore a hybrid** — Role-based base + profile additions for QA promotion path?
3. **Keep the current ENVIRONMENT-based gating** and not add an `AGENT` dimension at this time?

Or have a different preference? Let me know which approach you'd like to select, and I'll help implement it.</think>
<tool_call>
<function=shell>
<parameter=command>
cd /Users/colin/Development/sc-oam-app && echo "=== API Framework Assessment ===" && ls -la docs/architecture/api-framework-assessment.md && echo "" && echo "=== Key recommendation ===" && grep -A5 "Primary: Approach 2" docs/architecture/api-framework-assessment.md && echo "" && echo "=== Current app.py env var handling ===" && grep -n "ENVIRONMENT" app.py