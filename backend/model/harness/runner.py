"""EvaluationHarness - runs the official test scenarios against an evaluation pipeline.

The harness only orchestrates: it feeds EvaluationInputs into the pipeline,
compares expected vs actual via the assertion engine, isolates errors, and
aggregates metrics. It contains NO evaluation logic itself.
"""

from __future__ import annotations

import asyncio
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

from model.schemas import (
    EvaluationTestCase,
    EvaluationTestResult,
    FailureType,
    TestMismatch,
    TestRunResult,
)

from .assertions import TestAssertionEngine
from .metrics import compute_run_summary
from .pipeline import EvaluationPipeline, MockEvaluationPipeline
from .reporter import build_console_report, save_results_json
from .scenarios import OFFICIAL_TEST_CASES


class EvaluationHarness:
    """Deterministic, error-isolated runner over a set of test scenarios."""

    def __init__(
        self,
        pipeline: EvaluationPipeline,
        scenarios: list[EvaluationTestCase] | None = None,
        *,
        assertion_engine: TestAssertionEngine | None = None,
        concurrent: bool = False,
    ) -> None:
        self._pipeline = pipeline
        self._scenarios = list(scenarios) if scenarios is not None else OFFICIAL_TEST_CASES
        self._assertions = assertion_engine or TestAssertionEngine()
        self._concurrent = concurrent

    async def run_test(
        self,
        test_case: EvaluationTestCase,
        agent_version: str,
    ) -> EvaluationTestResult:
        """Run one test case; exceptions are captured, never propagated."""

        start = time.perf_counter()
        try:
            evaluation_input = test_case.to_evaluation_input(agent_version)
            outcome = await self._pipeline.evaluate(evaluation_input)
            mismatches = self._assertions.check(test_case, outcome)
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            return self._result_from_outcome(test_case, outcome, mismatches, elapsed_ms, None)
        except Exception as exc:  # noqa: BLE001 - error isolation is the contract
            elapsed_ms = int((time.perf_counter() - start) * 1000)
            error = f"{type(exc).__name__}: {exc}"
            return EvaluationTestResult(
                test_id=test_case.test_id,
                test_name=test_case.name,
                passed=False,
                evaluation=None,
                score=None,
                confidence=None,
                failure_detected=None,
                failure_type=None,
                severity=None,
                review_decision=None,
                execution_time_ms=elapsed_ms,
                error=error,
                mismatch_details=[TestMismatch(field="execution", expected=None, actual=None, reason=error)],
            )

    async def run_all(
        self,
        agent_version: str,
        run_id: str | None = None,
    ) -> TestRunResult:
        """Run all enabled scenarios (sequential by default; errors isolated)."""

        tests = [test for test in self._scenarios if test.enabled]
        started_at = datetime.now(timezone.utc)

        if self._concurrent:
            results = await asyncio.gather(*(self.run_test(test, agent_version) for test in tests))
        else:
            results = []
            for test in tests:
                results.append(await self.run_test(test, agent_version))

        completed_at = datetime.now(timezone.utc)
        resolved_run_id = run_id or f"run-{uuid.uuid4().hex[:8]}"
        return compute_run_summary(
            run_id=resolved_run_id,
            agent_version=agent_version,
            results=results,
            started_at=started_at,
            completed_at=completed_at,
        )

    @staticmethod
    def _result_from_outcome(
        test_case: EvaluationTestCase,
        outcome,
        mismatches: list[TestMismatch],
        elapsed_ms: int,
        error: str | None,
    ) -> EvaluationTestResult:
        evaluation = outcome.evaluation
        failure_type = outcome.failure.failure_type if outcome.failure.failure_type != FailureType.NONE else None
        return EvaluationTestResult(
            test_id=test_case.test_id,
            test_name=test_case.name,
            passed=not mismatches and error is None,
            evaluation=evaluation,
            score=evaluation.overall_score,
            confidence=evaluation.confidence,
            failure_detected=outcome.failure.failure_detected,
            failure_type=failure_type,
            severity=outcome.failure.severity,
            review_decision=outcome.review.decision,
            execution_time_ms=elapsed_ms,
            error=error,
            mismatch_details=mismatches,
        )


def _cli_main(argv: list[str] | None = None) -> None:
    import argparse

    parser = argparse.ArgumentParser(prog="python -m evaluation.harness.runner", description="EchoLoop 20-test evaluation harness")
    parser.add_argument("--version", required=True, help="Agent version to evaluate, e.g. v1")
    parser.add_argument("--output", default=None, help="Path for the JSON report (default: results/run-<id>.json)")
    parser.add_argument("--concurrent", action="store_true", help="Run tests concurrently")
    parser.add_argument("--run-id", default=None, help="Stable run id for reproducible naming")
    args = parser.parse_args(argv)

    summary = asyncio.run(_run(args))
    print(build_console_report(summary))
    report_path = save_results_json(summary, Path(args.output).parent if args.output else Path("results"))
    print(f"\nJSON report written to: {report_path}")


async def _run(args) -> TestRunResult:
    pipeline = MockEvaluationPipeline()
    harness = EvaluationHarness(pipeline, concurrent=args.concurrent)
    return await harness.run_all(args.version, run_id=args.run_id)


if __name__ == "__main__":
    _cli_main()
