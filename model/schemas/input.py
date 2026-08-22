"""Input contract for the EchoLoop evaluation layer."""

from __future__ import annotations

from typing import Any, Dict, Literal

from pydantic import BaseModel, Field


class ConversationTurn(BaseModel):
    """A single message in the conversation history."""

    role: Literal["user", "agent", "system"]
    content: str = Field(min_length=1, description="Message content.")
    timestamp: str | None = Field(
        default=None, description="Optional ISO-8601 timestamp of the turn."
    )


class EvaluationInput(BaseModel):
    """Everything the evaluation layer needs to evaluate a single agent call.

    This is the primary entry contract. It is produced by the agent
    orchestration layer (Ram's LangGraph workflow) and consumed by the
    Independent Judge and downstream components.
    """

    call_id: str = Field(min_length=1, description="Unique identifier of the phone call.")
    agent_version: str = Field(
        min_length=1, description="Version string of the agent being evaluated (e.g. 'v1', '2.4.0')."
    )
    user_input: str = Field(min_length=1, description="The user's request/utterance.")
    expected_behavior: str = Field(
        min_length=1, description="How the agent should behave (policy/behavior spec)."
    )
    expected_result: str = Field(
        min_length=1, description="The correct/expected answer or outcome."
    )
    actual_response: str = Field(
        min_length=1, description="What the agent actually said or did."
    )
    conversation_context: list[ConversationTurn] = Field(
        default_factory=list,
        description="Prior conversation history relevant to this evaluation.",
    )
    scenario: Dict[str, Any] | str | None = Field(
        default_factory=dict,
        description="Scenario metadata (scenario_id, expected_behavior, expected_result, etc.)."
    )
    root_cause: str | None = Field(
        default=None, description="Known root cause from the Failure Analyzer, if available."
    )
    digital_twin: str | None = Field(
        default=None, description="Digital twin replay summary, if available."
    )
    metadata: dict[str, Any] = Field(
        default_factory=dict, description="Free-form metadata (region, agent id, ...)."
    )
