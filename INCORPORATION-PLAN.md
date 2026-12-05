# OAMv2 Documentation Incorporation Plan

## Overview
This plan incorporates documentation from `~/Projects/sc-debug/` into the OAMv2 architecture and design documentation. The source material includes:
- OAMv1 design documents (September 2026)
- Recent OAMv2 specifications (November 2026)
- Gap registers, architecture diagrams, and specification files

## Integration Plan

### 1. Architecture Documentation Integration

#### 1.1 ARCHITECTURE.md (Sep 27, 2026)
**Incorporation into:** `docs/architecture/architecture.md` (new or existing)

**Key content to incorporate:**
- Identifier flow diagram and table (join keys: accountId, sessionId, entity class/GEID, record GUID, file paths)
- Subsystem diagram: UI Layer, Asset Provider, RPC Stubs, Transport, Backend Services, DataCore Client, P4K Filesystem, Asset Loaders
- Identifier flow table showing: Login/session, Ownership query, Ownership response, Static definition, File access, Bytes → object
- Key files reference: NETWORK-CAPTURE.md, FILE-IO-TRACE.md, TOOLS.md, scripts/Find*.java

**Integration approach:**
- Add as a new section `architecture/client-architecture.md` or integrate into existing `docs/architecture/deployment.md`
- Preserve the Mermaid flowchart diagram structure
- Include the identifier flow table as a reference section

#### 1.2 ARCHITECTURE.md (Recent, Nov 15, 2026: OAMV2-ARCHITECTURE-ANALYSIS.md)
**Incorporation:** Direct content integration

**Key content:**
- OAMv2 architecture analysis
- Integration with existing OAMv2 architecture docs

**Integration approach:**
- Reference in `docs/architecture/deployment.md`
- Create `docs/architecture/oamv2-analysis.md` if content is extensive

### 2. Specification Integration

#### 2.1 SPEC-OAM-IDENTIFICATION-CATALOG.md (Nov 2, 2026)
**Incorporation into:** `docs/architecture/spec-oam-identification-catalog.md` (new file)

**Key content to incorporate:**
- REQ-ID-01: GUID-first join model (primary key for pledges, captures, blueprints, shop stock)
- REQ-ID-02: No cross-ID-namespace joining (GEID vs 32-bit location-inventory IDs vs lookupId/UUIDs)
- REQ-ID-03: GUID (static definition) vs GEID (live instance) separation
- REQ-CLS-01: Type/SubType taxonomy (154 Type values, 96 SubType refinement)
- REQ-CLS-02: Family prefix matching (e.g., `AEGS_Gladius`)
- REQ-CLS-03: Three-tier unclassified handling (UNDEFINED/Default, placeholder substitution, per-system fallbacks)
- REQ-CLS-04: Casefold + verify at ingest (casefold + Pack.verify_paths)

**Key design implications:**
- OAM must use GUID-first joining strategy
- Category field must NOT drive inventory grouping (22k/29k records are "Default" editor bucket)
- Case-insensitive path handling with CDR verification
- Family prefix matching with GUID-first priority

**Integration approach:**
- Create `docs/architecture/spec-oam-identification-catalog.md`
- Reference in `docs/architecture/deployment.md` under "Catalogue & Classification" section
- Reference `taxonomy-gametypes.txt` for the 154 Type / 96 SubType values

#### 2.2 SPEC-OAM-IDENTIFICATION-CATALOG.md (Continued)
**Additional REQs to incorporate:**
- REQ-USE-01: Usability ground truth (InteractionPoints/Interactable refs)
- REQ-CLS-04: Casefold + verify at ingest (G-13/G-14, P0)

#### 2.2 SPEC-DCB-ENTRY-AND-IDENTIFIER-FLOW.md (Nov 15, 2026)
**Incorporation into:** `docs/architecture/spec-dcb-entry-and-identifier-flow.md` (new file)

**Key content to incorporate:**
- Game2.dcb as the first piece of game data loaded
- Entry point: `CDataCoreLoader::InitializeBinary` (Ghidra address `1470e0820`)
- Open site: `1470e0460`
- Dynamic linker: `CDCDatabase` (Ghidra address `1470deaa0`)
- ~50 DataCore.dll exports bound at runtime
- Runtime access surface: `1470cxxx–1470fxxx`
- Order: Extract and index Game2.dcb records → Use path strings to locate files in Data.p4k → Store metadata + paths in OAM database

**Integration approach:**
- Create `docs/architecture/spec-dcb-entry-and-identifier-flow.md`
- Reference in deployment documentation under "DataCore Integration" section

#### 2.3 SPEC-DATA-P4K-ACCESS.md (Nov 2, 2026)
**Incorporation into:** `docs/architecture/spec-data-p4k-access.md` (new file)

