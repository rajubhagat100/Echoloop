"""Regression report rendering and JSON export."""

from __future__ import annotations

import json
from pathlib import Path

from model.schemas import RegressionReport


def build_console_report(report: RegressionReport) -> str:
    """Render a human-readable regression report."""

    def rate(value: float) -> str:
        return f"{value * 100:.1f}%"

    def pp(value: float) -> str:
        sign = "+" if value >= 0 else ""
        return f"{sign}{value * 100:.1f}pp"

    def score_delta(value: float) -> str:
        sign = "+" if value >= 0 else ""
        return f"{sign}{value:.2f}"

    lines = [
        "========================================",
        "ECHOLOOP REGRESSION REPORT",
        "========================================",
        "",
        f"Baseline:  {report.baseline_version}",
        f"Candidate: {report.candidate_version}",
        "",
        "Score:",
        f"{report.baseline_score:.2f} -> {report.candidate_score:.2f}",
        f"Change: {score_delta(report.score_change)}",
        "",
        "Pass Rate:",
        f"{rate(report.baseline_pass_rate)} -> {rate(report.candidate_pass_rate)}",
        f"Change: {pp(report.pass_rate_change)}",
        "",
        "Failure Rate:",
        f"{rate(report.baseline_failure_rate)} -> {rate(report.candidate_failure_rate)}",
        f"Change: {pp(report.failure_rate_change)}",
        "",
        "Confidence:",
        f"{report.baseline_confidence:.2f} -> {report.candidate_confidence:.2f}",
        f"Change: {score_delta(report.confidence_change)}",
        "",
        f"Improved Tests:        {len(report.improved_tests)}",
        f"Regressed Tests:       {len(report.regressed_tests)}",
        f"Persistent Failures:   {len(report.persistent_failures)}",
        f"Critical Regressions:  {len(report.critical_regressions)}",
        f"New Tests:             {len(report.new_tests)}",
        f"Missing Tests:         {len(report.missing_tests)}",
        "",
        "STATUS:",
        report.overall_status.value.upper().replace("_", " "),
        "",
        "DECISION:",
        report.decision.value.upper().replace("_", " "),
        "",
        "Recommendations:",
    ]
    lines.extend(f"- {recommendation}" for recommendation in report.recommendations)
    lines.append("========================================")
    return "\n".join(lines)


def save_report_json(report: RegressionReport, directory: str | Path = "regression/results") -> Path:
    """Write ``regression-<baseline>-<candidate>.json`` and ``latest.json``."""

    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    run_path = directory / f"regression-{report.baseline_version}-{report.candidate_version}.json"
    latest_path = directory / "latest.json"
    payload = json.dumps(report.model_dump(mode="json"), indent=2)
    run_path.write_text(payload, encoding="utf-8")
    latest_path.write_text(payload, encoding="utf-8")
    return run_path
