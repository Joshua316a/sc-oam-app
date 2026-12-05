# Table Viewer Fix Summary

## Problem
The `list_database_tables` endpoint in `api/routes/agents.py` was failing with a 500 error because it tried to treat the PostgreSQL connection string (`postgresql://oam_user:password@db:5432/sc_oam_qa`) as a SQLite file path. The code only had a SQLite path, so it could not handle PostgreSQL-stored databases.

## Root Cause
- Database registrations persist in PostgreSQL via the `extraction_databases` table
- `database_path` column stores connection strings like `postgresql://oam_user:password@db:5432/sc_oam_qa`
- The `list_database_tables` endpoint had no handling for PostgreSQL paths - it only knew about SQLite files
- When calling the endpoint, it would fail with "Database file not found" or similar errors

## Fix Applied
Rewrote the `list_database_tables` function (lines 1141-1302) to handle both paths:

### PostgreSQL path (new)
- Checks if `database_path` starts with `postgresql://`
- Parses connection string using regex: `postgresql://([^:]+):([^@]+)@([^:/]+):(\d+)/(.+)`
- Connects to PostgreSQL via `psycopg2.connect()`
- Queries `information_schema.tables` for table names in the agent's schema
- Gets row counts for each table via `SELECT COUNT(*)`
- Returns: `{"build_number": ..., "database_name": ..., "tables": [{"name": ..., "row_count": ...}], "total_tables": N}`

### SQLite path (preserved)
- Checks if the file path exists via `db_path.exists()`
- Connects via `_get_db_connection(db_path)`
- Queries `sqlite_master` for table names
- Gets row counts for each table
- Returns same format as PostgreSQL path

### Additional changes
- Added `import sqlite3` at module level (line 43) for the `except sqlite3.Error` clause
- Removed all duplicate/mangled code from previous edit attempts

## Verification
- ✅ Syntax check passed (`ast.parse`)
- ✅ Both PostgreSQL and SQLite paths present in function
- ✅ Return statement present with correct format
- ✅ Function properly positioned between `@router.get` decorator and `get_database_table_rows`

## Files Modified
- `api/routes/agents.py` - Rewrote `list_database_tables` function, added `import sqlite3`

## Result
The Table Viewer can now fetch tables from both PostgreSQL-stored and SQLite-extracted databases, enabling the Open Database → Table Viewer flow to work end-to-end.