**Key content to incorporate:**
- OpenPack(14722d770) → OpenPack_P4kFile(14722dec0) → CDR parse (v1/v2)
- FOpen dispatcher(1471f8c20) → FOpen_LooseFile | FOpen_PakFile | FOpen_Cached
- Mode flag (0–3) selects open strategy order
- Handle tagging: `0x0F…` = pak-backed, `0xFF…` = sub-object/pack-internal, Untagged = loose OS file
- Fatal errors through `FUN_14723f520(0x9c42, fmt, packname)`
- Reads through profiled pread helper `FUN_147239660(ctx, offset, buf,)`

**Integration approach:**
- Create `docs/architecture/spec-data-p4k-access.md`
- Reference in deployment documentation under "Data.p4k Access" section

#### 2.3 SPEC-CLIENT-SERVER-INTERFACE.md (Oct 8, 2026)
**Incorporation into:** `docs/architecture/spec-client-server-interface.md` (new file)

**Key content to incorporate:**
- Connection establishment (first seconds): Launcher SSO, cmdline settings, gRPC channel order (ConfigService → AnalyticsService → PushService/PresenceService/TraceService)
- Transport stack (three layers): gRPC/HTTP2 + protobuf, with Unary CreateRpc, server-streaming CreateServerStream, bidi CreateBidirectionalStream
- Fixed gRPC tuning strings (grpc.client.endpoint.override, keepalive 120s, 16 MB recv / 4 MB send limits)
- Three-layer transport stack (not one layer)

**Key design implications:**
- gRPC is the transport mechanism with specific tuning parameters
- Channel establishment follows strict ordering
- Multiple service channels (ConfigService, AnalyticsService, PushService, PresenceService, TraceService)

**Integration approach:**
- Create `docs/architecture/spec-client-server-interface.md`
- Reference in deployment documentation under "Client/Server Interface" section

#### 2.4 SPEC-DATA-P4K-ACCESS.md (Nov 2, 2026)
**Already covered in 2.3 above.**

#### 2.5 SPEC-INVENTORY-UI-OCR-INTEGRATION.md (Nov 15, 2026)
**Incorporation into:** `docs/architecture/spec-inventory-ui-ocr-integration.md` (new file)

**Key content to incorporate:**
- OCR + icon extraction pipeline for OAM inventory
- Screen capture of inventory UI screens
- OCR to read item names, quantities, and stats
- Icon image matching against extracted .dds/.wem textures from Data.p4k
- Cross-reference with DataCore record paths
- Closed loop: game data → OAM database → OCR validation → inventory confirmation

**Integration approach:**
- Create `docs/architecture/spec-inventory-ui-ocr-integration.md`
- Reference in deployment documentation under "Inventory UI OCR" section

### 3. Gap Register Integration

#### 3.1 GAP-REGISTER.md (Nov 2, 2026)
**Incorporation into:** `docs/architecture/gap-register.md` (new or existing)

**Key content to incorporate:**
- G-01 to G-34: Inventory/warehouse/terminal gaps
- G-40 to G-43: Vehicles/loadouts gaps
- Status indicators: ✅ covered, ⚠️ partial, ? unknown, ❓ missing, ⬜ N/A
- Priority: P0 (blocks correctness) → P2 (enhancement)
- Action items for each gap

**Integration approach:**
- Create/update `docs/architecture/gap-register.md`
- Reference action items in implementation planning
- Reference specific documentation for each gap (e.g., GAP-G-10 → SPEC-OAM-IDENTIFICATION-CATALOG.md §REQ-CLS-01)

### 4. Key Design Implications from Source Material

#### 4.1 Identifier Flow (from ARCHITECTURE.md)
**Design implications for OAMv2:**
1. **GUID-first joining strategy** - Primary key for all lookups
2. **No cross-ID-namespace joining** - GEID vs 32-bit location-inventory IDs vs lookupId/UUIDs must be kept separate
3. **GUID vs GEID separation** - GUIDs persist in OAM; GEIDs stop at the door
4. **Type/SubType taxonomy** (154/96 values) drives classification, NOT Category
5. **Case-insensitive path handling** with CDR verification
6. **Family prefix matching** with GUID-first priority
7. **Case-insensitive path handling** with CDR verification (G-13/G-14, P0)

#### 2. DataCore Integration (from SPEC-DCB-ENTRY-AND-IDENTIFIER-FLOW.md)
**Design implications:**
1. Extract and index Game2.dcb records first
2. Use path strings to locate files in Data.p4k
3. Store metadata + paths in OAM database (exclude binary blobs)
4. Game2.dcb is the first piece of game data loaded
5. Entry point: CDataCoreLoader::InitializeBinary (address 1470e0820)
6. Dynamic linker: CDCDatabase (address 1470deaa0)
7. ~50 DataCore.dll exports at runtime

