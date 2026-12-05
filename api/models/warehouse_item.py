from datetime import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime
from core.database import Base
from api.models.base import BaseTimeStamped


class WarehouseItem(BaseTimeStamped, Base):
    """WarehouseItem ORM model."""

    __tablename__ = "warehouse_items"

    id = Column(Integer, primary_key=True, index=True)
    item_guid = Column(String, unique=True, index=True, nullable=False)
    item_name = Column(String, nullable=False)
    category = Column(String, index=True)
    quantity = Column(Integer, nullable=False, default=1)
    location = Column(String, nullable=True)
    is_blueprint = Column(Boolean, nullable=False, default=False)
    notes = Column(String, nullable=True)
    price_uec_buy = Column(Float, nullable=False, default=0.0)
    price_uec_sell = Column(Float, nullable=False, default=0.0)