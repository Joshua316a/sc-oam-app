from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Float, Boolean, DateTime
from core.database import Base
from api.models.base import BaseTimeStamped


class ExtractionJob(BaseTimeStamped, Base):
    """Extraction job status stored in PostgreSQL.

    This is the source of truth for job progress. The Game Agent writes
    here via POST /agents/jobs/{job_id}/status; the UI reads here via
    GET /api/agents/jobs and GET /api/agents/jobs/{job_id}.
    """

    __tablename__ = "extraction_jobs"

    job_id = Column(String, primary_key=True, index=True)
    agent_id = Column(String, index=True, nullable=False)
    agent_type = Column(String, default="gameagnt", nullable=False)
    environment = Column(String, nullable=False)
    build_number = Column(Integer, nullable=True)
    status = Column(String, default="pending", nullable=False)  # pending | running | completed | failed | cancelled
    requested_by = Column(String, default="frontend", nullable=False)
    requested_at = Column(Float, nullable=False)
    started_at = Column(Float, nullable=True)
    completed_at = Column(Float, nullable=True)
    error_message = Column(String, nullable=True)
    progress = Column(Float, default=0.0, nullable=False)  # 0-100
    current_phase = Column(String, nullable=True)
    files_processed = Column(Integer, default=0, nullable=False)
    total_files = Column(Integer, default=0, nullable=False)
    databases_created = Column(String, nullable=True)  # JSON string of list
    record_counts = Column(String, nullable=True)  # JSON string of dict
    pause_at_transition = Column(Boolean, default=False, nullable=False)  # per-job pause override
    db_lock = Column(Boolean, default=False, nullable=False)  # lock flag: True = block new DB creation for this env/build
    phase_config = Column(String, nullable=True)  # JSON string of phase config dict: {"phase_0_dcb": true, "phase_1_metadata": true, "phase_2_content": false}
    completed_phases = Column(String, nullable=True)  # JSON string of list of completed phase names: ["phase_0_dcb", "phase_1_metadata"]
    content_filter = Column(String, nullable=True)  # JSON string of content filter dict for Phase 2 cherry-picking
    validate_correct = Column(String, nullable=True)  # JSON string of {phase: True/False} for validate/correct mode
    diagnostic_report = Column(String, nullable=True)  # JSON string of diagnostic report for failed jobs

    def to_dict(self) -> dict:
        import json
        return {
            "job_id": self.job_id,
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "environment": self.environment,
            "build_number": self.build_number,
            "status": self.status,
            "requested_by": self.requested_by,
            "requested_at": self.requested_at,
            "started_at": self.started_at,
            "completed_at": self.completed_at,
            "error_message": self.error_message,
            "progress": self.progress,
            "current_phase": self.current_phase,
            "files_processed": self.files_processed,
            "total_files": self.total_files,
            "databases_created": json.loads(self.databases_created) if self.databases_created else [],
            "record_counts": json.loads(self.record_counts) if self.record_counts else {},
            "pause_at_transition": self.pause_at_transition,
            "db_lock": self.db_lock,
            "phase_config": json.loads(self.phase_config) if self.phase_config else {},
            "completed_phases": json.loads(self.completed_phases) if self.completed_phases else [],
            "content_filter": json.loads(self.content_filter) if self.content_filter else {},
            "validate_correct": json.loads(self.validate_correct) if self.validate_correct else {},
            "diagnostic_report": json.loads(self.diagnostic_report) if self.diagnostic_report else None,
        }
