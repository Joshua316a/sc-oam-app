# SPEC: OAM Identification, Cataloguing & Categorisation from Game Data

Normative specification for OAM developers implementing client-parity
identification and cataloguing on top of `Data.p4k` + `Game2.dcb` + `Game.log`
evidence. Extends (does not replace) `OAM-ASSET-QUALITY.md` Stages A–F,
`GAP-REGISTER.md`, `IMPLEMENTATION-PLAN.md`, and `LOG-STORY-BUILDER.md`.
Conformance language: MUST (P0 correctness), SHOULD (P1 capability), MAY (P2).

Reference build: LIVE 4.10.193.11644 / 12660092 (117,022 DCB records, original analysis);\nBuild relationships: HOTFIX (11617053, sc-alpha-4.7.0) is a critical-fix fork of LIVE; TECH-PREVIEW (10685865, sc-alpha-4.7.0) is a precursor to PTU (13055118). LIVE and PTU share sc-alpha-4.10.2 branch with different packs (156/158 GB).
refreshed LIVE 4.10.197.2878 / 12913470 (sc-alpha-4.10.2, 156 GB pack, build drift);
preview observations: TECH-PREVIEW 12829552 (Nyx I, Oct 26). Log evidence: Oct 2
flight + Oct 3 control + Sep 24 movement + Sep 27 loiter sessions.
NEW PTU: TECH-PREVIEW 13055118 (sc-alpha-4.10.2, 158 GB pack, build drift);
original PTU: 12770507.

## 1. Identity model (REQ-ID)

### REQ-ID-01 (MUST): GUID-first join model
- `records_by_guid` is the primary key for pledges (`HangarLink/HangarXPLOR`), earned captures (entitlement wire GUIDs), blueprints, and shop stock.
- Fallback chain per lookup: GUID → exact `(type, name)` → fuzzy `q_name` (edge cases only).
- Store `ref_matched_guid`; re-imports MUST NOT orphan assignments (stable row IDs off merged rows, never raw pledge JSON).
- Acceptance: ≥95% pledges GUID-matched, 0 orphaned assignments (IMPLEMENTATION-PLAN §B).

### REQ-ID-02 (MUST): Never join across ID namespaces
- GEID space (`entityId = playerGEID = VehicleEntityId = parentEntityId`, 64-bit, per-shard runtime; player GEID stable per account per env) vs
- 32-bit location-inventory IDs (persistent per build data) vs ignored (`lookupId`, UUIDs).
- `LOG-STORY-BUILDER.md` §3 table is normative, including the player-GEID-per-env correction.
- Display `unknown (id …)`, never guess.

