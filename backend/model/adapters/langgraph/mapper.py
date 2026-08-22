"""Mapper converts LangGraphExecutionInput into EvaluationInput.

This is the only place where LangGraph-specific field names are
translated to EchoLoop evaluation schema field names. The adapter
itself never calls Judge, ScoringEngine, ConfidenceEngine,
FailureDetector, or ReviewDecision directly.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from model.schemas import EvaluationInput, LangGraphExecutionInput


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


def _extract_user_input(lang_graph_input: LangGraphExecutionInput) -> str:
    """Return the user input from the LangGraph execution input."""
    return lang_graph_input.user_input


def _extract_agent_response(lang_graph_input: LangGraphExecutionInput) -> str:
    """Return the agent's final response.

    The LangGraphExecutionInput already provides agent_response,
    which maps directly to EvaluationInput.actual_response.
    """
    return lang_graph_input.agent_response


def _extract_conversation_context(
    lang_graph_input: LangGraphExecutionInput,
) -> List[Any]:
    """Extract conversation history from LangGraph state.

    Only the messages list is mapped; other internal LangGraph
    fields are ignored to avoid leaking secrets or hidden state.
    """
    ctx: List[Any] = list(lang_graph_input.conversation_context)
    return ctx


def _extract_expected_behavior(lang_graph_input: LangGraphExecutionInput) -> Optional[str]:
    """Pull expected_behavior from scenario metadata if available.

    LangGraph may not know the expected behavior; the evaluator does.
    This helper favours the scenario so the evaluator doesn't have
    to guess.
    """
    scenario = lang_graph_input.scenario
    if isinstance(scenario, dict):
        # Support both 'expected_behavior' and 'expected_result' keys
        for key in ("expected_behavior", "expected_result"):
            if key in scenario and scenario[key]:
                return str(scenario[key])
    return None


def _extract_expected_result(lang_graph_input: LangGraphExecutionInput) -> Optional[str]:
    """Pull expected_result from scenario metadata if available."""
    scenario = lang_graph_input.scenario
    if isinstance(scenario, dict):
        if "expected_result" in scenario and scenario["expected_result"]:
            return str(scenario["expected_result"])
    return None


def _extract_metadata(
    lang_graph_input: LangGraphExecutionInput,
) -> Dict[str, Any]:
    """Pass through safe metadata; strip secret-like keys."""
    meta: Dict[str, Any] = dict(lang_graph_input.metadata or {})
    # Remove common secret-like keys so they never reach EvaluationInput
    secret_keys = {
        "api_key",
        "api_key_id",
        "secret",
        "auth_token",
        "access_token",
        "authorization",
        "password",
        "apikey",
    }
    cleaned: Dict[str, Any] = {}
    for k, v in meta.items():
        kl = k.lower()
        if kl not in secret_keys:
            cleaned[k] = v
    return cleaned


def map_to_evaluation_input(
    lang_graph_input: LangGraphExecutionInput,
) -> EvaluationInput:
    """Convert a LangGraphExecutionInput into an EvaluationInput.

    The mapping is many-to-one: many LangGraph state shapes can be
    represented by a single EvaluationInput. No evaluation logic
    is performed here.
    """

    # Build conversation_context from LangGraph messages if present
    conversation_context = _extract_conversation_context(lang_graph_input)

    # Pull expected_behavior/expected_result from scenario if the
    # LangGraph state does not supply them; the evaluator expects
    # them to come from the test harness/scenario, but we defensively
    # extract them here so the caller doesn't have to.
    expected_behavior = _extract_expected_behavior(lang_graph_input)
    expected_result = _extract_expected_result(lang_graph_input)

    return EvaluationInput(
        call_id=lang_graph_input.execution_id,
        agent_version=lang_graph_input.metadata.get("agent_version", "unknown") if isinstance(lang_graph_input.metadata, dict) else "unknown",
        user_input=_extract_user_input(lang_graph_input),
        expected_behavior=expected_behavior,
        expected_result=expected_result,
        actual_response=_extract_agent_response(lang_graph_input),
        conversation_context=conversation_context,
        scenario=lang_graph_input.scenario,
        root_cause=lang_graph_input.metadata.get("root_cause") if isinstance(lang_graph_input.metadata, dict) else None,
        digital_twin=lang_graph_input.metadata.get("digital_twin") if isinstance(lang_graph_input.metadata, dict) else None,
        metadata=_extract_metadata(lang_graph_input),
    )