# Database Fingerprinting & Re-Extraction Blocking Pattern

**Version:** 1.0  
**Date:** 2026-12-05  
**Project:** sc-oam-app  
**Status:** Complete  
**Applies to:** `api/routes/agents.py` — database registration with `database_tag`; `core_lib/patch_notes.py` — build version resolution

---

## 1. Overview

The Database Fingerprinting pattern tags each extracted database with a **composite identifier** combining release version, environment, and build number. This tag is used to:

- Group databases by release for lookup and management
- **Block re-extraction** of the same build unless the build number is newer
- Prevent duplicate database registrations across multiple Game Agents on the same host

**Tag format:** `{release_version}-{environment}-{build_number}`  
**Example:** `4.10.3-LIVE-12913470`

---

## 2. Database Tag Structure

| Component | Source | Example |
|-----------|--------|---------|
| `release_version` | Build metadata | `4.10.3` |
| `environment` | Deployment env | `LIVE` |
| `build_number` | Build identifier | `12913470` |

**Combined tag:** `4.10.3-LIVE-12913470`

---

## 3. Re-Extraction Blocking Logic

When a new database is registered, Core checks for an existing database with the same `database_tag`:

### Decision Tree

```
Existing DB with same tag?
  │
  ├─ NO → Allow registration (new database)
  │
  ├─ YES → Check build numbers
  │   │
  │   ├─ Existing build_number >= New build_number
  │   │   → Block re-extraction (return error)
  │   │
  │   ├─ Existing build_number < New build_number
  │   │   → Allow re-extraction (newer build)
  │   │
  │   └─ Existing DB is empty (0 rows)
  │       → Delete existing, allow re-extraction
```

### Code Implementation

```python
# api/routes/agents.py — database registration
existing = db.query(ExtractionDatabase).filter(
    ExtractionDatabase.database_tag == database_tag
).first()

if existing:
    existing_raw = existing.record_counts or {}
    existing_count = sum(existing_raw.values()) if isinstance(existing_raw, dict) else 0
    
    if existing.build_number >= build_number:
        if existing_count > 0:
            # Block: same or older build with data already exists
            return {
                "status": "blocked",
                "message": f"Database tag '{database_tag}' already exists "
                           f"(build {existing.build_number} >= {build_number}). "
                           f"Re-extraction blocked."
            }
        # Existing DB is empty — delete it to allow re-extraction
        db.delete(existing)
        db.commit()
    # Build number is newer — allow re-extraction (fall through)
```

---

## 4. Build Version Resolution

Build version information comes from `core_lib/patch_notes.py`, which resolves:

| Field | Source | Example |
|-------|--------|---------|
| `release_version` | Patch notes / build metadata | `4.10.3` |
| `release_date` | Patch notes / build metadata | `2026-12-01` |
| `build_number` | Build identifier | `12913470` |

---

## 5. Related Code

| File | Line(s) | Purpose |
|------|---------|---------|
| `api/routes/agents.py` | — | Database registration with tag check |
| `api/models/extraction_database.py` | 39 | `database_tag` column |
| `api/models/extraction_database.py` | 67 | `database_tag` in `to_dict()` |
| `core_lib/patch_notes.py` | — | Build version resolution |
| `web/src/components/Layout/ReferenceDbControl.tsx` | — | Frontend displays tag in UI |

---

## 6. Design Decisions

| Decision | Rationale |
|----------|-----------|
| Tag = version + environment + build | Uniquely identifies a database across all environments |
| Block same-or-older builds | Prevents duplicate extraction work and data churn |
| Allow newer builds | Supports re-extraction when a build is updated |
| Allow empty DB replacement | Failed extractions can be retried without consuming a slot |
| Build number comparison (not timestamp) | Build numbers are monotonically increasing; timestamps can be ambiguous |

---

## 7. Failure Modes

| Scenario | Behavior |
|----------|----------|
| Same agent re-extracts same build | Blocked (build_number >= existing) |
| Different agent re-extracts same build | Blocked (same tag, same build_number) |
| New build number for same tag | Allowed (newer build) |
| Empty DB from failed extraction | Replaced; re-extraction allowed |
| Race condition (two agents register simultaneously) | Database transaction serializes; second may see existing DB |

---

## 8. Why This Matters

Without fingerprinting and re-extraction blocking:

- Multiple Game Agents on the same host would each extract and register the same database
- Each extraction reads hundreds of MBs to GBs of `.p4k` data → excessive I/O
- PostgreSQL would accumulate duplicate database registrations
- Disk space would be exhausted by duplicate databases

With fingerprinting:

- Same tag → block re-extraction (unless newer build)
- Each physical host maps to exactly one database per build
- Disk usage is bounded by the number of unique builds, not the number of agents

---

## 9. Related Documentation

- `docs/database/schema.md` — `extraction_databases` table schema, `database_tag` field
- `docs/architecture/reference-db-multi-schema-pattern.md` — Multi-schema data access pattern
- `docs/architecture/database-count-cap-pattern.md` — Database count cap and pruning
- `docs/architecture/serial-extraction-lock-pattern.md` — Serial extraction lock pattern
