"""Configuration for the LangGraph evaluation adapter.

Defines the available adapter modes (LIVE, TEST) and runtime settings.
"""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class AdapterMode(str, Literal["LIVE", "TEST"]):
    """Mode in which the adapter operates.

    LIVE: LangGraph provides actual agent responses. Expected behavior/result
    may come from scenario metadata or evaluation configuration.

    TEST: A Module 7 ``EvaluationTestCase`` or similar test harness
    supplies expected behavior/result alongside the LangGraph actual response.
    """

    LIVE = "LIVE"
    TEST = "TEST"


class LangGraphAdapterConfig(BaseModel):
    """Runtime configuration for ``LangGraphEvaluationAdapter``."""

    mode: AdapterMode = Field(default=AdapterMode.TEST, description="Execution mode.")
    service_version: str = Field(default="langgraph-adapter-v1", min_length=1)
    extract_max_conversation_turns: int = Field(
        default=20, ge=1, description="Max turns to keep from conversation."
    )
    fail_fast_on_missing_response: bool = Field(
        default=True,
        description="If TRUE, raise ``MissingResponseError``; if FALSE, return"
        "INSUFFICIENT_EVIDENCE from EvaluationService.",
    )
    strip_secrets_from_metadata: bool = Field(
        default=True,
        description="If TRUE, remove api_key/password/authorization from metadata."
    )