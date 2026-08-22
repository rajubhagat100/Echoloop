"""Extractor utilities for pulling data from LangGraph state.

These functions are pure; they never mutate the LangGraph state
and never call evaluation logic. They are used by the mapper
and the adapter.
"""

from __future__ import annotations

from typing import Any, List, Optional, Dict

from model.schemas.input import EvaluationInput, ConversationTurn


def extract_user_input(lang_graph_state: Dict[str, Any]) -> str:
    """Extract the original user message from a LangGraph state.

    Preferred sources (in order):
    1. Explicit ``user_input`` or ``query`` field.
    2. First message in ``messages`` list with ``role == "user"``.
    3. Fallback to empty string (caller should treat as error).
    """
    # 1. Explicit field
    if "user_input" in lang_graph_state and lang_graph_state["user_input"]:
        return str(lang_graph_state["user_input"])
    if "query" in lang_graph_state and lang_graph_state["query"]:
        return str(lang_graph_state["query"])

    # 2. First user message
    messages = lang_graph_state.get("messages") or []
    if isinstance(messages, list) and messages:
        for msg in messages:
            if isinstance(msg, dict) and msg.get("role") == "user":
                content = msg.get("content")
                if content:
                    return str(content)

    # 3. Fallback
    return ""


def extract_final_response(lang_graph_state: Dict[str, Any]) -> Optional[str]:
    """Extract the final agent/assistant response from LangGraph state.

    Preferred sources (in order):
    1. Explicit ``final_response`` field.
    2. Last message in ``messages`` list with ``role == "assistant"``.
    3. ``None`` if nothing found (caller should treat as missing response).
    """
    # 1. Explicit final_response
    if "final_response" in lang_graph_state and lang_graph_state["final_response"]:
        return str(lang_graph_state["final_response"])

    # 2. Last assistant message
    messages = lang_graph_state.get("messages") or []
    if isinstance(messages, list):
        assistant_msgs = [
            msg.get("content") for msg in messages
            if isinstance(msg, dict) and msg.get("role") == "assistant"
        ]
        if assistant_msgs:
            return assistant_msgs[-1]

    # 3. Nothing found
    return None


def extract_conversation_context(
    lang_graph_state: Dict[str, Any],
    max_turns: int = 20,
) -> List[ConversationTurn]:
    """Extract a bounded conversation history from LangGraph state.

    Only the most recent ``max_turns`` are kept to avoid leaking
    large internal state. Each entry is a ``ConversationTurn`` with
    ``role`` and ``content``.
    """
    messages = lang_graph_state.get("messages") or []
    if not isinstance(messages, list):
        return []

    # Keep only the most recent turns
    recent = messages[-max_turns:] if len(messages) > max_turns else messages

    turns: List[ConversationTurn] = []
    for msg in recent:
        if isinstance(msg, dict):
            role = msg.get("role", "unknown")
            content = msg.get("content")
            if content is not None:
                turns.append(ConversationTurn(role=role, content=str(content)))

    return turns


def extract_metadata_safe(
    lang_graph_state: Dict[str, Any],
    secret_keys: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """Pull metadata from LangGraph state, filtering out secret-like keys.

    By default filters ``api_key``, ``password``, ``authorization``,
    ``access_token``, and ``secret``. Callers can supply extra keys
    to blacklist.
    """
    if secret_keys is None:
        secret_keys = [
            "api_key",
            "api_key_id",
            "secret",
            "auth_token",
            "access_token",
            "authorization",
            "password",
        ]

    raw = lang_graph_state.get("metadata") or {}
    if not isinstance(raw, dict):
        return {}

    cleaned: Dict[str, Any] = {}
    for k, v in raw.items():
        if k.lower() not in {sk.lower() for sk in secret_keys}:
            cleaned[k] = v
    return cleaned