# Phase 2C — Item Definition Extraction Specification

**Version:** 1.0  
**Date:** 2026-12-05  
**Project:** sc-oam-app  
**Status:** Proposed  
**Applies to:** Reference DB Item Definition Extraction pipeline  
**Depends On:** Phase 1 extraction pipeline (`raw_entries` populated), Phase 0 (Game2.dcb parsed into `oam_records`)

---

## 1. Overview

Phase 2C defines how the extraction pipeline reads **actual item definition data** out of Star Citizen `.p4k` archives and stores it in PostgreSQL so it is queryable by the OAM frontend.

### Problem Statement

| Table | Contains | Example |
|-------|----------|-----------|
| `extraction_databases` | Database metadata (tag, environment, build) | `LIVE`, `12913470`, `enabled=true` |
| `raw_entries` | File metadata | `file_path`, `compressed_size`, `file_size`, `source_file` |
| `oam_records` | DataCore metadata (registry) | `record_type`, `manufacturer`, `p4k_path`, `raw_data` |
| **Actual item definition** | **Inside `.p4k` archives** | **Item definitions, XML/socpak content, protection values, durability** |

`oam_records` tells you **that** an item exists and **where** its file lives (`p4k_path`).  
It does **not** contain the full item definition (protection values, durability, weapon damage, etc.).  
That data lives inside the `.p4k` archive file at `p4k_path`.

`parsed_content` currently exists in the schema but is **empty** (0 rows in both LIVE and OLD databases). It was intended for parsed XML/socpak content but has never been populated.

**Phase 2C fills this gap** by reading the actual `.p4k` archives, parsing the item definition files inside, and storing them in PostgreSQL so they are queryable via SQL.

---

## 2. Target Schema

### Table: `item_definitions`

| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|
| `definition_id` | `UUID` | PRIMARY KEY | Unique definition identifier |
| `record_guid` | `UUID` | FK → `oam_records.record_guid` | Link to DataCore record |
| `item_type` | `VARCHAR(64)` | INDEXED | Item type (e.g., `Armor`, `Weapon`, `Vehicle`) |
| `item_subtype` | `VARCHAR(64)` | NULL | Sub-type (e.g., `Arms`, `Torso`, `Helmet`) |
| `item_name` | `VARCHAR(255)` | INDEXED | Display name (e.g., `ADP-mk4 Arms Woodland`) |
| `description` | `TEXT` | NULL | Human-readable description |
| `properties` | `JSONB` | DEFAULT `{}` | All item properties (protection values, durability, etc.) |
| `requirements` | `JSONB` | DEFAULT `{}` | Requirements (strength, level, etc.) |
| `tags` | `Text[]` | NULL | Tags array |
| `p4k_path` | `Text` | INDEXED | Path to source `.p4k` archive entry |
| `source_file` | `Text` | NULL | Source `.p4k` archive name |
| `database_tag` | `String` | INDEXED | Database tag (`{release_version}-{environment}-{build_number}`) |
| `job_id` | `String` | INDEXED | Extraction job identifier |
| `created_at` | `DateTime` | NOT NULL | Record creation timestamp |
| `updated_at` | `DateTime` | NOT NULL | Last update timestamp |

**Primary Key:** `definition_id`

**Indexes:**
- `idx_item_definitions_item_type` (`item_type`)
- `idx_item_definitions_item_subtype` (`item_subtype`)
- `idx_item_definitions_item_name` (`item_name`)
- `idx_item_definitions_p4k_path` (`p4k_path`)
- `idx_item_definitions_record_guid` (`record_guid`)
- `idx_item_definitions_database_tag` (`database_tag`)
- `idx_item_definitions_job_id` (`job_id`)
- `idx_item_definitions_properties` — GIN index on `properties` for JSONB querying

**Foreign Key:** `record_guid` → `oam_records.record_guid`

---

## 3. Data Flow

```
Game2.dcb (Phase 0)
    ↓
oam_records (record_guid, p4k_path, record_type)
    ↓
raw_entries (file_path, source_file, job_id)
    ↓
.read p4k archive at p4k_path
    ↓
Parse item definition file (XML/socpak/json)
    ↓
Store in item_definitions table
```

### Flow Summary

1. `get_database_table_rows` queries `raw_entries` for files matching item definition patterns (`.p4k` archives containing item XML/socpak)
2. For each `.p4k` file found, open the archive and read the specific file at `p4k_path`
3. Parse the item definition (XML/socpak/JSON)
4. Insert into `item_definitions` with the `record_guid` link back to `oam_records`

---

## 7. Implementation Notes

### Parsing Rules

