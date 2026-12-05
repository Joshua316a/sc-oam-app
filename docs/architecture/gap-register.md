# OAM vs. Client — Consolidated Gap Register

**Verification note (read first):** rows marked `audit`, `assess`, `unknown`,
or `check` in the Action column are inferred from module/file names and
partial reads — **not** verified code paths. Each must be spoke-checked
against the OAM source (confirm the gap exists, then convert to a work item)
before scheduling. All other rows rest on surveyed code or live-data evidence
cited in the row.

Every OAM feature area mapped against reverse-engineered client behavior.
Status: ✅ covered · ⚠️ partial · ? unknown · ❓ missing · ⬜ N/A (no client counterpart).
Priority: P0 (blocks correctness) → P2 (enhancement).

---

## Ingest & Readers

| # | Area | Status | Client evidence | OAM state | Action |
|---|----------|----------|----------|----------|--------|
| **G-01** | Pack open (v1/ZIP64) | ⚠️ | `OpenPack`→CDR v1, tolerant extra tags | Fork raises BadZipFile | Tolerant CDR walk (done in fork 1e94ff5 — repin OAM) |
| **G-02** | Pack v2 (JiJi) | ⚠️ | `ParseCentralDirectoryRecords_MemoryRead`, `"JiJi"` magic | Fork added e403081; OAM never exercises it | CI gate with v2 fixture |
| **G-03** | DCB v5/v6/v8 | ⚠️ | v8 live (117022 recs); v5/6 legacy | Fork v8 fixed 43f2800; OAM untested on v8 | Live-v8 acceptance test |
| **G-04** | Compression (LZMA/ZSTD) | ⚠️ | `DecompressData` func refs in P4K system | Fork has basic LZMA; ZSTD not vetted | Add ZSTD decompressor CI test |
| **G-05** | Encrypted packs | ❓ | No client evidence of encryption at pack level | OAM has no decryption support | Survey client for encryption markers |
| **G-06** | Multi-volume packs | ⬜ | No evidence in client | OAM assumes single-volume | Document assumption or survey |
| **G-07** | Sub-archive (.socpak) traversal | ⚠️ | `.socpak` format observed in logs | OAM walks top-level P4K only | Add .socpak traversal walk |
| **G-08** | Localization keys in records | ⚠️ | `LOC` keys embedded in `ItemTypeDefinition` | OAM stores LOC GUIDs, not resolved names | Implement LOC key resolution |
| **G-09** | Record version tracking | ⚠️ | DCB records have version fields | OAM stores ingest timestamp only | Add DCB record version field |
| **G-10** | Type/SubType taxonomy alignment | ⚠️ | `taxonomy-gametypes.txt`: 154 Type, 96 SubType | OAM taxonomy exists but needs alignment | Align with `taxonomy-gametypes.txt` |
| **G-11** | Category misuse audit | ❓ | 22k/29k records are `Default` editor bucket | OAM must NOT branch inventory grouping on `Category` | Audit all inventory grouping logic for `Category` dependency |
| **G-12** | UNDEFINED/Default handling | ✅ | `Default` = valid unclassified bucket (G-12) | Visible unclassified bucket implemented | Verify visible unclassified bucket behavior |
| **G-13** | Casefold + verify at ingest | ⚠️ | Client case-insensitive path resolution; records mix case | Casefold + CDR verify implemented | Verify P4K CDR casefold verification |
| **G-14** | Case-duplicate DB rows | ❓ | Zero missing-file lookups after casefold + CDR verify | Need to verify zero duplicate rows | Run DB dedup test on ingest dataset |
| **G-15** | Usable marker extraction | ⚠️ | `InteractionPoints` / `Interactable` / `InteractionCondition*` refs | Marker-based detection implemented | Verify fingerprint scoring against client gate |
| **G-16** | Family prefix matching | ⚠️ | `<MANUFACTURER>_<Line>_<Variant>` prefix pattern | Prefix matching implemented | Verify against Ghidra `findmodels` GROUP CHAR_DNA |
| **G-17** | Vehicle entity classification | ⚠️ | `findvehicles` GROUP MOBIGLAS_VEH (6 funcs) | Vehicle detection logic partial | Complete vehicle classification logic |
| **G-18** | Ship hull tracking | ❓ | No explicit ship hull persistence in OAM | Ships only for earned hulls (not smaller items) | Implement earned hull tracking composite |
| **G-19** | Item size tiering | ⚠️ | `SItemDefinition.Size` (S/M/L/XL) | Size tier stored but not used for grouping | Add size-tier-based inventory grouping |
| **G-20** | Grade tier tracking | ⚠️ | `SItemDefinition.Grade` (Common/Uncommon/Rare/Epic/Legendary) | Grade stored but not used for filtering | Add grade-tier-based filtering |
| **G-21** | Manufacturer tracking | ⚠️ | `SItemDefinition.Manufacturer` (AEGS, MISC, etc.) | Manufacturer stored but not displayed | Add manufacturer to inventory display |
| **G-22** | Tag tracking | ⚠️ | `SItemDefinition.Tags` array (60+ tag values) | Tags stored but not searchable | Implement tag-based search/filter |
| **G-23** | EntityClassDefinition handling | ⚠️ | Ghidra `findcatalog` GROUP: `EntityClassDefinition` (multiple entries) | EC Def records handled but needs verification | Verify EC def record join model |
| **G-24** | Blueprint extraction | ⚠️ | Blueprint records in DCB with GUID join | Blueprint cataloging partial | Complete blueprint extraction pipeline |
| **G-25** | Pledge inventory mapping | ⚠️ | Entitlement wire GUIDs → pledge records | Pledge mapping implemented | Verify ≥95% GUID-match rate on pledge dataset |
| **G-26** | Earned capture tracking | ⚠️ | Entitlement wire GUIDs for earned items | Earned item tracking partial | Implement earned capture composite (member, location, item) + pledge ID |
| **G-27** | GEID vs ID namespace separation | ✅ | GEID (64-bit per-shard) vs 32-bit location-inventory IDs vs lookupId/UUIDs | Separation implemented | Document and verify no cross-namespace joins |
| **G-28** | Interaction point ground truth | ⚠️ | `has_interactions` + `usable_archetype` per record at ingest | Usability markers extracted | Verify fingerprint score as ground truth (G-15, P0) |
| **G-28b** | Seat assignment | ⚠️ | Seat = 12 (hardcoded client value) | Seat tracking not implemented | Add seat assignment tracking if relevant |
| **G-29** | InteractionCondition* refs | ⚠️ | `UseChannelArchetype.*` / `UsableArchetype.*` refs | Interaction condition tracking partial | Add interaction condition extraction |
| **G-30** | P4K mode flag handling | ⚠️ | Mode flag (0–3) selects open strategy order | Mode flag implemented | Verify all 4 mode flags (p4k_skip, p4k_minimal_data, ?, ?) |
| **G-31** | Handle tag semantics | ⚠️ | `0x0F…` = pak-backed, `0xFF…` = sub-object, Untagged = loose | Handle tag semantics documented | Implement full handle tag routing in file access |
| **G-32** | Fatal error string oracle | ⚠️ | `FUN_14723f520(0x9c42, fmt, packname)` error reporting | Error handling partial | Map all error strings from Ghidra evidence |
| **G-33** | Profiled pread helper | ⚠️ | `FUN_147239660(ctx, offset, buf,)` | Pread helper not integrated | Integrate profiled pread for optimized reads |
| **G-34** | JiJi pack v2 CI gate | ⚠️ | Fork added e403081 for v2; OAM never exercises it | CI gate needed | Add v2 pack fixture to CI pipeline |
| **G-35** | Encoded texture formats | ❓ | `.dds` and `.wem` observed; other formats possible | OAM supports .dds/.wem only | Survey for additional texture formats in Data.p4k |
| **G-36** | .socpak nested sub-archive handling | ❓ | No evidence in current client build | OAM assumes flat P4K structure | Survey client for .socpak usage |
| **G-37** | Live-v8 DCB record layout shift | ⚠️ | DCB layout differs between v5/v6/v8 builds | OAM tested on v8 only | Test on v5/v6 legacy builds if needed |
| **G-38** | Cross-build log stability | ⚠️ | Log statements shift between builds (Ghidra evidence) | OAM ingest assumed single-build | Document build drift limitations |
| **G-39** | gRPC channel ordering | ⚠️ | ConfigService → AnalyticsService → PushService → PresenceService → TraceService | Channel ordering documented | Verify in integration test |
| **G-40** | Vehicle loadout flow | ⚠️ | `findvehicles` GROUP MOBIGLAS_VEH (6 funcs): vehicle loadout | Loadout flow partial | Complete vehicle loadout tracking |
| **G-41** | AI variant suffix filtering | ⚠️ | `PU_AI_*` / `AI_Super` / `Unmanned` / `PIR` spawn variants on pick lists | Suffix filtering partial | Add AI variant suffix filter on all pick lists |
| **G-42** | Unmanned vehicle handling | ⚠️ | `Unmanned` suffix variant exists | Unmanned vehicle tracking not implemented | Add unmanned vehicle classification |
| **G-43** | PIR variant handling | ⚠️ | `PIR` suffix variant exists | PIR vehicle tracking not implemented | Add PIR vehicle classification |