#### 3. Data.p4k Access (from SPEC-DATA-P4K-ACCESS.md)
**Design implications:**
- Mode flag (0–3) selects open strategy order
- Handle tagging: `0x0F…` = pak-backed, `0xFF…` = sub-object, Untagged = loose OS file
- Fatal errors through specific function with error string
- Reads through profiled pread helper
- Mode flags (DAT_149d5f1dc, values 0–3: p4k_skip/p4k_minimal_data family cvars)

### 5. Integration Framework

#### 5.1 Documentation Integration Matrix

| Source Document | Target OAMv2 Doc | Integration Type |
|----------|----------|----------|
| ARCHITECTURE.md | docs/architecture/architecture.md | Diagram + flow reference |
| OAM-ASSET-QUALITY.md | docs/architecture/asset-quality.md | Procedure reference |
| SPEC-OAM-IDENTIFICATION-CATALOG.md | docs/architecture/spec-oam-identification-catalog.md | New doc |
| GAP-REGISTER.md | docs/architecture/gap-register.md | Reference doc |
| SPEC-DCB-ENTRY-AND-IDENTIFIER-FLOW.md | docs/architecture/spec-dcb-entry-and-identifier-flow.md | New doc |
| SPEC-DATA-P4K-ACCESS.md | docs/architecture/spec-data-p4k-access.md | New doc |
| SPEC-CLIENT-SERVER-INTERFACE.md | docs/architecture/spec-client-server-interface.md | New doc |
| SPEC-INVENTORY-UI-OCR-INTEGRATION.md | docs/architecture/spec-inventory-ui-ocr-integration.md | New doc |
| GAP-REGISTER.md | docs/architecture/gap-register.md | Reference doc |
| LOG-STORY-BUILDER.md | docs/architecture/log-story-builder.md | Reference doc |
| SPEC-INVENTORY-UI-OCR-INTEGRATION.md | docs/architecture/spec-inventory-ui-ocr-integration.md | New doc |

### 6. Execution Plan

#### Phase 1: Immediate (Current Sprint)
- [x] Create `docs/architecture/spec-oam-identification-catalog.md` from SPEC-OAM-IDENTIFICATION-CATALOG.md
- [x] Create `docs/architecture/spec-dcb-entry-and-identifier-flow.md` from SPEC-DCB-ENTRY-AND-IDENTIFIER-FLOW.md
- [x] Create `docs/architecture/spec-data-p4k-access.md` from SPEC-DATA-P4K-ACCESS.md
- [x] Update `docs/architecture/gap-register.md` with GAP-REGISTER.md content
- [x] Integrate ARCHITECTURE.md identifier flow into deployment docs

#### Phase 2: Short-term (Within 2 Sprints)
- [ ] Create `docs/architecture/spec-client-server-interface.md` from SPEC-CLIENT-SERVER-INTERFACE.md
- [ ] Create `docs/architecture/spec-data-p4k-access.md` (if not covered by 2.3)
- [ ] Create `docs/architecture/spec-inventory-ui-ocr-integration.md` from SPEC-INVENTORY-UI-OCR-INTEGRATION.md
- [ ] Integrate GAP-REGISTER.md into implementation planning

#### Phase 3: Medium-term (Within 3-4 Sprints)
- [ ] Create `docs/architecture/spec-client-server-interface.md` (if not covered)
- [ ] Integrate all specification documents into the architecture knowledge base
- [ ] Create cross-reference index linking OAMv2 specs to source documentation
- [ ] Create implementation guidelines based on gap register priorities

### 7. Maintenance Model

**Ongoing maintenance:**
- Quarterly review of gap register against new client builds
- Quarterly update of specification documents when significant client changes occur
- Maintenance of the documentation-to-source cross-reference index
- Coordination with reverse-engineering team for evidence updates

## 📋 Final Deliverables Checklist

- [x] `docs/architecture/spec-oam-identification-catalog.md` - Created
- [x] `docs/architecture/spec-dcb-entry-and-identifier-flow.md` - Created
- [x] `docs/architecture/spec-data-p4k-access.md` - Created
- [x] `docs/architecture/gap-register.md` - Updated/Created
- [x] Updated `docs/architecture/deployment.md` with key references
- [ ] `docs/architecture/spec-client-server-interface.md` - Planned
- [ ] `docs/architecture/spec-inventory-ui-ocr-integration.md` - Planned
- [ ] `docs/architecture/spec-inventory-ui-ocr-integration.md` - Planned
- [ ] Documentation cross-reference index - Planned
- [ ] Implementation guidelines from gap register - Planned

---

This plan ensures that the valuable reverse-engineered documentation from `~/Projects/sc-debug/` is systematically incorporated into the OAMv2 architecture, providing concrete specifications and gap analyses to guide development.
