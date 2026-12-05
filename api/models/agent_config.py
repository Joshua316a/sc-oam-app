from datetime import datetime, timezone
from sqlalchemy import Column, String, Boolean, DateTime
from sqlalchemy.dialects.postgresql import JSONB
from core.database import Base
from api.models.base import BaseTimeStamped


class AgentConfig(BaseTimeStamped, Base):
    """Per-agent configuration stored in PostgreSQL.

    This is the source of truth for pause_at_transition, auto_extract,
    and game_root_path. The UI writes here; the Game Agent reads here
    via GET /api/agents/{agent_id}/config.
    """

    __tablename__ = "agent_configs"

    agent_id = Column(String, primary_key=True, index=True)
    pause_at_transition = Column(Boolean, default=False, nullable=False)
    pause_requested = Column(Boolean, default=False, nullable=False)
    auto_extract = Column(JSONB, default={}, nullable=False)
    game_root_path = Column(String, nullable=True)

    def to_dict(self) -> dict:
        return {
            "agent_id": self.agent_id,
            "pause_at_transition": self.pause_at_transition,
            "pause_requested": self.pause_requested,
            "auto_extract": self.auto_extract or {},
            "game_root_path": self.game_root_path,
        }
