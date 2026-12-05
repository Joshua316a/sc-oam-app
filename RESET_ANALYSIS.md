# System Reset Database State Analysis

## Function: `DELETE /api/agents/system/reset`

### What Gets Cleared

**In-Memory Data Stores:**
- `_agents` - All registered agents
- `_game_builds` - All game build registrations
- `_extraction_jobs` - All extraction jobs
- `_known_agent_guids` - All known agent GUIDs
- `_build_extraction_source` - Build extraction source assignments
- `_build_extraction_lock` - Extraction locks

**PostgreSQL Tables:**
- `extraction_databases` - All extracted database metadata rows deleted
- `extraction_jobs` - All job records deleted
- `agent_configs` - All agent configs deleted

### What Does NOT Get Cleared (or how it works)

**JSON Files**: The system_reset function claims to "overwrite all persisted JSON files with empty state," but:
- `_save_extraction_databases()` is a no-op - extraction databases are stored in PostgreSQL, not JSON
- `_GAME_BUILDS_PATH` JSON file IS saved (via `_save_game_builds()`)
- Extraction databases survive container restarts via the `production_db` PostgreSQL volume

**Only One Database Can Be "Open" at a Time**: The system enforces that only one database across all environments and types can have `enabled=True` and `loaded_at` set. The `system_reset` deletes ALL records, so this constraint is automatically resolved.

### After System Reset

✅ **ExtractionDatabase table in PostgreSQL is empty**  
✅ **All in-memory agent/build/job/guid locks are cleared**  
✅ **No database should appear as "open" or "loaded"**  
✅ **Frontend should show empty database list**

### Potential Issues Causing Confusion

1. **Frontend not refreshing**: After reset, the UI might need a manual refresh or page reload to show the cleared state

2. **Misunderstanding of "reset"**: The function *deletes* databases rather than just "closing" them. If databases were previously loaded, they are removed entirely.

3. **Zero databases_cleared count**: If no ExtractionDatabase records existed when reset was called, the returned count will be 0, which might seem unexpected given the "all data cleared" message.

4. **Race conditions**: If another process is simultaneously adding databases while reset runs, there could be timing issues (though the locks should prevent this).

### Fix Suggestions

If users experience confusion about database state after reset:

1. **Force frontend refresh**: After calling `system_reset`, reload the database list from the API
2. **Clearer messaging**: The return message could clarify that databases are deleted, not just closed
3. **Pre-reset validation**: Check if any databases are "open" and warn the user before resetting
4. **Post-reset verification**: API endpoint to verify databases are truly cleared (`GET /api/agents/databases` should return empty list)

### Verification

To verify a proper system reset:
```bash
# After reset, check databases are cleared
curl http://localhost:8000/api/agents/databases
# Should return: {"databases": [], "total": 0}

# Also check
curl http://localhost:8000/api/agents/builds/{bn}/databases
# Should return: empty list
```