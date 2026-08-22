import uuid
from sqlalchemy import Column, String, Text, Float, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.database.connection import Base


class TestCase(Base):
    __tablename__ = "test_cases"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    scenario_id = Column(UUID(as_uuid=True), ForeignKey("digital_twins.id", ondelete="SET NULL"), nullable=True)
    expected_result = Column(JSON, nullable=True, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    digital_twin = relationship("DigitalTwin", back_populates="test_cases")
    test_runs = relationship("TestRun", back_populates="test_case", cascade="all, delete-orphan")


class TestRun(Base):
    __tablename__ = "test_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    test_case_id = Column(UUID(as_uuid=True), ForeignKey("test_cases.id", ondelete="CASCADE"), nullable=False)
    # Status: pending, processing, completed, failed, needs_human_review
    status = Column(String(50), nullable=False, default="pending")
    result = Column(JSON, nullable=True, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    test_case = relationship("TestCase", back_populates="test_runs")
    evaluations = relationship("Evaluation", back_populates="test_run", cascade="all, delete-orphan")


class Evaluation(Base):
    __tablename__ = "evaluations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    test_run_id = Column(UUID(as_uuid=True), ForeignKey("test_runs.id", ondelete="CASCADE"), nullable=True)
    call_id = Column(UUID(as_uuid=True), ForeignKey("calls.id", ondelete="CASCADE"), nullable=True)
    
    overall_score = Column(Float, nullable=True)
    confidence = Column(Float, nullable=True)
    dimension_scores = Column(JSON, nullable=True)
    failure_type = Column(String(100), nullable=True)
    severity = Column(String(50), nullable=True)
    human_review_reason = Column(Text, nullable=True)
    reasoning = Column(Text, nullable=True)
    recommendations = Column(JSON, nullable=True)
    
    score = Column(Float, nullable=True)  # Legacy
    confidence_score = Column(Float, nullable=True)  # Legacy
    failure_detected = Column(Boolean, nullable=False, default=False)
    human_review_required = Column(Boolean, nullable=False, default=False)
    reason = Column(Text, nullable=True)  # Legacy
    status = Column(String(50), nullable=False, default="completed")
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    test_run = relationship("TestRun", back_populates="evaluations")
    call = relationship("Call", back_populates="evaluations")
