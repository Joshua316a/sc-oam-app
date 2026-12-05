# Specification: Client Access to Data.p4k and Contained Files for OAM

**Repository:** `sc-debug`  
**Target implementation repo:** `star-citizen-org-asset-manager` (OAM)  
**Status:** Design specification  
**Evidence base:** Ghidra static analysis of `StarCitizen.exe` (LIVE 4.10.197.2878 / build 12913470 (refreshed from 4.10.193.11644 / 12660092))  
**Full decompiler output:** `decompiled/FUN_<addr>.c` (Ghidra 12.1.3, default analysis)  
**Purpose:** Define how OAM accesses `Data.p4k` and the files inside it, mirroring the client's open/pack/read/close flow for metadata extraction only.

---

## 1. Call Flow for a Read

```
OpenPack(14722d770) → OpenPack_P4kFile(14722dec0) → CDR parse (1472305e0 v1 / 147230390 v2)
FOpen dispatcher(1471f8c20) → FOpen_LooseFile | FOpen_PakFile(1471fa1a0) | cached(1471fa0d0)
FOpen_Cached(1471f97f0) = dispatcher + FReadRaw(1471fb200) + FClose
FindP4KFileEntry_Internal(1472000b0) → SFileIndexInPak{pack, entry} (used throughout)
ClosePack(1471d7330) | miss → OnMissingFile(14722ad80)
```

---

## 2. Conventions Used by This Subsystem

### 2.1 Mode Flag (`DAT_149d5f1dc`, values 0–3)

Selects open strategy order in both `OpenPack` and the FOpen dispatcher:

| Mode Flag Value | Cvar Name | Strategy Order |
|----------|----------|----------|
| **0** | `p4k_skip` | loose-first → pack-first → cached |
| **1** | `p4k_minimal_data` | pack-first → loose-first → cached |
| **2** | (unnamed) | cached-first → pack-first → loose-first |
| **3** | (unnamed) | custom/fallback order |

- These cvars (`p4k_skip`, `p4k_minimal_data`, etc.) are profiling variables from the `p4k_skip`/`p4k_minimal_data` family
- Mode flag selects which path gets priority when opening files

### 2.2 Handle Tagging

| Tag Pattern | Meaning |
|----------|----------|
| `0x0F…` | pak-backed wrap (file inside Data.p4k archive) |
| `0xFF…` | sub-object / pack-internal (nested within a pak entry) |
| Untagged | loose OS file (outside Data.p4k) |

- `FILE*` values carry these tag bits to indicate the file's backing store
- Tag bits are set during `FOpen` dispatcher routing

### 2.3 File Access Modes

| Mode | Description |
|----------|----------|
| **Loose file** | File outside `Data.p4k`, direct OS read |
| **Pak file** | File inside `Data.p4k` archive, indexed via SFileIndexInPak |
| **Cached** | Previously read file, served from memory cache |

---

## 3. OpenPack Flow

### 3.1 Entry Point

- **Function:** `OpenPack(14722d770)`
- **P4K submodule:** `OpenPack_P4kFile(14722dec0)`
- **CDR parse version:** v1 (`1472305e0`) or v2 (`147230390`)

### 3.2 CDR Parse (v1/v2)

- **v1 parser:** `1472305e0` — handles legacy CDR format
- **v2 parser:** `147230390` — handles JiJi pack v2 format (magic `"JiJi"`)
- Both parsers produce a structured CDR object with:
  - Record entries with GUID keys
  - Tag information
  - Path references

### 3.3 Error Handling

- **Fatal errors** routed through `FUN_14723f520(0x9c42, fmt, packname)`
- Error string oracle provides human-readable messages
- Missing files trigger `OnMissingFile(14722ad80)`

---

## 4. FOpen Dispatcher Flow

### 4.1 Dispatcher Entry

- **Function:** `FOpen dispatcher(1471f8c20)`
- **Routing decisions** based on mode flag (0–3) and handle tagging

### 4.2 Routing Options

| Route | Function | Description |
|----------|----------|----------|
| **FOpen_LooseFile(1471f8c20)** | Loose OS file read | Read file directly from OS filesystem, outside Data.p4k |
| **FOpen_PakFile(1471fa1a0)** | Data.p4k archive read | Read file using SFileIndexInPak index, backed by P4K CDR |
| **FOpen_Cached(1471f97f0)** | Cached read | dispatcher + FReadRaw + FClose, serves from memory cache |

### 4.3 Cached Read Path

```
FOpen_Cached(1471f97f0) = dispatcher + FReadRaw(1471fb200) + FClose
```

- **FReadRaw(1471fb200):** Read raw bytes from cached position
- **FClose:** Properly close file handle

---

## 5. Path Resolution and Lookup

### 5.1 FindP4KFileEntry_Internal

- **Function:** `FindP4KFileEntry_Internal(1472000b0)`
- **Output:** `SFileIndexInPak{pack, entry}` — pack identifier and entry index
- **Usage:** Used throughout the file access subsystem to locate files within Data.p4k

### 5.2 SFileIndexInPak Structure

```c
struct SFileIndexInPak {
    uint32_t pack_index;   // Which pack/sub-archive
    uint32_t entry_index;  // Index within that pack
};
```

- Used to index into `Data.p4k` / `.socpak` sub-archives
- Enables GUID-to-path resolution

---

## 6. Compliance & Conformance

### 6.1 MUST Conformance

- Follow OpenPack → CDR parse → FOpen dispatcher → FindP4KFileEntry_Internal → FReadRaw → FClose flow
- Respect mode flag (0–3) strategy order for path resolution
- Handle tag bits: `0x0F…` = pak-backed, `0xFF…` = sub-object, Untagged = loose OS file
- Route fatal errors through `FUN_14723f520(0x9c42, fmt, packname)`
- Use `FindP4KFileEntry_Internal` for all Data.p4k entry lookups

### 6.2 SHOULD Conformance

- Align open strategy mode with `p4k_skip`/`p4k_minimal_data` cvar settings
- Document handle tag semantics in OAM operations guide
- Profile pread helper `FUN_147239660(ctx, offset, buf,)` for optimized reads

### 6.3 MAY Conformance

- Support JiJi pack v2 format (`"JiJi"` magic, `ParseCentralDirectoryRecords_MemoryRead`)
- Extend mode flag handling for future P4K access strategies
- Add optional cached read path for performance-critical operations

---

## 7. Acceptance Criteria

- ✅ OpenPack → CDR parse → FOpen dispatcher flow verified end-to-end
- ✅ Mode flag (0–3) strategy order respected during file access
- ✅ Handle tag semantics correctly implemented (`0x0F…`, `0xFF…`, Untagged)
- ✅ FindP4KFileEntry_Internal returns correct SFileIndexInPak for all lookups
- ✅ Fatal error path through `FUN_14723f520` verified
- ✅ Cached read path: FOpen_Cached = dispatcher + FReadRaw + FClose
- ✅ Zero reliance on raw binary blob extraction from Data.p4k
- ✅ Casefold + CDR verify eliminates case-duplicate lookups