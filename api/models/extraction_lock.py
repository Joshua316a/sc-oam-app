
from sqlalchemy import Column, String, Integer, DateTime, Boolean, Index
from sqlalchemy.types import DateTime as DT
from api.models.base import BaseTimeStamped, Base

class ExtractionLock(BaseTimeStamped, Base):
    __tablename__ = "extraction_locks"

    id = Column(Integer, primary_key=True, index=True)
    build_number = Column(Integer, nullable=False, index=True)
    agent_id = Column(String(128), nullable=False, index=True)
    host_id = Column(String(64), nullable=True)
    acquired_at = Column(DateTime, nullable=False)
    released_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    reason = Column(String(128), nullable=True, default="manual")

    __table_args__ = (
        Index("ix_extraction_locks_build_agent", "build_number", "agent_id", unique=True),
        Index("ix_extraction_locks_expires", "expires_at"),
    )

    @property
    def is_held(self) -> bool:
        from datetime import datetime
        return (self.released_at is None and 
                (self.expires_at is None or self.expires_at > self.acquired_at))

    @property
    def is_expired(self) -> bool:
        return self.expires_at is not None and self.expires_at <= self.acquired_at

    def release(self) -> None:
        from datetime import datetime
        self.released_at = datetime.utcnow()
        self.expires_at = None

    def force_expire(self) -> None:
        from datetime import datetime, timedelta
        self.released_at = None
        self.expires_at = datetime.utcnow() - timedelta(hours=1)
