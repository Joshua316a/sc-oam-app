# Specification: DataCore Entry Point and Identifier Flow for OAM Extraction

**Repository:** `sc-debug`  
**Target implementation repo:** `star-citizen-org-asset-manager` (OAM)  
**Status:** Design specification  
**Evidence base:** Ghidra static analysis of `StarCitizen.exe` (LIVE `SC-LIVE` project), build 4.10.197.2878 / 12913470 (refreshed from 4.10.193.11644 / 12660092)  
**Purpose:** Give OAM developers a client-faithful model for extracting and classifying DataCore records so that everything except raw binary blobs is stored in the OAM database as metadata + file paths, mirroring what the client itself does.

---

## 1. Overview

The Star Citizen client does **not** scan `Data.p4k` to discover what exists. It loads `Game2.dcb` (the DataCore database) first, reads GUID-keyed records that contain **literal path strings**, and only then resolves those paths into `Data.p4k` entries.

OAM should mirror this order:
1. Extract and index `Game2.dcb` records (identifiers + path fields).
2. Use those path strings to locate and classify files inside `Data.p4k` / `.socpak` sub-archives.
3. Store metadata + paths in the OAM database; exclude actual binary blobs.

---

## 2. The First Piece of Game Data Loaded: `Game2.dcb`

### 2.1 Entry Point

- **Entry function:** `CDataCoreLoader::InitializeBinary` (Ghidra address `1470e0820`)
- **Initialization site:** `1470e0460`
- **Dynamic linker:** `CDCDatabase` (Ghidra address `1470deaa0`)
- **Runtime access surface:** ~50 DataCore.dll exports in the `1470cxxx–1470fxxx` range

### 2.2 DataCore Record Layout

Each `Game2.dcb` record contains:
- **`_RecordId_`**: GUID (primary key for join operations)
- **`_RecordName_`**: Record type name (e.g., `ItemTypeDefinition`, `EntityClassDefinition`)
- **Record typed properties**: `SItemDefinition.{Type, SubType, Size, Grade, Manufacturer, Tags}`
- **Literal path strings** that reference `Data.p4k` entries

---

## 3. Identifier Flow

### 3.1 Extraction Order

1. **Load** `Game2.dcb` via `CDataCoreLoader::InitializeBinary`
2. **Index** all records by `_RecordId_` (GUID) → `records_by_guid`
3. **Extract** path fields from each record
4. **Resolve** paths against `Data.p4k` using `FindP4KFileEntry_Internal`
5. **Store** metadata + resolved paths in OAM database

### 3.2 Identifier Types

| Identifier Type | Description | Persistence |
|----------|----------|----------|
| **GUID** (RecordGUID) | 128-bit record identifier from `Game2.dcb` | Persisted in OAM as primary key |
| **GEID** (entityId) | 64-bit per-shard runtime entity ID | Stops at the door — not persisted |
| **32-bit location-inventory ID** | Persistent per-build data | Used for display only |
| **lookupId / UUID** | External lookup identifiers | Ignored for core join operations |

---

## 4. Path Resolution Against Data.p4k

### 4.1 OpenPack → CDR Parse

```
OpenPack(14722d770) → OpenPack_P4kFile(14722dec0) → CDR parse (v1: 1472305e0, v2: 147230390)
```

### 4.2 FOpen Dispatcher

```
FOpen dispatcher(1471f8c20) → 
  FOpen_LooseFile | FOpen_PakFile(1471fa1a0) | cached(1471fa0d0)
  → FOpen_Cached(1471f97f0) = dispatcher + FReadRaw(1471fb200) + FClose
```

### 4.3 Mode Flags (DAT_149d5f1dc, values 0–3)

Selects open strategy order in both `OpenPack` and the FOpen dispatcher:

| Mode | Strategy Order |
|----------|----------|
| **0** (`p4k_skip`) | loose-first → pack-first → cached |
| **1** (`p4k_minimal_data`) | pack-first → loose-first → cached |
| **2** | cached-first → pack-first → loose-first |
| **3** | custom/fallback order |

### 4.4 Handle Tagging

- `0x0F…` = pak-backed wrap
- `0xFF…` = sub-object / pack-internal
- Untagged = loose OS file

### 4.5 Fatal Error Path

- `FUN_14723f520(0x9c42, fmt, packname)` — error reporting with string oracle

### 4.6 Profiled Pread Helper

- `FUN_147239660(ctx, offset, buf,)` — profiled pread for optimized reads

