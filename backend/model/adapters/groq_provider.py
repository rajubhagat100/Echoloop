"""Groq provider adapter for the LLM Judge.

Implements the LLMProvider protocol from model.judge.provider using LangChain's ChatOpenAI
configured for Groq, similar to the AI Core.
"""

from __future__ import annotations

import logging
from typing import Sequence

import openai
from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from model.judge.errors import JudgeProviderError
from model.judge.provider import ChatMessage, LLMProvider

logger = logging.getLogger(__name__)


class GroqProvider(LLMProvider):
    """Async Groq-backed provider for the judge."""

    def __init__(self, api_key: str) -> None:
        if not api_key:
            raise ValueError("Groq API key must be provided")
        self._api_key = api_key
        # We don't initialize a single ChatOpenAI instance here because
        # the model, temperature, and max_tokens are passed per-request
        # in the complete() method as per the LLMProvider protocol.

    async def complete(
        self,
        messages: Sequence[ChatMessage],
        *,
        model: str,
        temperature: float,
        max_tokens: int,
    ) -> str:
        """Return the model's raw text completion for ``messages``."""
        llm = ChatOpenAI(
            model=model,
            api_key=self._api_key,
            base_url="https://api.groq.com/openai/v1",
            temperature=temperature,
            max_tokens=max_tokens,
            max_retries=0,  # Retries are handled by the LLMJudge or Worker
        )

        lc_messages: list[BaseMessage] = []
        for msg in messages:
            if msg.role == "system":
                lc_messages.append(SystemMessage(content=msg.content))
            elif msg.role == "user":
                lc_messages.append(HumanMessage(content=msg.content))
            elif msg.role == "assistant":
                lc_messages.append(AIMessage(content=msg.content))
            else:
                raise ValueError(f"Unknown message role: {msg.role}")

        try:
            result = await llm.ainvoke(lc_messages)
            return str(result.content)
        except openai.AuthenticationError as e:
            # Mask API key in logs implicitly by just logging the error type
            raise JudgeProviderError("Groq Authentication Error. Check API key.") from e
        except openai.RateLimitError as e:
            raise JudgeProviderError(f"Groq Rate Limit Error: {str(e)}") from e
        except (openai.APIConnectionError, openai.APITimeoutError) as e:
            raise JudgeProviderError(f"Groq Network/Timeout Error: {str(e)}") from e
        except Exception as e:
            raise JudgeProviderError(f"Unexpected Groq API Error: {str(e)}") from e
