import uuid
from sqlalchemy import Column, String, Text, Float, DateTime, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.connection import Base


class Failure(Base):
    __tablename__ = "failures"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    call_id = Column(UUID(as_uuid=True), ForeignKey("calls.id", ondelete="CASCADE"), nullable=False)
    failure_type = Column(String(100), nullable=False)
    root_cause = Column(Text, nullable=True)
    confidence = Column(Float, nullable=True)
    # Status: pending, processing, completed, failed, needs_human_review
    status = Column(String(50), nullable=False, default="completed")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    call = relationship("Call", back_populates="failures")
    root_causes = relationship("RootCause", back_populates="failure", cascade="all, delete-orphan")
    digital_twins = relationship("DigitalTwin", back_populates="failure", cascade="all, delete-orphan")


class RootCause(Base):
    __tablename__ = "root_causes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    failure_id = Column(UUID(as_uuid=True), ForeignKey("failures.id", ondelete="CASCADE"), nullable=False)
    description = Column(Text, nullable=False)
    details = Column(JSON, nullable=True, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    failure = relationship("Failure", back_populates="root_causes")


class DigitalTwin(Base):
    __tablename__ = "digital_twins"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    failure_id = Column(UUID(as_uuid=True), ForeignKey("failures.id", ondelete="CASCADE"), nullable=False)
    scenario = Column(JSON, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    failure = relationship("Failure", back_populates="digital_twins")
    test_cases = relationship("TestCase", back_populates="digital_twin")