---

## 5. Integration with OAM Database

### 5.1 Store Metadata Only

- **Record GUID** → primary key
- **Record type** (EntityClassDefinition, ItemTypeDefinition, etc.)
- **SItemDefinition properties** (Type, SubType, Size, Grade, Manufacturer, Tags)
- **Path strings** (resolved against Data.p4k)
- **Handle tags** (0x0F, 0xFF, Untagged)
- **phase_id** (VARCHAR(64)) — identifies which phase/sub-phase extracted the record:
  - Phase 0 (DCB): `phase_0_dcb`
  - Phase 1 (Metadata): `phase_1_metadata`
  - Phase 2 (Content): `phase_2_content` or sub-phase name (e.g., `Vehicles - Models`, `Audio`)

### 5.2 Exclude from Storage

- Actual binary blob data from `Data.p4k` entries
- Texture/image file contents
- Mesh geometry data
- Audio/WAV/WEM file contents

### 5.3 Database Schema Summary

```sql
CREATE TABLE oam_records (
    record_guid UUID NOT NULL,
    job_id VARCHAR NOT NULL,
    database_tag VARCHAR,
    phase_id VARCHAR(64),
    record_type VARCHAR(64) NOT NULL,
    item_type_id INTEGER,
    subtype_id INTEGER,
    size_tier VARCHAR(16),
    grade_tier VARCHAR(16),
    manufacturer VARCHAR(64),
    tags TEXT[],
    p4k_path TEXT,
    p4k_entry_hash VARCHAR(64),
    handle_tag VARCHAR(8),
    is_valid BOOLEAN DEFAULT TRUE,
    ingest_timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    PRIMARY KEY (record_guid, job_id, phase_id)
);
```

Primary key is composite `(record_guid, job_id, phase_id)` — the same DataCore GUID can exist across different extraction jobs, phases, and builds.

### 5.4 Sub-Phase Classification

Phase 2 content parsing supports **sub-phase cherry-picking**. Instead of parsing every XML/socpak file, users select specific sub-phases:

| Sub-Phase | Description | phase_id Value |
|-----------|-------------|---------------|
| Inventory Items | Item definitions, components, ammo, consumables | `Inventory Items` |
| Vehicles – Parameters | Vehicle specs, stats, handling data | `Vehicles - Parameters` |
| Vehicles – Models | Vehicle geometry, textures, materials | `Vehicles - Models` |
| Audio | Sound effects, music, voice | `Audio` |
| Characters | Character definitions, clothing, armor | `Characters` |
| Weapons | Weapon definitions, attachments, ammo | `Weapons` |

Each parsed record is tagged with `phase_id` = sub-phase name and `_sub_phase` in `extracted_fields`. This enables querying by sub-phase:

```sql
-- All vehicle model records
SELECT * FROM parsed_content WHERE phase_id = 'Vehicles - Models';

-- All audio records
SELECT * FROM parsed_content WHERE phase_id = 'Audio';

-- Delete and re-extract just one sub-phase
DELETE FROM parsed_content WHERE phase_id = 'Vehicles - Models';
```

---

## 6. Compliance & Conformance

### 6.1 MUST Conformance

- Extract and index `Game2.dcb` records before `Data.p4k` resolution
- Use GUID (`_RecordId_`) as primary key for all record joins
- Store path strings resolved against `Data.p4k` CDR only
- Exclude binary blobs from OAM database
- Follow mode flag (0–3) strategy order for path resolution

### 6.2 SHOULD Conformance

- Align Type/SubType taxonomy with `taxonomy-gametypes.txt` (154/96 values)
- Casefold paths at ingest, then verify against P4K CDR
- Document handle tag semantics in OAM operations guide

### 6.3 MAY Conformance

- Support additional DataCore.dll exports beyond the ~50 surveyed
- Extend mode flag handling for future P4K access strategies
- Add optional binary metadata caching for performance

---

## 7. Acceptance Criteria

- ✅ `Game2.dcb` records extracted and indexed by GUID prior to Data.p4k resolution
- ✅ Path resolution follows established OpenPack → CDR → FOpen dispatcher order
- ✅ Mode flag (0–3) strategy order is respected during path resolution
- ✅ Handle tag semantics documented and implemented
- ✅ Zero binary blob storage in OAM database
- ✅ GUID-first join model verified against LIVE client evidence
- ✅ Casefold + CDR verify eliminates case-duplicate DB rows