| Rule | Description |
|------|-------------|
| **Archive Access** | `.p4k` archives are opened using `scdatatools` or `svarog` (see `docs/database/schema.md`) |
| **File Selection** | Only parse files where `file_path` matches item definition patterns (`.p4k` archives containing item XML/socpak) |
| **Encoding** | All `.p4k` archive contents are read as binary and decoded according to file type |
| **Duplicate Keys** | Same `definition_id` = same item definition; last write wins within a job |
| **Missing Files** | If a `.p4k` file referenced by `oam_records` cannot be found, log warning and skip |

### Python Implementation Example

```python
import json
import uuid
from pathlib import Path
from typing import Dict, Any, Optional
import scdatatools  # or scdatatools.p4k

class ItemDefinitionExtractor:
    """Extract item definitions from .p4k archives."""
    
    def __init__(self, p4k_path: str):
        self.p4k_path = Path(p4k_path)
    
    def extract_item_definitions(self, p4k_file_path: str) -> list[dict]:
        """Extract all item definitions from a .p4k archive."""
        results = []
        
        with scdatatools.open(p4k_file_path) as archive:
            # Iterate over files in the archive that match item definition patterns
            for archive_file in archive.iter_files():
                if self._is_item_definition_file(archive_file.path):
                    item_data = self._parse_item_file(archive_file)
                    if item_data:
                        results.append(item_data)
        
        return results
    
    def _is_item_definition_file(self, path: str) -> bool:
        """Check if a file path in the archive contains item definition data."""
        item_patterns = [
            '.p4k/item/',
            '.p4k/items/',
            '.socpak',
            '.xml',
        ]
        return any(pattern in path.lower() for pattern in item_patterns)
    
    def _parse_item_file(self, archive_file) -> Optional[dict]:
        """Parse a single item definition file from the archive."""
        try:
            content = archive_file.read()
            
            # Determine file type and parse accordingly
            if archive_file.path.endswith('.socpak'):
                return self._parse_socpak(content)
            elif archive_file.path.endswith('.xml'):
                return self._parse_xml(content)
            elif archive_file.path.endswith('.json'):
                return self._parse_json(content)
            else:
                return None
        except Exception as e:
            print(f"Failed to parse {archive_file.path}: {e}")
            return None
    
    def _parse_socpak(self, content: bytes) -> Optional[dict]:
        """Parse a .socpak file into item definition dict."""
        # Implementation depends on socpak format specification
        # Return dict with item_type, item_name, properties, etc.
        pass
    
    def _parse_xml(self, content: bytes) -> Optional[dict]:
        """Parse an XML item definition file."""
        import xml.etree.ElementTree as ET
        root = ET.fromstring(content)
        
        return {
            'item_name': root.findtext('name', ''),
            'description': root.findtext('description', ''),
            'properties': self._parse_properties(root.find('properties')),
            'requirements': self._parse_requirements(root.find('requirements')),
            'tags': [tag.text for tag in root.findall('tags/tag')],
        }
    
    def _parse_json(self, content: bytes) -> Optional[dict]:
        """Parse a JSON item definition file."""
        data = json.loads(content)
        return {
            'item_name': data.get('name', ''),
            'description': data.get('description', ''),
            'properties': data.get('properties', {}),
            'requirements': data.get('requirements', {}),
            'tags': data.get('tags', []),
        }
    
    def _parse_properties(self, element) -> dict:
        """Parse properties XML element into dict."""
        properties = {}
        for prop in element.findall('property'):
            properties[prop.get('name')] = prop.text
        return properties
    
    def _parse_requirements(self, element) -> dict:
        """Parse requirements XML element into dict."""
        requirements = {}
        for req in element.findall('requirement'):
            requirements[req.get('name')] = req.text
        return requirements
```

### Performance Considerations

| Consideration | Recommendation |
|---------------|----------------|
| **Batch Insert** | 1,000 records per transaction |
| **File Access** | Stream `.p4k` archive reads; don't load entire archive into memory |
| **Parallelism** | Parse multiple `.p4k` archives in parallel (one per file) |
| **Index Creation** | Create GIN index on `properties` after bulk load for faster queries |

---

## 12. Example Queries

### Find All Armor Pieces with Protection Values

```sql
SELECT 
    d.item_name,
    o.manufacturer,
    o.size_tier,
    d.p4k_path,
    d.raw_data->>'slot' AS armor_slot,
    o.raw_data->'protection' AS protection_values,
    r.file_path,
    r.file_size
FROM item_definitions d
JOIN oam_records o ON d.record_guid = o.record_guid
JOIN raw_entries r ON o.p4k_path = r.file_path
WHERE o.record_type = 'EntityClassDefinition'
  AND o.tags @> '["armor"]'
ORDER BY o.manufacturer, d.item_name;
```