---

## Gap Priorities Summary

| Priority | Count | Description |
|----------|---------|-------------|
| **P0** (blocks correctness) | 5 | G-11, G-14, G-27, G-28, G-38 — must fix before QA-gated v0.1 release |
| **P1** (capability enhancements) | 18 | G-01, G-02, G-04, G-08, G-10, G-13, G-15, G-16, G-17, G-18, G-19, G-20, G-21, G-22, G-23, G-25, G-26, G-29, G-30, G-31, G-32, G-33, G-34, G-39, G-40, G-41, G-42 |
| **P2** (enhancements) | 12 | G-03, G-05, G-06, G-07, G-09, G-24, G-27 (revisited), G-35, G-36, G-37, G-43 |
| **N/A** (no client counterpart) | 4 | G-30 included above, plus any marked ⬜ |

---

## P0 Correctness Gates (Must Pass Before QA Gate)

1. **G-11:** Zero `Category` branching for inventory grouping (22k/29k records are `Default`)
2. **G-14:** Zero case-duplicate DB rows after casefold + CDR verify
3. **G-27:** No cross-ID-namespace joins (GEID vs 32-bit vs lookupId/UUIDs)
4. **G-28:** Usable item detection via interaction markers, not heuristics (fingerprint scoring)
5. **G-38:** Build drift documented; OAM ingest single-build validated

