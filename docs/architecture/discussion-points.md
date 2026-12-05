# Feature Mapping — Discussion Points Summary

**Purpose:** Capture decisions and refinements from architecture feature mapping discussion. Based on review of OAM v0.1.0 implementation and aspirations tracker.

---

## 📌 Agreed Refinements

### **Point 2: Container Sizing by Role + Remote Hosting**
| **Decision** | **Implementation** |
|----------|-----------|
| Containers should be sized and based on **role** (core/gameagnt/web) **and** whether they **can be hosted remotely** | Container category structure updated to reflect role-based grouping with remote-hosting capability as a key attribute |
| **Current mapping** already distinguishes 3 environment profiles (dev/qa/prod) and 3 agent roles (core/gameagnt/web) | Remote-hosting attribute to be added as a property of each container type |
| **Rationale** | Enables flexible deployment — same role can be hosted locally (development) or remotely (production/orchestrated) based on capability |

### **Point 3: Discord Integration as OCR Import/Ingestion**
| **Decision** | **Implementation Path** |
|----------|------------------------|
| Discord bot treated as **OCR Importing/Ingestion** system — analogous to the inventory UI OCR pipeline | Two possible paths: |
| **Option A: Direct core communication** | Discord bot → OAM API → Core backend services (bypassing frontend) |
| **Option B: Via frontend** | Discord bot → Frontend routes → Core backend services |  |
| **Decision:** | **Both paths supported** — bot commands route through frontend by default, with direct-core shortcut for simple status/info commands |
| **Rationale** | Frontend path provides consistent UX, authentication, and logging; direct-core path for lightweight operations |
| **Reference** | Maps to Feature Mapping §Frontend → Discord bot slash commands (I1: Discord Integration) and §Backend → Data & Metadata → Inventory UI OCR integration pattern |

### **Point 4: Common/Shared Library for Re-allocation**
| **Decision** | **Action** |
|----------|-----------|
| Establish **common/shared library** of functions/modules usable throughout the codebase | Support easy re-allocation of features/services as partitioning and containerisation is refined |
| **Library scope** | - Port scheme configuration (`SERVICE_BASE_PORT`/`SERVICE_FRONTEND_PORT`)\n- Environment variable management\n- Docker compose profile utilities\n- Version reporting (`_version.py`)\n- Conformance test utilities\n- Gap register access patterns |
| **Location** | `api/services/` or `core/` — modular package importable by all modules |
| **Rationale** | - Avoids duplication as features split across containers\n- Enables easy partitioning reassignment\n- Supports the F5 (500-line cap) modularization goal\n- Facilitates container role-swapping (e.g., moving a feature from core to web agent) |
| **Status** | 📝 Planned — to be implemented as part of F5 modular code organization |

---

## 📋 Points for Future Discussion (1 & 6)

| **Point** | **Status** | **Notes** |
|----------|-----------|-----------|
| **1. Frontend/Backend boundary** | 🔄 To discuss | Will determine where FastAPI app ends and docker compose configurations begin. Key question: Should `/dev/` prototype routes be considered "frontend" features or "backend" infrastructure? |
| **6. Future-proofing the mapping** | 🔄 To discuss | How new aspirations (F1-F4: Extraction Enhancement, Quality Calculator, Blueprint Import/Export, User Account System) will map to the Frontend/Backend/Container areas as they're implemented. What new areas might emerge? |

---

## 📊 Updated Feature Area Summary (Post-Decision)

| **Area** | **Features** | **Key Decisions Impacting This Area** |
|----------|-----------|--------------------------------------|
| **Frontend** | 7 implemented + 8 planned | • Discord integration paths (Point 3)<br>• `/dev/` route placement (Point 1, to discuss)<br>• Shared library dependencies (Point 4) |
| **Backend** | 13 implemented | • Shared library creation (Point 4)<br>• Gap register P0 gates unchanged<br>• Version management unchanged |
| **Containers** | 18 features across env/agent/runtime | • Remote-hosting attribute (Point 2)<br>• Profile/agent re-allocation enabled by shared library (Point 4)<br>• Discord containerization (Point 3, both paths) |

---

## 📐 How These Decisions Affect the Mapping

### **Before This Discussion**

```
Frontend: API + UI + Interactions
Backend: Core logic + Data + Infrastructure  
Containers: 3 env × 3 agent = 9 combos
```

### **After This Discussion**

```
Frontend: API + UI + Discord bot (2 paths: direct-core or via-frontend)
Backend: Core logic + Data + Shared library (new) + Gap register
Containers: 3 env × 3 agent + remote-hosting attribute + shared library enabled re-allocation
```

### **Key Changes**

1. **Frontend now has two Discord integration paths** — via frontend routes (default) or direct core communication
2. **Containers gain "remote-hosting capability" attribute** — enables flexible deployment decisions
3. **Shared library becomes a new Backend element** — supports re-allocation and F5 modularization
4. **Points 1 & 6 pending** — Frontend/Backend boundary and future-proofing mapping to be decided

---

## 📝 Next Actions

1. **Discuss Points 1 & 6** — Frontend/Backend boundary and future-proofing mapping (scheduled conversation)
2. **Implement shared library** — Create `api/services/` or `core/` package with port scheme, env var, and utility functions
3. **Add remote-hosting attribute** to container definitions in docker-compose configurations
4. **Confirm Discord integration path** — Default to frontend routes; add direct-core shortcut for simple commands
5. **Update feature-mapping.md** — Incorporate these refinements into the main mapping document

---

*This summary captures the agreed refinements from the feature mapping discussion. Points 1 and 6 will be addressed in a follow-up conversation. All decisions support the overarching goals of modular code organization (F5), remote-capable container deployment, and Discord integration as an ingestion system.*