### Find Helmets Specifically

```sql
SELECT 
    item_name,
    manufacturer,
    size_tier,
    raw_data->>'slot' AS slot,
    raw_data->'protection'->>'kinetic' AS kinetic_protection,
    raw_data->'protection'->>'energy' AS energy_protection,
    raw_data->'durability' AS durability
FROM item_definitions
WHERE item_type = 'Armor'
  AND raw_data->>'slot' = 'head'
ORDER BY manufacturer;
```

### Find All Items With Armor Rating > 50

```sql
SELECT 
    item_name,
    manufacturer,
    size_tier,
    (raw_data->'protection'->>'kinetic')::int AS kinetic_protection
FROM item_definitions
WHERE item_type = 'Armor'
  AND (raw_data->'protection'->>'kinetic')::int > 50
ORDER BY kinetic_protection DESC;
```

### Join All Three Tables for Complete Picture

```sql
SELECT 
    i.item_name,
    o.manufacturer,
    o.size_tier,
    o.grade_tier,
    i.raw_data->>'slot' AS slot,
    i.raw_data->'protection' AS protection,
    r.file_path,
    r.file_size,
    o.database_tag
FROM item_definitions i
JOIN oam_records o ON i.record_guid = o.record_guid
JOIN raw_entries r ON o.p4k_path = r.file_path
WHERE o.record_type = 'EntityClassDefinition'
  AND o.tags @> '["armor"]'
ORDER BY o.manufacturer, i.item_name;
```

---

## 12. Validation Checks

| Check | SQL Query | Expected Result |
|-------|-----------|-----------------|
| Item definitions exist | `SELECT COUNT(*) FROM item_definitions` | > 0 |
| All have record_guid | `SELECT COUNT(*) FROM item_definitions WHERE record_guid IS NULL` | 0 |
| All have p4k_path | `SELECT COUNT(*) FROM item_definitions WHERE p4k_path IS NULL` | 0 |
| Join consistency | `SELECT COUNT(*) FROM item_definitions i LEFT JOIN oam_records o ON i.record_guid = o.record_guid WHERE o.record_guid IS NULL` | 0 |
| Armor count | `SELECT COUNT(*) FROM item_definitions WHERE item_type = 'Armor'` | > 0 |

---

## 13. Sub-Phase Extension Guide

This document serves as the template for all future Phase 2 sub-phases. To add a new sub-phase:

### Step 1: Create Sub-Phase Section

```
## 12.X. Sub-Phase N — [Name]

### 11.X.1. Overview
[Description of what this sub-phase does]

### 11.X.2. Source Tables
| Table | Purpose |
|-------|---------|
| `raw_entries` | Source data |

### 11.X.3. Target Table
| Column | Type | Constraints | Description |
|--------|------|-------------|-------------|

### 11.X.4. Parsing Logic
[Step-by-step parsing logic]

### 11.X.5. Implementation Notes
[Implementation details]
```

### Step 2: Update This Document

Add the new sub-phase to:
1. Section 9 (Implementation Notes) — add parsing pattern reference
2. Section 10 (Validation Checks) — add validation queries
3. Section 11 (Sub-Phase Extension Guide) — add the new sub-phase section

### Step 3: Update Related Documentation

- Update `docs/database/schema.md` if new tables or columns are added
- Update `docs/architecture/reference-db-multi-schema-pattern.md` if new table schemas are added
- Update `docs/frontend/widget-library-design.md` if new UI components are needed

---

## 14. Related Documentation

| Document | Purpose |
|----------|---------|
| `docs/database/schema.md` | `raw_entries`, `oam_records`, `extraction_databases` table schemas |
| `docs/architecture/reference-db-multi-schema-pattern.md` | Multi-schema data access pattern |
| `docs/architecture/database-fingerprinting-pattern.md` — Database tagging and build fingerprinting |
| `docs/architecture/extraction-progress-reporting-pattern.md` — Real-time progress API |
| `docs/frontend/widget-library-design.md` — Widget library components for UI |
| `docs/frontend/layout-presentation-addendum.md` — Layout patterns, breakpoints, design tokens |

---

## 14. Change Log

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-12-05 | AI Assistant | Initial creation — Item Definition extraction specification |

---

**Status:** Proposed — Ready for implementation  
**Dependencies:** Phase 1 extraction (`raw_entries`, `oam_records` populated) must complete first  

**End of Document** — This document is a living specification. Additional sub-phases should be added to Section 12 as new parsers are defined.