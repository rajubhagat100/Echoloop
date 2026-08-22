"""Reporting for harness runs: machine-readable JSON and human-readable console output."""

from __future__ import annotations

import json
from pathlib import Path

from model.schemas import TestRunResult


def build_console_report(summary: TestRunResult) -> str:
    """Render a human-readable report from a run summary."""

    def fmt_rate(value: float) -> str:
        return f"{value * 100:.1f}%"

    lines = [
        "========================================",
        "ECHOLOOP EVALUATION REPORT",
        "========================================",
        f"Run ID:         {summary.run_id}",
        f"Agent Version:  {summary.agent_version}",
        "",
        f"Total Tests:        {summary.total_tests}",
        f"Passed:             {summary.passed_tests}",
        f"Failed:             {summary.failed_tests}",
        f"Execution Errors:   {summary.execution_errors}",
        f"Pass Rate:          {fmt_rate(summary.pass_rate)}",
        "",
        f"Average Score:      {summary.average_score}",
        f"Median Score:       {summary.median_score}",
        f"Min / Max Score:    {summary.min_score} / {summary.max_score}",
        f"Average Confidence: {summary.average_confidence}",
        "",
        f"Failure Rate:       {fmt_rate(summary.failure_rate)}",
        f"Review Rate:        {fmt_rate(summary.review_rate)}",
        "",
        "Failure Distribution:",
    ]
    if summary.failure_distribution:
        lines.extend(f"- {label}: {count}" for label, count in summary.failure_distribution.items())
    else:
        lines.append("- (none)")
    lines.append("")
    lines.append("Severity Distribution:")
    if summary.severity_distribution:
        lines.extend(f"- {label}: {count}" for label, count in summary.severity_distribution.items())
    else:
        lines.append("- (none)")
    lines.append("")
    lines.append("Dimension Averages:")
    lines.extend(f"- {label}: {value}" for label, value in summary.dimension_averages.items())
    lines.append("")
    lines.append("Review Breakdown:")
    lines.append(f"- Human review: {fmt_rate(summary.human_review_rate)}")
    lines.append(f"- Re-evaluate: {fmt_rate(summary.re_evaluation_rate)}")
    lines.append(f"- Escalate: {fmt_rate(summary.escalation_rate)}")
    lines.append(f"- Insufficient evidence: {fmt_rate(summary.insufficient_evidence_rate)}")
    lines.append("========================================")
    return "\n".join(lines)


def save_results_json(summary: TestRunResult, directory: str | Path = "results") -> Path:
    """Write the run summary to ``<dir>/run-<run_id>.json`` and ``<dir>/latest.json``.

    Returns the path of the run-specific file.
    """

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)

    run_path = directory / f"run-{summary.run_id}.json"
    latest_path = directory / "latest.json"
    payload = summary.model_dump(mode="json")

    run_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    latest_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return run_path
