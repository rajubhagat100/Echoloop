"""Provider abstraction for the LLM Judge.

The core evaluation engine must never import a concrete LLM SDK (OpenAI,
Anthropic, ...). Instead it depends on the ``LLMProvider`` protocol defined
here. Concrete adapters (which belong in ``evaluation/adapters``) implement
this protocol.

The judge uses a plain chat-completion interface with free-form text output
and parses structured JSON from it (JSON-mode / tool-use providers can wrap
the same protocol with a validated adapter later).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol, Sequence, runtime_checkable

CHAT_ROLES = ("system", "user", "assistant")


@dataclass(frozen=True)
class ChatMessage:
    """A single chat message sent to a provider."""

    role: str
    content: str

    def __post_init__(self) -> None:
        if self.role not in CHAT_ROLES:
            raise ValueError(f"invalid chat role: {self.role!r} (expected one of {CHAT_ROLES})")


@runtime_checkable
class LLMProvider(Protocol):
    """Async chat-completion contract every provider adapter must satisfy."""

    async def complete(
        self,
        messages: Sequence[ChatMessage],
        *,
        model: str,
        temperature: float,
        max_tokens: int,
    ) -> str:
        """Return the model's raw text completion for ``messages``."""
        ...
