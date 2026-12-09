"""conftest for API tests — patches SQLite for compatibility.

1. Patches OamRecord.tags column type from ARRAY(Text) to String so
   SQLite can render the table (SQLite doesn't support ARRAY).
2. Adds missing columns to extraction_jobs table for tests (content_filter,
   validate_correct) so the schema matches the SQLAlchemy models.
"""

import api.models.oam_record as oam_record_mod
from sqlalchemy import String

# Patch OamRecord.tags column type from ARRAY(Text) to String for SQLite
col = oam_record_mod.OamRecord.__table__.c.tags
col.type = String()

# Add missing columns to extraction_jobs table for tests
import api.models.extraction_job as ej_mod
from sqlalchemy import text as sql_text
from core.database import engine

try:
    with engine.connect() as conn:
        conn.execute(sql_text("ALTER TABLE extraction_jobs ADD COLUMN content_filter TEXT"))
        conn.execute(sql_text("ALTER TABLE extraction_jobs ADD COLUMN validate_correct TEXT"))
        conn.commit()
except Exception:
    # Columns may already exist — that's fine
    pass
