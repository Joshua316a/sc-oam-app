# Phase 2 — Reference DB Localization Parsing Specification

## Document Information

| Field | Value |
|-------|-------|
| **Document** | Phase 2 — Reference DB Localization Parsing Specification |
| **Version** | 1.0 |
| **Status** | Proposed — Ready for Implementation |
| **Parent Phase** | Phase 1 — Extraction Pipeline (raw_entries, oam_records tables populated) |
| **Sub-Phase** | 2.1 — Localization Table Parser |
| **Related Docs** | `docs/architecture/reference-db-multi-schema-pattern.md`, `docs/architecture/database-fingerprinting-pattern.md`, `docs/database/schema.md` |

---

## 1. Purpose

This document defines the **Phase 2 Localization Parsing** specification for the sc-oam-app Reference DB extraction pipeline. It describes how extracted `.ini` localization files from Star Citizen `.p4k` archives are parsed into a unified, queryable database table.

This document serves as the **template for all future Phase 2 sub-phases**. As additional parsers are defined (e.g., for other data types), they should be added as new sub-sections following the same structure.

---

## 2. Scope

### In Scope

| Item | Description |
|------|-------------|
| **Source** | `Data/Localization/<language>/global.ini` inside `.p4k` archives |
| **Tables** | `raw_entries` (source), `localization_*` (target) |
| **Languages** | 11 languages (see Section 4) |
| **Output** | Unified localization table with key-value pairs per language |

### Out of Scope

- Audio localization (`.wem`, `.caf` audio files)
- Texture localization (`.dds` texture files)
- Non-localization `.ini` files outside `Data/Localization/`
- Game logic or gameplay data parsing

---

## 3. Route Table (Reference DB Control)

| Route | Component | Purpose |
|-------|-----------|---------|
| `/refdb` | `ReferenceDbControl` | Landing page — command menu grid |
| `/refdb/create` | `RefDbCreateControl` | Create new reference database |
| `/refdb/manage` | `RefDbManageControl` | Open, close, enable/disable databases |
| `/refdb/backup-restore` | `RefDbBackupRestoreControl` | Backup/restore databases |
| `/refdb/table-viewer` | `RefDbTableViewerControl` | Browse table content of open database |
| `/refdb/log-viewer` | `RefDbLogViewerControl` | View extraction job logs |
| `/refdb/phase-status` | `RefDbPhaseStatusControl` | View extraction phase status |

---

## 4. Route Table (Reference DB Control)

| Route | Component | Purpose |
|-------|-----------|---------|
| `/refdb` | `ReferenceDbControl` | Landing page — card menu grid, no sidebar |
| `/refdb/create` | `RefDbCreateControl` | Create Database — initiate extraction |
| `/refdb/manage` | `RefDbManageControl` | Manage Database — open, close, enable/disable |
| `/refdb/backup-restore` | `RefDbBackupRestoreControl` | Backup & Restore — backup/restore databases |
| `/refdb/table-viewer` | `RefDbTableViewerControl` | Table Viewer — browse table content |
| `/refdb/log-viewer` | `RefDbLogViewerControl` | Log Viewer — view extraction job logs |
| `/refdb/phase-status` | `RefDbPhaseStatusControl` | Phase Status — view extraction phase status |
| `/refdb/jobs` | `JobHistoryControl` | Job History — view extraction job history |

---

## 5. Layout Patterns

### 5.1 Landing Page (`/refdb`)

| Property | Value |
|----------|-------|
| Container | `position: absolute; top: 64px; left: 3%; right: 3%; bottom: 48px` |
| Scroll | `overflowY: auto; overflowX: hidden` |
| Display | `flex column` |
| Content width | Extends into sidebar area (3% gaps on all sides) |
| Top edge | Pinned to Header bottom (48px + 16px gap) |
| Bottom edge | Pinned to Footer top (48px) |

Cards use CSS Grid: `repeat(auto-fit, minmax(280px, 1fr))` with `gap: 0.5rem`.

### 5.2 Sub-Feature Pages (`/refdb/*`)

| Property | Value |
|----------|-------|
| Sidebar | `RefDbSidebar` — fixed width (220px), positioned at left |
| Content container | `position: absolute; top: 64px; left: 3%; right: 3%; bottom: 48px` |
| Sidebar gap | 20px (220px sidebar + 20px = 240px content start) |
| Scroll | `overflowY: auto; overflowX: hidden` |

---

## 6. Source Data Schema

### Source Table: `raw_entries` (PostgreSQL)

| Column | Type | Description |
|--------|------|-------------|
| `file_path` | `TEXT` | Full file path within `.p4k` archive |
| `compressed_size` | `INTEGER` | Compressed file size |
| `file_size` | `INTEGER` | Uncompressed file size |
| `source_file` | `TEXT` | Source `.p4k` archive name |
| `job_id` | `String` | Extraction job ID |
| `database_tag` | `String` | Database tag (`{version}-{env}-{build}`) |

