from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, BigInteger, DateTime, Text, UniqueConstraint, PrimaryKeyConstraint
from sqlalchemy.dialects.postgresql import JSONB
from core.database import Base
from api.models.base import BaseTimeStamped


class RawEntry(BaseTimeStamped, Base):
    """Raw file metadata extracted from .p4k archives.

    Written first to SQLite (transaction cache) by the extraction pipeline,
    then synced to PostgreSQL as extraction runs.

    Each record is tagged with job_id for partitioning (separation between
    extraction jobs) and database_tag for human-readable display/management.

    The primary key is composite (file_path, source_file, job_id) so the
    same file entry can exist across different extraction jobs/builds.
    """

    __tablename__ = "raw_entries"

    job_id = Column(String, nullable=False, index=True)
    database_tag = Column(String, nullable=True, index=True)
    file_path = Column(String, nullable=False, index=True)
    phase_id = Column(String(64), nullable=True, index=True)  # phase/sub-phase that extracted this record
    compressed_size = Column(BigInteger, default=0, nullable=False)
    file_size = Column(BigInteger, default=0, nullable=False)
    source_file = Column(String, nullable=True, index=True)

    __table_args__ = (
        PrimaryKeyConstraint('file_path', 'source_file', 'job_id', name='raw_entries_pkey'),
    )

    def to_dict(self) -> dict:
        return {
            "job_id": self.job_id,
            "database_tag": self.database_tag,
            "file_path": self.file_path,
            "phase_id": self.phase_id,
            "compressed_size": self.compressed_size,
            "file_size": self.file_size,
            "source_file": self.source_file,
        }


class ParsedContent(BaseTimeStamped, Base):
    """Parsed content from XML/socpak files within .p4k archives.

    Written first to SQLite (transaction cache) by the extraction pipeline,
    then synced to PostgreSQL as extraction runs.

    Each record is tagged with job_id for partitioning (separation between
    extraction jobs) and database_tag for human-readable display/management.

    The primary key is composite (file_path, job_id) so the same parsed
    content entry can exist across different extraction jobs/builds.
    """

    __tablename__ = "parsed_content"

    job_id = Column(String, nullable=False, index=True)
    database_tag = Column(String, nullable=True, index=True)
    file_path = Column(String, nullable=False, index=True)
    phase_id = Column(String(64), nullable=True, index=True)  # phase/sub-phase that extracted this record
    content_type = Column(String, nullable=True, index=True)
    root_tag = Column(String, nullable=True)
    element_count = Column(Integer, default=0, nullable=False)
    content_length = Column(Integer, default=0, nullable=False)
    parse_error = Column(String, nullable=True)
    extracted_fields = Column(JSONB, default={}, nullable=False)

    __table_args__ = (
        PrimaryKeyConstraint('file_path', 'job_id', name='parsed_content_pkey'),
    )

    def to_dict(self) -> dict:
        return {
            "job_id": self.job_id,
            "database_tag": self.database_tag,
            "file_path": self.file_path,
            "phase_id": self.phase_id,
            "content_type": self.content_type,
            "root_tag": self.root_tag,
            "element_count": self.element_count,
            "content_length": self.content_length,
            "parse_error": self.parse_error,
            "extracted_fields": self.extracted_fields or {},
        }
