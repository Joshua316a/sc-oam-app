from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime, Text, ARRAY, Integer, PrimaryKeyConstraint
from sqlalchemy.dialects.postgresql import UUID
from core.database import Base
from api.models.base import BaseTimeStamped
import uuid


class OamRecord(BaseTimeStamped, Base):
    """OAM DataCore record extracted from Game2.dcb.

    Mirrors the Star Citizen client's DataCore model: each record is
    keyed by its GUID (_RecordId_) and contains a record type, path
    string (resolved against Data.p4k), and typed properties.

    Per spec-dcb-entry-and-identifier-flow.md, OAM extracts DCB records
    BEFORE Data.p4k resolution, then resolves path strings against
    P4K CDR entries to build the GUID→P4K join model.

    Each record is tagged with job_id for partitioning (separation between
    extraction jobs) and database_tag for human-readable display/management.

    The primary key is composite (record_guid, job_id) so the same DataCore
    GUID can exist across different extraction jobs/builds.
    """

    __tablename__ = "oam_records"

    record_guid = Column(UUID(as_uuid=True), nullable=False)
    job_id = Column(String, nullable=False)
    database_tag = Column(String, nullable=True, index=True)
    phase_id = Column(String(64), nullable=True, index=True)  # phase/sub-phase that extracted this record
    record_type = Column(String(64), nullable=False, index=True)
    item_type_id = Column(Integer, nullable=True)
    subtype_id = Column(Integer, nullable=True)
    size_tier = Column(String(16), nullable=True)
    grade_tier = Column(String(16), nullable=True)
    manufacturer = Column(String(64), nullable=True)
    tags = Column(ARRAY(Text), nullable=True)
    p4k_path = Column(Text, nullable=True, index=True)
    p4k_entry_hash = Column(String(64), nullable=True)
    handle_tag = Column(String(8), nullable=True)
    is_valid = Column(Boolean, default=True, nullable=False)
    ingest_timestamp = Column(DateTime(timezone=True), nullable=False, default=datetime.now(timezone.utc))

    __table_args__ = (
        PrimaryKeyConstraint('record_guid', 'job_id', name='oam_records_pkey'),
    )

    def to_dict(self) -> dict:
        return {
            "record_guid": str(self.record_guid) if self.record_guid else None,
            "job_id": self.job_id,
            "database_tag": self.database_tag,
            "phase_id": self.phase_id,
            "record_type": self.record_type,
            "item_type_id": self.item_type_id,
            "subtype_id": self.subtype_id,
            "size_tier": self.size_tier,
            "grade_tier": self.grade_tier,
            "manufacturer": self.manufacturer,
            "tags": self.tags or [],
            "p4k_path": self.p4k_path,
            "p4k_entry_hash": self.p4k_entry_hash,
            "handle_tag": self.handle_tag,
            "is_valid": self.is_valid,
            "ingest_timestamp": self.ingest_timestamp.isoformat() if self.ingest_timestamp else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