### Filter for Localization Files

```sql
WHERE table_name = 'raw_entries'
  AND file_path LIKE 'Data/Localization/%/global.ini'
```

### Expected File Count

| Database | Build | Release | raw_entries Count | `global.ini` Files |
|----------|-------|---------|-------------------|-------------------|
| OLD | 12248363 | 4.9.0 | 1,364,107 | 11 |
| LIVE | 12913470 | 4.10.2 | 1,379,308 | 11 |

### File Size Hierarchy (LIVE Database)

| Language | File Size | Role |
|----------|-----------|------|
| English | 10,616,533 bytes | **Master** |
| Korean | 2,835,781 bytes | Overlay |
| French | 2,818,141 bytes | Overlay |
| Portuguese (Brazil) | 2,736,965 bytes | Overlay |
| Italian | 2,716,630 bytes | Overlay |
| Spanish (Spain) | 2,703,892 bytes | Overlay |
| German | 2,470,474 bytes | Overlay |
| Chinese (Simplified) | 2,279,535 bytes | Overlay |
| Spanish (Latin America) | 2,399,897 bytes | Overlay |
| Japanese | 1,710,940 bytes | Overlay |
| Chinese (Traditional) | 192,886 bytes | Overlay |

---

## 7. Target Schema

### Table: `localization_entries`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `locale_key` | `VARCHAR(255)` | PART OF PK | Unique localization key (e.g., `ui.main_menu.start_game`) |
| `language_code` | `VARCHAR(10)` | PART OF PK | ISO language code (`en`, `de`, `fr`, `es`, `es_BR`, `it`, `ja`, `ko`, `pt_BR`, `zh_CN`, `zh_TW`) |
| `en_text` | `TEXT` | NOT NULL | English source text (master) |
| `en_context` | `TEXT` | NULL | Optional context/description from English `.ini` |
| `translated_text` | `TEXT` | NULL | Translated text in target language |
| `is_translated` | `BOOLEAN` | DEFAULT FALSE | TRUE if translation exists, FALSE if fallback to English |
| `source_file` | `VARCHAR(255)` | NULL | Source `.ini` file path |
| `updated_at` | `TIMESTAMP` | DEFAULT NOW() | Last update timestamp |

**Primary Key:** `(locale_key, language_code)`

**Indexes:**
- `idx_localization_locale` (`locale_key`)
- `idx_localization_lang` (`language_code`)
- `idx_localization_lang_key` (`language_code`, `locale_key`)

---

## 8. Parsing Logic

### Phase 2A — Parse English (Master)

1. Read `Data/Localization/english/global.ini`
2. Parse INI file into key-value pairs
3. Insert each key-value pair with `language_code = 'en'`
4. Store `locale_key`, `en_text`, `en_context` (from section headers or comments)

### Phase 2B — Parse Other Languages (Overlays)

For each language `LANG`:

1. Read `Data/Localization/<lang>/global.ini`
2. Parse INI file into key-value pairs
3. For each key:
   - **If key EXISTS in English master:** Update existing row:
     - Set `translated_text` = value
     - Set `is_translated = TRUE`
   - **If key does NOT exist in English:** Insert new row:
     - `locale_key` = key
     - `en_text` = NULL
     - `translated_text` = value
     - `is_translated` = TRUE
4. Mark any `en_text` entries without matching translation as `is_translated = FALSE`

### Fallback Logic (UI Display)

```sql
SELECT COALESCE(translated_text, en_text, locale_key) AS display_text
FROM localization_entries
WHERE locale_key = :key
  AND language_code = :lang;
```

### Example Data

| locale_key | en_text | language_code | translated_text | is_translated |
|------------|---------|---------------|-----------------|---------------|
| `ui.main.start` | `Start Game` | `en` | `Start Game` | TRUE |
| `ui.main.start` | `Start Game` | `de` | `Spiel starten` | TRUE |
| `ui.main.start` | `Start Game` | `fr` | `Démarrer le jeu` | TRUE |
| `ui.main.start` | `Start Game` | `zh_TW` | NULL | FALSE |
| `ui.menu.settings` | `Settings` | `en` | `Settings` | TRUE |
| `ui.menu.settings` | `Settings` | `ja` | `設定` | TRUE |

---

## 9. Implementation Notes

### Parsing Rules

| Rule | Description |
|------|-------------|
| **INI Format** | Standard INI with `[section]` headers and `key = value` pairs |
| **Section Handling** | Sections flattened into key names (e.g., `[menu].start` → `menu.start`) |
| **Encoding** | UTF-8 |
| **Comments** | Lines starting with `#` or `;` are ignored |
| **Empty Values** | Stored as empty string `''`, not NULL |
| **Duplicate Keys** | Last occurrence wins within a single file |