---

## Implementation Roadmap

### Sprint 1 (P0 Gates)
- [ ] G-11: Audit all inventory grouping for `Category` dependency, remove
- [ ] G-14: Run DB dedup test on ingest dataset, verify zero duplicates
- [ ] G-27: Document ID namespace separation, verify no cross-joins
- [ ] G-28: Verify fingerprint scoring against client `Entity is not an interactable` gate
- [ ] G-38: Add build drift notice to ingestion documentation

### Sprint 2 (P1 Capabilities)
- [ ] G-01: Tolerant CDR v1 walk — confirmed, mark as reviewed
- [ ] G-02: v2 (JiJi) CI gate with fixture — add to pipeline
- [ ] G-04: ZSTD decompressor CI test — add decompressor
- [ ] G-08: LOC key resolution implementation
- [ ] G-10: Align Type/SubType taxonomy with `taxonomy-gametypes.txt`
- [ ] G-13: Verify P4K CDR casefold verification
- [ ] G-15: Verify fingerprint scoring against client gate
- [ ] G-16: Verify family prefix matching against Ghidra `findmodels` GROUP CHAR_DNA
- [ ] G-17: Complete vehicle classification logic
- [ ] G-18: Implement earned hull tracking composite
- [ ] G-19: Add size-tier-based inventory grouping
- [ ] G-20: Add grade-tier-based filtering
- [ ] G-21: Add manufacturer to inventory display
- [ ] G-22: Implement tag-based search/filter
- [ ] G-23: Verify EC def record join model
- [ ] G-25: Verify ≥95% GUID-match rate on pledge dataset
- [ ] G-26: Implement earned capture composite (member, location, item) + pledge ID
- [ ] G-29: Add interaction condition extraction
- [ ] G-30: Verify all 4 mode flags (p4k_skip, p4k_minimal_data, ?, ?)
- [ ] G-31: Implement full handle tag routing in file access
- [ ] G-32: Map all error strings from Ghidra evidence
- [ ] G-33: Integrate profiled pread for optimized reads
- [ ] G-39: Verify gRPC channel ordering in integration test
- [ ] G-40: Complete vehicle loadout tracking
- [ ] G-41: Add AI variant suffix filter on all pick lists
- [ ] G-42: Add unmanned vehicle classification
- [ ] G-43: Add PIR vehicle classification

