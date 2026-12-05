from datetime import datetime, timezone
import time
from typing import Any, Dict, List, Optional

from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime
from sqlalchemy.dialects.postgresql import JSONB

from core.database import Base
from api.models.base import BaseTimeStamped


class ExtractionDatabase(BaseTimeStamped, Base):
    """Extracted database registration stored in PostgreSQL.

    This is the source of truth for extracted database metadata.
    Survives container rebuilds via the production_db volume.

    Database Types:
      - reference: Read-only, built from Star Citizen Game Data (p4k archives)
      - profile:   Read-write, per-player or per-organisation data
      - log_analysis: Read-write, built from Game log files by Game Agent
      - game_config: Read-write, player game configuration settings
      - management:  Read-write, OAM management/control data

    Only one database per (environment, database_type) can be "enabled" (open)
    at any given time. Only one database across ALL types can be "open"
    (loaded_at set) at any given time. Boolean field: True = open/active, False/null = not open/closed
    """

    __tablename__ = "extraction_databases"

    id = Column(Integer, primary_key=True, index=True)
    build_number = Column(Integer, nullable=False, index=True)
    database_path = Column(String, nullable=False)
    database_name = Column(String, nullable=False)
    environment = Column(String, nullable=False)
    release_version = Column(String, nullable=False)
    release_date = Column(String, nullable=True)
    database_tag = Column(String, nullable=False, index=True)
    job_id = Column(String, nullable=True, index=True)
    extracted_by = Column(String, nullable=False)
    extracted_at = Column(Float, nullable=False, default=lambda: time.time())
    sqlite_cache_path = Column(String, nullable=True, comment="Path to SQLite cache file for Table Viewer browsing")
    loaded_at = Column(Boolean, nullable=True)
    record_counts = Column(JSONB, default={}, nullable=False)
    file_size_bytes = Column(Integer, nullable=True)
    phase_status = Column(JSONB, nullable=True)

    # Database type classification
    database_type = Column(String, nullable=False, default="reference", index=True)
    # Whether writes are allowed (False for reference, True for profile/log/config/management)
    is_read_only = Column(Boolean, nullable=False, default=True, index=True)
    # Whether this database is currently the active/open one
    enabled = Column(Boolean, nullable=False, default=False, index=True)
    # Which agent_id has this database open (for read-write profile/config/log dbs)
    locked_by_agent_id = Column(String, nullable=True, index=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "build_number": self.build_number,
            "database_path": self.database_path,
            "database_name": self.database_name,
            "environment": self.environment,
            "release_version": self.release_version,
            "release_date": self.release_date,
            "database_tag": self.database_tag,
            "job_id": self.job_id,
            "extracted_by": self.extracted_by,
            "extracted_at": self.extracted_at,
            "sqlite_cache_path": self.sqlite_cache_path,
            "loaded_at": bool(self.loaded_at) if self.loaded_at is not None else None,
            "record_counts": self.record_counts or {},
            "file_size_bytes": self.file_size_bytes,
            "phase_status": self.phase_status,
            "database_type": self.database_type,
            "is_read_only": self.is_read_only,
            "enabled": self.enabled,
            "locked_by_agent_id": self.locked_by_agent_id,
        }
