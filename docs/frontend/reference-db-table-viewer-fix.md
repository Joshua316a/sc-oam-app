# Reference DB Table Viewer Fix — Duplicate Columns & Broken UI

## Summary

This document covers the fixes applied to resolve:

1. **Duplicate column rendering** in the Table Viewer for `raw_entries` and `oam_records` tables
2. **Missing Table Viewer UI** in `ReferenceDbControl.tsx` (accidentally removed during JSX rewrite)
3. **Build errors** in `ReferenceDbControl.tsx` and `RefDbTableViewerControl.tsx` (malformed JSX)

---

## Root Cause: Duplicate Columns

### The SQL Query Bug

The `get_database_table_rows` endpoint in `api/routes/agents.py` queried `information_schema.columns` **without filtering by schema**:

```sql
-- Before (buggy): scans ALL schemas
SELECT column_name, data_type 
FROM information_schema.columns 
WHERE table_name = :table_name 
ORDER BY ordinal_position
```

### Why Duplicates Appear

Each Game Agent receives a **dedicated PostgreSQL schema** at registration (`agent_<suffix>`), created by `_create_agent_db_credentials()` in `api/routes/agents.py`. The Game Agent writes extracted data (`raw_entries`, `oam_records`, `parsed_content`) into its own schema:

```python
pg_sql.Identifier(self.db_schema) if self.db_schema else pg_sql.Identifier("public")
```

This means `raw_entries` can exist in multiple schemas:
- `public` (Core's canonical schema)
- `agent_abc123` (Game Agent 1)
- `agent_def456` (Game Agent 2)
- etc.

The unfiltered `information_schema.columns` query returns the column list from **each schema** where that table name exists, producing duplicate column entries in the API response.

### Why `extraction_databases` Was Not Affected

`extraction_databases` is Core's metadata/registry table and only exists in `public`, not in any agent schema. The unfiltered query returned its columns exactly once.

### The Fix

Added `AND table_schema = 'public'` to restrict the query to Core's canonical schema:

```sql
-- After (fixed): only public schema
SELECT column_name, data_type 
FROM information_schema.columns 
WHERE table_name = :table_name 
  AND table_schema = 'public'
ORDER BY ordinal_position
```

**File:** `api/routes/agents.py` — `get_database_table_rows` function

---

## Data Separation Model

| Concern | Mechanism | Scope |
|---------|-----------|-------|
| Per-Agent isolation | PostgreSQL **schemas** (`agent_<suffix>`) | Completely separate physical tables |
| Per-Environment isolation | `job_id` in composite PK | Same table, different rows |
| Per-Run isolation | `job_id` in composite PK | Same table, different rows |
| Database metadata | `extraction_databases` table in `public` | Core's tracking/registry |

### Multiple Extraction Runs in Same Environment

Multiple runs in the same environment (same agent) coexist in the same physical table, distinguished by `job_id`:

| file_path | source_file | job_id |
|-----------|-------------|--------|
| `/Data.p4k/xyz` | `Data.p4k` | `extract-001` |
| `/Data.p4k/xyz` | `Data.p4k` | `extract-002` |

The Table Viewer filters by `job_id` when loading rows:

```sql
WHERE COALESCE(job_id, database_tag) = :job_id
```

### `extraction_databases` Is Not a RefDb Data Table

`extraction_databases` is Core's tracking/registry table ("card catalog"). The actual RefDb data (`raw_entries`, `oam_records`, `parsed_content`) lives in separate physical tables in `public` or agent schemas.

---

## Frontend Fixes

### Problem

During a previous JSX rewrite of `ReferenceDbControl.tsx`, the following were accidentally removed:

1. The `DatabaseBrowserControl` component (the actual Table Viewer UI that renders columns in `<thead>` and data rows in `<tbody>`)
2. Table viewer state declarations (`dbTables`, `dbTableColumns`, `dbTableRows`, etc.)
3. The malformed `COMMAND_MENU_ITEMS.map()` block leaked JSX into a `style` object, causing build errors

### Changes

#### `web/src/components/Layout/ReferenceDbControl.tsx`

- Restored table viewer state declarations:
  - `dbTables`, `setDbTables`
  - `dbTablesLoading`, `setDbTablesLoading`
  - `dbTablesDb`, `setDbTablesDb`
  - `dbTableRows`, `setDbTableRows`
  - `dbTableColumns`, `setDbTableColumns`
  - `dbTableLoading`, `setDbTableLoading`
  - `dbTableName`, `setDbTableName`
  - `dbTablePage`, `setDbTablePage`
  - `dbTableTotalPages`, `setDbTableTotalPages`
  - `dbTableTotalCount`, `setDbTableTotalCount`
  - `dbTableSearch`, `setDbTableSearch`

- Restored `DatabaseBrowserControl` component with:
  - Table selection dropdown
  - Search/filter input
  - Paginated table rendering (columns once in `<thead>`, rows in `<tbody>`)
  - "Select Database" button to return to landing view

- Conditional rendering: when a database is opened, the Table Viewer replaces the landing cards

#### `web/src/components/Layout/RefDbTableViewerControl.tsx`

- Fixed the same malformed JSX block (replaced broken `COMMAND_MENU_ITEMS.map()` with static card divs)
- Renamed export from `ReferenceDbControl` to `RefDbTableViewerControl` to match the import in `App.tsx`

---

## Build Verification

```
✅ Vite build succeeds
✅ Post-build verification PASSED
  ✅ ThreeCanvas correctly absent
  ✅ Pp / LogoCanvas found
  ✅ video / branding found
  ✅ muted (for autoplay) found
  ✅ Old ThreeCanvas bundle correctly absent
  ✅ Old LogoCanvas references correctly absent
  ✅ Group boxes: 5 groups with width="80%" prop
```

---

## Files Changed

| File | Change |
|------|--------|
| `api/routes/agents.py` | Added `AND table_schema = 'public'` to columns query |
| `web/src/components/Layout/ReferenceDbControl.tsx` | Restored Table Viewer state + `DatabaseBrowserControl` component |
| `web/src/components/Layout/RefDbTableViewerControl.tsx` | Fixed malformed JSX; renamed export to `RefDbTableViewerControl` |
