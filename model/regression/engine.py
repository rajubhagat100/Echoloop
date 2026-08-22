"""Regression Evaluation Engine (Module 8).

This module compares existing Module 7 ``TestRunResult`` objects. It never
runs the evaluation harness or duplicates evaluation-pipeline behavior.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from model.schemas import (
    AgentVersion,
    RegressionReport,
    TestChangeStatus,
    TestRunResult,
)

from .comparison import compare_dimensions, compare_metric, low_confidence_rate
from .config import RegressionConfig
from .reporter import build_console_report, save_report_json
from .risk import build_recommendations, classify_regression, find_critical_regressions
from .test_comparison import compare_tests, failure_type_changes


class RegressionEngine:
    """Pure comparator for baseline vs candidate evaluation runs."""

    def __init__(self, config: RegressionConfig | None = None) -> None:
        self._config = config or RegressionConfig()

    def compare(
        self,
        baseline_run: TestRunResult,
        candidate_run: TestRunResult,
        *,
        baseline_version: AgentVersion | None = None,
        candidate_version: AgentVersion | None = None,
    ) -> RegressionReport:
        """Compare two stored run summaries and return a deterministic report."""

        baseline_version_id = baseline_version.version if baseline_version else baseline_run.agent_version
        candidate_version_id = candidate_version.version if candidate_version else candidate_run.agent_version

        score = compare_metric(baseline_run.average_score, candidate_run.average_score)
        pass_rate = compare_metric(baseline_run.pass_rate, candidate_run.pass_rate)
        failure_rate = compare_metric(baseline_run.failure_rate, candidate_run.failure_rate)
        confidence = compare_metric(baseline_run.average_confidence, candidate_run.average_confidence)
        min_confidence = compare_metric(baseline_run.min_confidence, candidate_run.min_confidence)
        low_confidence = compare_metric(
            low_confidence_rate(baseline_run, self._config.low_confidence_threshold),
            low_confidence_rate(candidate_run, self._config.low_confidence_threshold),
        )
        review_rate = compare_metric(baseline_run.review_rate, candidate_run.review_rate)
        human_review_rate = compare_metric(baseline_run.human_review_rate, candidate_run.human_review_rate)
        re_evaluation_rate = compare_metric(baseline_run.re_evaluation_rate, candidate_run.re_evaluation_rate)
        escalation_rate = compare_metric(baseline_run.escalation_rate, candidate_run.escalation_rate)

        dimension_changes = compare_dimensions(baseline_run, candidate_run, self._config)
        test_changes = compare_tests(baseline_run, candidate_run)
        improved_tests = [change.test_id for change in test_changes if change.transition == TestChangeStatus.FAIL_TO_PASS]
        regressed_tests = [change.test_id for change in test_changes if change.transition == TestChangeStatus.PASS_TO_FAIL]
        persistent_failures = [change.test_id for change in test_changes if change.transition == TestChangeStatus.FAIL_TO_FAIL]
        new_tests = [change.test_id for change in test_changes if change.transition == TestChangeStatus.NEW_TEST]
        missing_tests = [change.test_id for change in test_changes if change.transition == TestChangeStatus.MISSING_IN_CANDIDATE]
        type_changes = failure_type_changes(test_changes)
        critical_regressions = find_critical_regressions(test_changes, self._config)

        status, decision = classify_regression(
            score_change=score.change,
            pass_rate_change=pass_rate.change,
            failure_rate_change=failure_rate.change,
            confidence_change=confidence.change,
            review_rate_change=review_rate.change,
            dimension_changes=dimension_changes,
            improved_tests=improved_tests,
            regressed_tests=regressed_tests,
            critical_regressions=critical_regressions,
            config=self._config,
        )
        recommendations = build_recommendations(
            status=status,
            regressed_tests=regressed_tests,
            improved_tests=improved_tests,
            critical_regressions=critical_regressions,
            missing_tests=missing_tests,
            new_tests=new_tests,
            failure_type_change_count=len(type_changes),
            confidence_change=confidence.change,
            review_rate_change=review_rate.change,
            dimension_changes=dimension_changes,
            config=self._config,
        )

        return RegressionReport(
            report_id=f"regression-{baseline_run.run_id}-{candidate_run.run_id}",
            baseline_version=baseline_version_id,
            candidate_version=candidate_version_id,
            baseline_run_id=baseline_run.run_id,
            candidate_run_id=candidate_run.run_id,
            generated_at=candidate_run.completed_at,
            baseline_score=score.baseline,
            candidate_score=score.candidate,
            score_change=score.change,
            baseline_pass_rate=pass_rate.baseline,
            candidate_pass_rate=pass_rate.candidate,
            pass_rate_change=pass_rate.change,
            baseline_failure_rate=failure_rate.baseline,
            candidate_failure_rate=failure_rate.candidate,
            failure_rate_change=failure_rate.change,
            baseline_confidence=confidence.baseline,
            candidate_confidence=confidence.candidate,
            confidence_change=confidence.change,
            baseline_min_confidence=min_confidence.baseline,
            candidate_min_confidence=min_confidence.candidate,
            min_confidence_change=min_confidence.change,
            baseline_low_confidence_rate=low_confidence.baseline,
            candidate_low_confidence_rate=low_confidence.candidate,
            low_confidence_rate_change=low_confidence.change,
            baseline_review_rate=review_rate.baseline,
            candidate_review_rate=review_rate.candidate,
            review_rate_change=review_rate.change,
            baseline_human_review_rate=human_review_rate.baseline,
            candidate_human_review_rate=human_review_rate.candidate,
            human_review_rate_change=human_review_rate.change,
            baseline_re_evaluation_rate=re_evaluation_rate.baseline,
            candidate_re_evaluation_rate=re_evaluation_rate.candidate,
            re_evaluation_rate_change=re_evaluation_rate.change,
            baseline_escalation_rate=escalation_rate.baseline,
            candidate_escalation_rate=escalation_rate.candidate,
            escalation_rate_change=escalation_rate.change,
            overall_status=status,
            decision=decision,
            regression_detected=decision.value in {"regression", "critical_regression"},
            critical_regression=bool(critical_regressions),
            improved_tests=improved_tests,
            regressed_tests=regressed_tests,
            persistent_failures=persistent_failures,
            new_failures=regressed_tests,
            new_tests=new_tests,
            missing_tests=missing_tests,
            critical_regressions=critical_regressions,
            failure_type_changes=type_changes,
            dimension_changes=dimension_changes,
            test_changes=test_changes,
            recommendations=recommendations,
        )


def load_run_json(path: str | Path) -> TestRunResult:
    """Load a Module 7 TestRunResult JSON file."""

    return TestRunResult.model_validate_json(Path(path).read_text(encoding="utf-8"))


def _cli_main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="python -m evaluation.regression.engine",
        description="Compare two existing EchoLoop evaluation run JSON files.",
    )
    parser.add_argument("--baseline", required=True, help="Path to baseline TestRunResult JSON")
    parser.add_argument("--candidate", required=True, help="Path to candidate TestRunResult JSON")
    parser.add_argument("--output-dir", default="regression/results", help="Directory for regression JSON output")
    args = parser.parse_args(argv)

    baseline = load_run_json(args.baseline)
    candidate = load_run_json(args.candidate)
    report = RegressionEngine().compare(baseline, candidate)
    print(build_console_report(report))
    report_path = save_report_json(report, args.output_dir)
    print(f"\nJSON report written to: {report_path}")


if __name__ == "__main__":
    _cli_main()
