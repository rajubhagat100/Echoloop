import uuid
from sqlalchemy import Column, String, Text, DateTime, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.connection import Base


class Call(Base):
    __tablename__ = "calls"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    transcript = Column(Text, nullable=True)
    audio_url = Column(String(500), nullable=True)
    events = Column(JSON, nullable=True, default=list)
    # Named "metadata" in DB table while avoiding collision with Base.metadata
    call_metadata = Column("metadata", JSON, nullable=True, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    failures = relationship("Failure", back_populates="call", cascade="all, delete-orphan")
    evaluations = relationship("Evaluation", back_populates="call", cascade="all, delete-orphan")
