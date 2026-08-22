"""Evaluation Harness (Module 7).

Public surface: the ``EvaluationHarness`` runner, pipeline abstractions
(protocol + mock + real), assertion engine, metrics and reporting.
"""

from __future__ import annotations

from .assertions import TestAssertionEngine
from .metrics import compute_run_summary
from .pipeline import (
    DEFAULT_SCENARIO_PROFILES,
    EvaluationOutcome,
    EvaluationPipeline,
    MockEvaluationPipeline,
    RealEvaluationPipeline,
)
from .reporter import build_console_report, save_results_json
from .scenarios import (
    OFFICIAL_TEST_CASES,
    OFFICIAL_TEST_CASES_BY_ID,
)


def __getattr__(name: str):
    if name == "EvaluationHarness":
        from .runner import EvaluationHarness

        return EvaluationHarness
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")

__all__ = [
    "DEFAULT_SCENARIO_PROFILES",
    "EvaluationHarness",
    "EvaluationOutcome",
    "EvaluationPipeline",
    "MockEvaluationPipeline",
    "OFFICIAL_TEST_CASES",
    "OFFICIAL_TEST_CASES_BY_ID",
    "RealEvaluationPipeline",
    "TestAssertionEngine",
    "build_console_report",
    "compute_run_summary",
    "save_results_json",
]