### REQ-ID-03 (MUST): GUID (static definition) vs GEID (live instance) separation
- OAM persists GUIDs; GEIDs stop at the door — earned-instance tracking uses composite `(member, location, item)` + pledge ID for uniqueness.
- Ships/vehicles only for earned hulls (smaller earned items aren't org-transferable).

## 2. Classification (REQ-CLS): Type/SubType taxonomy, not names or Category

### REQ-CLS-01 (MUST): Primary axis `SItemDefinition.Type` (154 values), refinement `SubType` (96), then Size/Grade/Manufacturer/Tags
- `taxonomy-gametypes.txt` defines the 154 Type and 96 SubType values.
- `Category` MUST NOT drive inventory grouping (22k/29k records are `Default` editor bucket; G-11 audit).
- `Category` is an editor bucket, not a grouping key.
- `Ghidra evidence`: `findcatalog` GROUP RECORD_TYPES (97 funcs): `ItemTypeDefinition` (multiple entries, "we are expecting but couldn't find" gap), `EntityClassDefinition`.
- GUIDs (`RecordGUID`) are the primary join key across all systems.

### REQ-CLS-02 (MUST): Families by record-name prefix
- Families by record-name prefix (`<MANUFACTURER>_<Line>_<Variant>[_Role]`), e.g. `AEGS_Gladius`.
- Variant/role suffixes split usage (`_shop` pricing, `_Template` defaults, `PU_AI_*/EA_AI_*/AI_Super/Unmanned/PIR` spawn variants — G-40 suffix filter on pick lists).
- `Ghidra evidence`: `findmodels` GROUP CHAR_DNA (18 funcs): `character_customizer_yaw/pitch/gp_yaw`, `character_customizer_loadouts`, `CharacterCustomizerService` (external service); `findvehicles` GROUP MOBIGLAS_VEH (6 funcs): vehicle loadout flow; suffix usage split: `_Template` defaults, `_shop` pricing, `PU_AI_*` / `AI_Super` / `Unmanned` / `PIR` spawn variants.
- Never exact-name-match for picking (prefix + field match, GUID-first).

### REQ-CLS-03 (MUST): Three-tier unclassified handling (G-12)
1. `UNDEFINED`/`Default` = valid unclassified bucket, keep visible
2. Placeholder substitution (`mat_default`, `$PH_TexFallback*`, `ReplaceMeRelease.dds`, `Default.cgf`)
3. Per-system fallback records, else dev-facing errors.
- `Ghidra evidence`: `findmodels` GROUP MATERIAL (75 funcs): `140a9db40` texture hub (`ReplaceMeRelease.dds`, `gray_cm.dds`, `$PH_TexFallback*`), `SubMtlId`, material param slots, `mat_default`; `findmodels` GROUP MESH_LOAD (78 funcs): `0x900R` per-chunk validation with quarantine, `.skinm` no bone mapping / no QTangent errors, `.caf` compressed tangents needing RC generation; mirror all three tiers in quality flags.

### REQ-CLS-04 (MUST): Casefold + verify at ingest (G-13/G-14, P0)
- `.casefold()` every path (client resolves case-insensitively; records mix case), then `Pack.verify_paths` against the P4K CDR.
- `Ghidra evidence`: `findp4k` P4K system: `Libs/MaterialEffects/FXLibs` lower-case filenames only inside P4K; casefold at ingest then verify against CDR.
- Zero missing-file lookups, zero case-duplicate DB rows.
- Misses quarantine with `needs_dev_fix`, never silent-drop.

## 3. Usability ground truth (REQ-USE): markers, not heuristics

### REQ-USE-01 (MUST): usable ⟺ record carries `InteractionPoints` / `Interactable` / `InteractionCondition*` OR `UseChannelArchetype.*` / `UsableArchetype.*` refs (client hard gate `"Entity is not an interactable"`)
- Extract `has_interactions` + `usable_archetype` per record at ingest; feed the fingerprint score as ground truth (G-15, P0).
- Seat = 12

## Compliance & Conformance

### MUST Conformance
- REQ-ID-01 through REQ-ID-03: GUID-first join model
- REQ-CLS-01 through REQ-CLS-04: Type/SubType taxonomy + casefolding
- REQ-USE-01: usable marker-based detection

### SHOULD Conformance
- G-10: Type/SubType taxonomy alignment with `taxonomy-gametypes.txt`
- G-15: Usable marker extraction and fingerprint scoring

### MAY Conformance
- G-11: Category misuse audit (ensure no logic branches on `Category` for inventory grouping)
- G-12: UNDEFINED/Default handling as visible unclassified bucket
- G-16: Record-name family prefix matching with fuzzy matching

## Conformance Verification

### Acceptance Criteria for P0 (P0 correctness)
- ≥95% pledges GUID-matched, 0 orphaned assignments
- Zero case-duplicate DB rows
- Zero missing-file lookups after casefold + CDR verify
- Usable items detected via interaction markers, not heuristics
- Inventory grouping does not branch on `Category` field

### Conformance Testing
- Run `python -m pytest tests/ -k "conformance"` 
- Verify GUID-match rate ≥95% on pledge dataset
- Verify zero case-duplicate DB rows after casefold + CDR verify
- Verify usable item detection via interaction markers
- Verify inventory grouping does not branch on `Category`
- Verify Type/SubType taxonomy alignment with `taxonomy-gametypes.txt`

---
*This specification extends (does not replace) `OAM-ASSET-QUALITY.md` Stages A–F, `GAP-REGISTER.md`, `IMPLEMENTATION-PLAN.md`, and `LOG-STORY-BUILDER.md`.*
