"""Configuration for the Module 9 EvaluationService."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, Field


class ErrorPolicy(str, Enum):
    """How the orchestrator handles dependency failures."""

    FAIL_FAST = "fail_fast"
    BEST_EFFORT = "best_effort"


class EvaluationServiceConfig(BaseModel):
    """Runtime config for EvaluationService orchestration."""

    error_policy: ErrorPolicy = ErrorPolicy.FAIL_FAST
    service_version: str = Field(default="evaluation-service-v1", min_length=1)
    evaluation_id_prefix: str = Field(default="eval", min_length=1)
    log_stage_events: bool = True
