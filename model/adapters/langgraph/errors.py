"""Structured errors raised by ``LangGraphEvaluationAdapter``.

These errors are never swallowed; they propagate to the caller
so that ``EvaluationService`` is never called with invalid input.
"""

from __future__ import annotations

from typing import Any, Dict, List

from pydantic import BaseModel, Field


class LangGraphAdapterError(BaseModel):
    """Base error type for all adapter failures."""

    error_type: str = Field(min_length=1, description="Machine-readable error category.")
    execution_id: str = Field(min_length=1, description="Original LangGraph execution ID.")
    message: str = Field(min_length=1, description="Human-readable explanation.")
    details: Dict[str, Any] = Field(default_factory=dict, description="Additional structured detail.")

    def model_dump_json(self) -> str:
        return self.model_dump_json()

    def model_dump(self, *args, **kwargs) -> Dict[str, Any]:
        return {"error_type": self.error_type, "execution_id": self.execution_id,
                "message": self.message, "details": self.details}


class MissingResponseError(LangGraphAdapterError):
    """No final agent response could be found in the LangGraph state."""

    def __init__(self, execution_id: str, message: str = "No final agent response was found."):
        super().__init__(
            error_type="MISSING_RESPONSE",
            execution_id=execution_id,
            message=message,
        )


class MissingExecutionIdError(LangGraphAdapterError):
    """The LangGraph execution input lacks an execution identifier."""

    def __init__(self, message: str = "LangGraph execution input missing execution_id."):
        super().__init__(
            error_type="MISSING_EXECUTION_ID",
            execution_id="unknown",
            message=message,
        )


class InvalidStateError(LangGraphAdapterError):
    """The LangGraph state could not be parsed or is malformed."""

    def __init__(self, message: str = "LangGraph state is invalid or could not be parsed."):
        super().__init__(
            error_type="INVALID_STATE",
            execution_id="unknown",
            message=message,
        )


class MissingExpectationError(LangGraphAdapterError):
    """Expected behavior/result is required but not available."""

    def __init__(self, execution_id: str, message: str = "Expected behavior/result not available."):
        super().__init__(
            error_type="MISSING_EXPECTATION",
            execution_id=execution_id,
            message=message,
        )


class MappingError(LangGraphAdapterError):
    """A field-mapping step from LangGraph to EvaluationInput failed."""

    def __init__(self, message: str = "Field mapping from LangGraph to EvaluationInput failed.",
                 detail: Any = None):
        super().__init__(
            error_type="MAPPING_ERROR",
            execution_id="unknown",
            message=message,
            details={"detail": _safe_json_serialize(detail) if detail is not None else None},
        )


class AdapterEvaluationError(LangGraphAdapterError):
    """EvaluationService.call() raised an exception after input was valid."""

    def __init__(self, execution_id: str, message: str = "EvaluationService failed.",
                 original_error: Any = None):
        super().__init__(
            error_type="EVALUATION_ERROR",
            execution_id=execution_id,
            message=message,
            details={"original": str(original_error) if original_error else None},
        )


def _safe_json_serialize(value: Any) -> Any:
    """Ensure a value is JSON-serialisable; fall back to str() wrapper."""
    if isinstance(value, (str, int, float, bool)):
        return value
    if value is None:
        return None
    if isinstance(value, (list, tuple)):
        return [_safe_json_serialize(v) for v in value]
    if isinstance(value, dict):
        return {k: _safe_json_serialize(v) for k, v in value.items()}
    return str(value)