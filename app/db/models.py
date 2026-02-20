"""SQLAlchemy models for persistence."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


class RecommendationRecord(Base):
    __tablename__ = "recommendations"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    source = Column(String, nullable=False)  # "quantum" or "classical"
    rank = Column(Integer, nullable=False)
    confidence = Column(Float, default=0.0)
    bitstring = Column(String, default="")
    sample_count = Column(Integer, default=0)
    meetings_scheduled = Column(Integer, default=0)
    changes_json = Column(Text, nullable=False)  # JSON-serialized list of ScheduleChange
    status = Column(String, default="pending")  # pending, approved, rejected, applied
    run_id = Column(String, nullable=False)  # Group recommendations from same run
