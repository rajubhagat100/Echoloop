from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field

from app.schemas.evaluation import EvaluationResponse


class TestCaseCreate(BaseModel):
    name: str
    scenario_id: Optional[UUID] = None
    expected_result: Dict[str, Any] = Field(default_factory=dict)


class TestCaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    scenario_id: Optional[UUID] = None
    expected_result: Optional[Dict[str, Any]] = Field(default_factory=dict)
    created_at: datetime


class TestRunCreate(BaseModel):
    test_case_id: UUID
    status: str = "pending"
    result: Dict[str, Any] = Field(default_factory=dict)


class TestRunResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    test_case_id: UUID
    status: str
    result: Optional[Dict[str, Any]] = Field(default_factory=dict)
    created_at: datetime
    evaluations: List[EvaluationResponse] = Field(default_factory=list)


class TestRunTriggerRequest(BaseModel):
    test_case_id: UUID


class TestRunTriggerResponse(BaseModel):
    status: str
    task_id: Optional[str] = None
    test_run_id: UUID
    test_case_id: UUID
    message: str