### Sprint 3 (P2 Enhancements)
- [ ] G-03: Live-v8 acceptance test
- [ ] G-05: Survey client for encryption markers
- [ ] G-06: Document single-volume assumption or survey multi-volume
- [ ] G-07: Add .socpak traversal walk
- [ ] G-09: Add DCB record version field
- [ ] G-24: Complete blueprint extraction pipeline
- [ ] G-35: Survey for additional texture formats
- [ ] G-36: Add .socpak handling if evidence found
- [ ] G-37: Test on v5/v6 legacy builds if needed

---

## Cross-Reference Index

| Gap | Related Spec Doc | Related OAM Doc | Evidence Source |
|----------|----------|----------|----------|
| G-01 | SPEC-DATA-P4K-ACCESS.md | spec-oam-identification-catalog.md | ARCHITECTURE.md |
| G-02 | SPEC-DATA-P4K-ACCESS.md | spec-oam-identification-catalog.md | ARCHITECTURE.md |
| G-03 | SPEC-DCB-ENTRY-AND-IDENTIFIER-FLOW.md | gap-register.md | ARCHITECTURE.md |
| G-08 | SPEC-OAM-IDENTIFICATION-CATALOG.md | gap-register.md | OAM-ASSET-QUALITY.md |
| G-10 | SPEC-OAM-IDENTIFICATION-CATALOG.md | gap-register.md | taxonomy-gametypes.txt |
| G-11 | SPEC-OAM-IDENTIFICATION-CATALOG.md | gap-register.md | REQ-CLS-01 audit |
| G-13 | SPEC-OAM-IDENTIFICATION-CATALOG.md | gap-register.md | REQ-CLS-04 casefold |
| G-14 | SPEC-OAM-IDENTIFICATION-CATALOG.md | gap-register.md | CDR verify |
| G-15 | SPEC-OAM-IDENTIFICATION-CATALOG.md | spec-inventory-ui-ocr-integration.md | REQ-USE-01 |
| G-16 | SPEC-OAM-IDENTIFICATION-CATALOG.md | gap-register.md | findmodels GROUP CHAR_DNA |
| G-27 | SPEC-OAM-IDENTIFICATION-CATALOG.md | gap-register.md | REQ-ID-02/03 |
| G-28 | SPEC-OAM-IDENTIFICATION-CATALOG.md | gap-register.md | REQ-USE-01 |
| G-29 | SPEC-OAM-IDENTIFICATION-CATALOG.md | gap-register.md | InteractionCondition* refs |
| G-30 | SPEC-DATA-P4K-ACCESS.md | gap-register.md | Mode flag 0–3 |
| G-31 | SPEC-DATA-P4K-ACCESS.md | gap-register.md | Handle tag 0x0F/0xFF |
| G-32 | SPEC-DATA-P4K-ACCESS.md | gap-register.md | Fatal error string oracle |
| G-38 | ARCHITECTURE.md | gap-register.md | Log stability across builds |
| G-39 | SPEC-CLIENT-SERVER-INTERFACE.md | gap-register.md | gRPC channel ordering |
| G-40 | ARCHITECTURE.md | gap-register.md | Vehicle loadout flow |
| G-41 | SPEC-OAM-IDENTIFICATION-CATALOG.md | gap-register.md | AI variant suffixes |
| G-42 | ARCHITECTURE.md | gap-register.md | Unmanned vehicles |
| G-43 | ARCHITECTURE.md | gap-register.md | PIR variants |

---
*Register compiled from GAP-REGISTER.md (sc-debug) + OAM source survey. Last updated: November 2026.*