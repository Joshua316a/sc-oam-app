# Architecture Decision Record: React + FastAPI Hybrid Approach

## ADR Status: Accepted

### Context
The sc-oam-app project initially implemented a FastAPI backend that rendered HTML templates with inline CSS using CSS custom properties (`var(--sc-...)`). Browser rendering exhibited issues where CSS variables were not resolving correctly, resulting in White backgrounds instead of the intended Star Citizen color palette (`#12121a`, `#ff6b2c`, `#00d4aa`). Additionally, the inline HTML structure made maintenance difficult and did not support the 3D-like UI effects desired for the futuristic UI theme.

### Decision
Adopt a hybrid architecture where:
- **FastAPI** serves as a pure API backend serving JSON responses
- **React** (with Three.js and Tailwind CSS) serves as the frontend UI framework handling rendering, 3D effects, and user interaction

### Decision Drivers
1. **CSS Variable Resolution Failure**: The browser's CSS engine was failing to resolve `var(--sc-...)` in certain environments, resulting in White backgrounds instead of `#12121a` (dark navy). This was not a browser support issue (all modern browsers support `var()` since 2015-2016), but rather an environment-specific rendering problem.

2. **3D UI Requirements**: The desired futuristic UI with 3D-like effects requires JavaScript 3D libraries (Three.js) that cannot be easily embedded in FastAPI-rendered HTML.

3. **Maintainability**: Maintaining complex CSS with `var()` variables and inline styles is error-prone. Separating concerns into a dedicated frontend framework provides better maintainability.

4. **Type Safety**: TypeScript interfaces can be generated from FastAPI responses, ensuring type safety between frontend and backend.

### Considered Alternatives
| Approach | evaluation |
|----------|------------|
| **Full React Standalone** | Requires third-party services for authentication, data persistence, and state management. |
| **Pure FastAPI HTML Rendering** | CSS variable resolution failures, limited 3D capabilities, difficult maintenance of inline CSS. |
| **React + FastAPI (Chosen)** | Balanced approach: FastAPI handles API/backend, React handles UI/3D. Leverages existing FastAPI investment. |

### Status: Accepted
- ✅ FastAPI API-only mode implemented
- ✅ `static/combined.css` created with HEX values
- ✅ React frontend setup planned
- ⏳ React frontend development to follow

### Consequences
#### Positive
- ✅ Eliminated `var()` resolution issues
- ✅ Full 3D capabilities with Three.js
- ✅ Type-safe API contracts
- ✅ Unified color palette via HEX values
- ✅ Separation of concerns
- ✅ Scalable architecture for future features
- ✅ Stable agent identity via UUID5 GUID derived from machine-id + port
- ✅ Per-agent PostgreSQL schemas for cross-agent data access

#### Negative
- ⚠️ Two codebases to maintain
- ⚠️ Additional setup complexity
- ⚠️ API contract maintenance

### Change History
- **2026-11-17**: Initial ADR documentation
- **2026-11-27**: Added Agent Identity section — Game Agent UUID5 GUID derivation, per-agent PostgreSQL schemas, pause/resume extraction control
- **2026-11-27**: Added Agent Identity section — Game Agent UUID5 GUID derivation, per-agent PostgreSQL schemas, pause/resume extraction control
- **2026-12-02**: Added Database Architecture section — Multi-database isolation via `database_tag` column, Open/Closed state semantics, Table Viewer filtering

---

## Database Architecture

### Database Tag Isolation

All extracted data from Star Citizen `.p4k` archives is stored in shared PostgreSQL tables (`raw_entries`, `parsed_content`, `oam_records`). Each row is tagged with a `database_tag` column to support multi-database architecture where each extracted database has its own row set.

**Decision:** Add `database_tag` column to `raw_entries`, `parsed_content`, and `oam_records` tables to support multi-database isolation.

### Open/Closed State Semantics

The Open/Closed state determines which database is actively being viewed/edited in the Table Viewer. This is **frontend session state** that is independent of the `loaded_at` boolean field in `extraction_databases`.

| Field | Purpose | Type | Value Range |
|-------|---------|------|-------------|
| `enabled` | Visibility flag | boolean | `true` = visible in management list, `false` = hidden |
| `loaded_at` | Reference DB indicator | boolean | `True` = current Reference DB, `False` = not current |
| `openedDatabase` | Frontend session state | object\|null | The currently "open" database in the UI |

