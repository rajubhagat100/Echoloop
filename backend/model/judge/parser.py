"""Structured-output parsing for the LLM Judge.

Handles the messy reality of LLM output: markdown code fences, stray
prose around the JSON, empty responses and invalid values. Every failure
mode raises an explicit error type instead of silently defaulting to a pass.
"""

from __future__ import annotations

import json
import re
from typing import Any

from pydantic import ValidationError

from model.schemas import JudgeResult

from .errors import JudgeEmptyResponseError, JudgeOutputError, JudgeValidationError

_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)```", re.DOTALL | re.IGNORECASE)


def extract_json_object(raw: str) -> dict[str, Any] | None:
    """Extract the first JSON object from ``raw``.

    Tolerates markdown fences and surrounding prose. Returns ``None`` when
    no well-formed JSON object can be found.
    """

    if not raw or not raw.strip():
        return None

    fenced = _CODE_FENCE_RE.search(raw)
    candidate = fenced.group(1).strip() if fenced else raw.strip()

    # Fast path: the whole candidate parses as a JSON object.
    try:
        parsed = json.loads(candidate)
        if isinstance(parsed, dict):
            return parsed
    except json.JSONDecodeError:
        pass

    # Slow path: locate the outermost balanced {...} span.
    start = candidate.find("{")
    end = candidate.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return None

    span = candidate[start : end + 1]
    try:
        parsed = json.loads(span)
    except json.JSONDecodeError:
        return None
    return parsed if isinstance(parsed, dict) else None


def parse_judge_result(raw: str) -> JudgeResult:
    """Parse raw model output into a validated ``JudgeResult``.

    Raises:
        JudgeEmptyResponseError: if ``raw`` is empty/whitespace.
        JudgeOutputError: if no JSON object could be extracted.
        JudgeValidationError: if the JSON exists but fails schema validation.
    """

    if not raw or not raw.strip():
        raise JudgeEmptyResponseError("Judge provider returned an empty response.")

    data = extract_json_object(raw)
    if data is None:
        raise JudgeOutputError(
            f"Could not extract a JSON object from judge output. "
            f"Raw output (first 200 chars): {raw[:200]!r}"
        )

    try:
        return JudgeResult.model_validate(data)
    except ValidationError as exc:
        errors = "; ".join(
            f"{'.'.join(str(p) for p in e.get('loc', ())) or '<root>'}: {e.get('msg', 'invalid')}"
            for e in exc.errors()
        )
        raise JudgeValidationError(
            f"Judge output failed schema validation: {errors}"
        ) from exc
