"""LLM-backed independent judge.

Depends only on the ``LLMProvider`` protocol, so no concrete SDK is
imported here. Retries only malformed-output failures (safe, idempotent);
provider timeouts and API errors raise immediately with explicit error
types so callers never mistake a failed evaluation for a pass.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Sequence

from model.schemas import EvaluationInput, JudgeResult
from model.judge.base import JudgeModel
from model.judge.errors import (
    JudgeOutputError,
    JudgeProviderError,
    JudgeTimeoutError,
)
from model.judge.parser import parse_judge_result
from model.judge.prompts import build_judge_messages
from model.judge.provider import ChatMessage, LLMProvider

logger = logging.getLogger(__name__)


class LLMJudge(JudgeModel):
    """Independent judge that scores an agent response via an LLM provider."""

    def __init__(
        self,
        provider: LLMProvider,
        *,
        model: str = "openai/gpt-oss-120b",
        temperature: float = 0.0,
        timeout: float = 30.0,
        max_retries: int = 2,
        max_tokens: int = 1024,
        logger: logging.Logger | None = None,
    ) -> None:
        if temperature < 0.0 or temperature > 1.0:
            raise ValueError("temperature must be within [0, 1]")
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        if max_retries < 0:
            raise ValueError("max_retries must be >= 0")

        self._provider = provider
        self._model = model
        self._temperature = temperature
        self._timeout = timeout
        self._max_retries = max_retries
        self._max_tokens = max_tokens
        self._logger = logger or logging.getLogger(__name__)

    @property
    def model(self) -> str:
        return self._model

    @property
    def temperature(self) -> float:
        return self._temperature

    @property
    def timeout(self) -> float:
        return self._timeout

    async def evaluate(self, evaluation_input: EvaluationInput) -> JudgeResult:
        """Run the judge, retrying malformed output up to ``max_retries`` times."""

        messages = build_judge_messages(evaluation_input)
        attempts = self._max_retries + 1
        last_error: JudgeOutputError | None = None

        for attempt in range(1, attempts + 1):
            raw = await self._call_provider(messages)

            try:
                return parse_judge_result(raw)
            except JudgeOutputError as exc:
                last_error = exc
                if attempt < attempts:
                    self._logger.warning(
                        "Judge malformed output on attempt %d/%d: %s",
                        attempt,
                        attempts,
                        exc,
                    )

        assert last_error is not None
        raise last_error

    async def _call_provider(self, messages: Sequence[ChatMessage]) -> str:
        try:
            return await asyncio.wait_for(
                self._provider.complete(
                    list(messages),
                    model=self._model,
                    temperature=self._temperature,
                    max_tokens=self._max_tokens,
                ),
                timeout=self._timeout,
            )
        except asyncio.TimeoutError as exc:
            raise JudgeTimeoutError(
                f"Judge provider timed out after {self._timeout:.1f}s."
            ) from exc
        except JudgeOutputError:
            raise
        except Exception as exc:  # noqa: BLE001 - provider adapters may raise anything
            raise JudgeProviderError(f"Judge provider error: {exc}") from exc