**Rules:**
1. Only one database can have `loaded_at = True` at any time.
2. Opening Database A sets `loaded_at = True` on A and `loaded_at = False` on all others.
3. Only one database can be "open" in the frontend at a time (`openedDatabase` state).
4. Opening DB A then opening DB B closes A automatically.
5. `isDatabaseOpen(db)` returns `True` only when `openedDatabase` matches `db` in frontend state — it does **not** fall back to `loaded_at`.

### Table Viewer Filtering by `database_tag`

When a database is opened, the Table Viewer queries **only** data belonging to that database:

| Table | Filter Condition |
|-------|-----------------|
| `raw_entries` | `WHERE database_tag = '4.10.2-LIVE-12913470_2026-12-01T20:50.db'` |
| `parsed_content` | `WHERE database_tag = '4.10.2-LIVE-12913470_2026-12-01T20:50.db'` |
| `oam_records` | `WHERE database_tag = '4.10.2-LIVE-12913470_2026-12-01T20:50.db'` |

**Before this fix:** All extracted data from all databases was mixed together in the Table Viewer regardless of which database was opened.

**After this fix:** Opening Database A shows only data from Database A. Opening Database B shows only data from Database B.

### Example Query Flow

1. User opens Database `4.10.2-LIVE-12913470_2026-12-01T20:50.db`
2. Frontend sets `openedDatabase = {build_number: 12913470, databaseName: "4.10.2-LIVE-12913470_2026-12-01T20:50.db"}`
3. Frontend sets `loaded_at = True` on this DB and `loaded_at = False` on all others
4. Table Viewer queries: `SELECT * FROM raw_entries WHERE database_tag = '4.10.2-LIVE-12913470_2026-12-01T20:50.db'`
5. User opens Database `4.9.0-OLD-12248363_2026-11-30T11:36.db`
6. Frontend sets `loaded_at = True` on OLD DB, `loaded_at = False` on LIVE DB
7. Table Viewer queries: `SELECT * FROM raw_entries WHERE database_tag = '4.9.0-OLD-12248363_2026-11-30T11:36.db'`

### Backup/Restore Combined Panel

The Backup/Restore UI is a **combined panel** that ignores the `enabled` flag and shows all PostgreSQL databases for backup/restore operations:
- Backup exports selected database as SQLite
- Restore lists backups matching the DB being restored from host's Backups folder

### API Endpoints for Database Management

| Endpoint | Method | Description |
|----------|--------|-------------|
| `POST /api/agents/builds/{build_number}/databases` | POST | Register extracted database |
| `DELETE /api/agents/builds/{build_number}/databases/{database_name}` | DELETE | Delete extracted database |
| `POST /api/agents/builds/{build_number}/databases/{database_name}/load` | POST | Load/switch to an extracted database |
| `GET /api/agents/builds/{build_number}/databases/{database_name}/tables` | GET | List tables in an extracted database |
| `GET /api/agents/builds/{build_number}/databases/{database_name}/tables/{table_name}/rows` | GET | Get paginated rows from a table |
| `POST /api/agents/builds/{build_number}/assign` | POST | Assign agent as extraction source for a build |
| `POST /api/agents/builds/{build_number}/extraction-lock` | POST | Acquire extraction lock |
| `DELETE /api/agents/builds/{build_number}/extraction-lock` | DELETE | Release extraction lock |

### Database Table Columns (Reference DB-related)

| Table | Column | Type | Constraints | Description |
|-------|--------|------|-------------|-------------|
| `raw_entries` | `database_tag` | VARCHAR | NOT NULL, INDEXED | Tags row with database_tag for multi-DB isolation |
| `parsed_content` | `database_tag` | VARCHAR | NOT NULL, INDEXED | Tags row with database_tag for multi-DB isolation |
| `oam_records` | `database_tag` | VARCHAR | NOT NULL, INDEXED | Tags row with database_tag for multi-DB isolation |
| `extraction_databases` | `database_tag` | VARCHAR | NOT NULL | Tags each database registration |
| `extraction_databases` | `enabled` | BOOLEAN | NOT NULL, DEFAULT false | Visibility flag for management list |
| `extraction_databases` | `loaded_at` | BOOLEAN | nullable=True | Reference DB indicator (`True` = current Reference DB) |
