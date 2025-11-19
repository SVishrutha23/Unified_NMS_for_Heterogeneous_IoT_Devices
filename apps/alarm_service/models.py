"""
Database models for alarm service
"""

from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import Column, DateTime, Integer, String, Text, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from pydantic import BaseModel

Base = declarative_base()


class AlarmState(str, Enum):
    OPEN = "OPEN"
    ACKNOWLEDGED = "ACK"
    RESOLVED = "RESOLVED"


class Alarm(Base):
    __tablename__ = "alarms"

    id = Column(Integer, primary_key=True, index=True)
    device_id = Column(String, index=True, nullable=False)
    symptom = Column(String, nullable=False)
    deduplication_key = Column(String, unique=True, index=True, nullable=False)
    state = Column(String, default=AlarmState.OPEN)
    created_at = Column(DateTime, default=datetime.utcnow)
    acknowledged_at = Column(DateTime, nullable=True)
    resolved_at = Column(DateTime, nullable=True)
    acknowledged_by = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    source = Column(String, nullable=True)
    data = Column(Text, nullable=True)  # JSON data


class AlarmCreate(BaseModel):
    device_id: str
    symptom: str
    source: Optional[str] = None
    data: Optional[dict] = None


class AlarmUpdate(BaseModel):
    state: Optional[AlarmState] = None
    acknowledged_by: Optional[str] = None
    notes: Optional[str] = None


class AlarmResponse(BaseModel):
    id: int
    device_id: str
    symptom: str
    deduplication_key: str
    state: AlarmState
    created_at: datetime
    acknowledged_at: Optional[datetime]
    resolved_at: Optional[datetime]
    acknowledged_by: Optional[str]
    notes: Optional[str]
    source: Optional[str]
    data: Optional[dict]

    class Config:
        from_attributes = True


class EventCreate(BaseModel):
    device_id: str
    event_type: str
    timestamp: float
    data: dict
    source: str


class EventResponse(BaseModel):
    id: int
    device_id: str
    event_type: str
    timestamp: float
    data: dict
    source: str
    created_at: datetime

    class Config:
        from_attributes = True

