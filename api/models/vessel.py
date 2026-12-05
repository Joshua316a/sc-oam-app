from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime
from core.database import Base
from api.models.base import BaseTimeStamped


class Vessel(BaseTimeStamped, Base):
    """Vessel ORM model."""

    __tablename__ = "vessels"

    id = Column(Integer, primary_key=True, index=True)
    item_guid = Column(String, unique=True, index=True, nullable=False)
    vessel_name = Column(String, nullable=False)
    class_type = Column(String, nullable=False)
    manufacture_date = Column(String, nullable=True)  # ISO format date string
    is_primary = Column(Boolean, nullable=False, default=False)
    is_learned = Column(Boolean, nullable=False, default=False)
    notes = Column(String, nullable=True)
    price_uec_buy = Column(Float, nullable=False, default=0.0)
    price_uec_sell = Column(Float, nullable=False, default=0.0)
    pledge = Column(String, nullable=True)