### Implementation Example (Python)

```python
import configparser
from pathlib import Path

def parse_ini_file(filepath: Path) -> dict[str, str]:
    """Parse INI file and return dict of key-value pairs."""
    config = configparser.ConfigParser()
    config.read(filepath, encoding='utf-8')
    
    entries = {}
    for section in config.sections():
        for key, value in config.items(section):
            full_key = f"{section}.{key}" if section != 'DEFAULT' else key
            entries[full_key] = value
    return entries

def load_all_languages(base_path: Path) -> dict[str, dict[str, str]]:
    """Load all language INI files into dictionary."""
    languages = {
        'en': 'english',
        'de': 'german_(germany)',
        'fr': 'french_(france)',
        'es': 'spanish_(spain)',
        'es_BR': 'spanish_(latin_america)',
        'it': 'italian_(italy)',
        'ja': 'japanese_(japan)',
        'ko': 'korean_(south_korea)',
        'pt_BR': 'portuguese_(brazil)',
        'zh_CN': 'chinese_(simplified)',
        'zh_TW': 'chinese_(traditional)',
    }
    
    all_entries = {}
    for lang_code, lang_folder in languages.items():
        ini_path = base_path / lang_folder / 'global.ini'
        if ini_path.exists():
            all_entries[lang_code] = parse_ini_file(ini_path)
    
    return all_entries
```

### Performance Considerations

| Consideration | Recommendation |
|---------------|----------------|
| **Batch Size** | 1,000 rows per INSERT/UPDATE batch |
| **Indexes** | `(language_code, locale_key)` for fast lookups |
| **Transactions** | Wrap each language load in a single transaction |
| **Memory** | Load one language at a time to avoid memory bloat |

---

## 10. Validation Checks

| Check | SQL Query | Expected Result |
|-------|-----------|-----------------|
| English completeness | `SELECT COUNT(*) FROM localization_entries WHERE language_code = 'en'` | > 0 |
| All languages present | `SELECT COUNT(DISTINCT language_code) FROM localization_entries` | = 11 |
| No orphaned translations | `SELECT COUNT(*) FROM localization_entries WHERE en_text IS NULL AND translated_text IS NOT NULL` | 0 (unless language-specific keys) |
| No missing translations | `SELECT COUNT(*) FROM localization_entries WHERE language_code = 'en' AND is_translated = FALSE` | 0 (English is master) |
| Row count estimate | `SELECT COUNT(*) FROM localization_entries` | ≈ English keys × number of languages |

---

## 11. Sub-Phase Extension Guide

This document serves as the template for all future Phase 2 sub-phases. To add a new sub-phase:

### Step 1: Create Sub-Phase Section

Add a new section following this template:

```
## 11.1. Sub-Phase N — [Name]

### 11.1.1. Overview
[Description of what this sub-phase does]

### 11.1.2. Source Tables
| Table | Purpose |
|-------|---------|
| `raw_entries` | Source data |

### 11.1.3. Target Table
| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|

### 11.1.4. Parsing Logic
[Step-by-step parsing logic]

### 11.1.5. Implementation Notes
[Implementation details]
```

### Step 2: Update This Document

Add the new sub-phase to:
1. Section 9 (Implementation Notes) — add parsing pattern reference
2. Section 10 (Validation Checks) — add validation queries
3. This section (Section 11) — add the new sub-phase section

### Step 3: Update Related Documentation

- Update `docs/architecture/reference-db-multi-schema-pattern.md` if new tables are added
- Update `docs/database/schema.md` if new tables or columns are added
- Update `docs/frontend/widget-library-design.md` if new UI components are needed

---

## 12. Related Documentation

| Document | Purpose |
|----------|---------|
| `docs/database/schema.md` | Database schema, `raw_entries`, `oam_records`, `extraction_databases` tables |
| `docs/architecture/reference-db-multi-schema-pattern.md` | Multi-schema data access pattern |
| `docs/architecture/database-fingerprinting-pattern.md` — Database tagging and build fingerprinting |
| `docs/architecture/database-count-cap-pattern.md` — Database count cap and pruning |
| `docs/architecture/extraction-progress-reporting-pattern.md` — Real-time progress API |
| `docs/frontend/widget-library-design.md` — Widget library components for UI |
| `docs/frontend/layout-presentation-addendum.md` — Layout patterns, breakpoints, design tokens |

---

## 13. Change Log

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-12-05 | AI Assistant | Initial creation — Reference DB localization parsing specification with `localization_entries` table design, parsing logic, and sub-phase extension template |

---

**End of Document** — This document is a living specification. Additional sub-phases should be added to Section 11 as new parsers are defined.