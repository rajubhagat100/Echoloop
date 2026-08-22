"""Tests for JSON export and the console report."""

from __future__ import annotations

import asyncio
import json

from model.harness import (
    EvaluationHarness,
    MockEvaluationPipeline,
    build_console_report,
    save_results_json,
)


def make_summary(tmp_path):
    summary = asyncio.run(EvaluationHarness(MockEvaluationPipeline()).run_all("v1", run_id="test-run"))
    return summary


class TestSaveResultsJson:
    def test_writes_run_and_latest(self, tmp_path) -> None:
        summary = make_summary(tmp_path)
        run_path = save_results_json(summary, tmp_path)
        assert run_path == tmp_path / "run-test-run.json"
        assert run_path.exists()
        assert (tmp_path / "latest.json").exists()

    def test_json_roundtrip(self, tmp_path) -> None:
        summary = make_summary(tmp_path)
        run_path = save_results_json(summary, tmp_path)
        data = json.loads(run_path.read_text(encoding="utf-8"))
        assert data["run_id"] == "test-run"
        assert data["agent_version"] == "v1"
        assert data["total_tests"] == 20
        assert len(data["results"]) == 20
        assert "failure_distribution" in data
        assert "dimension_averages" in data


class TestConsoleReport:
    def test_report_contains_key_sections(self) -> None:
        summary = make_summary(None)
        report = build_console_report(summary)
        assert "ECHOLOOP EVALUATION REPORT" in report
        assert "Agent Version:  v1" in report
        assert "Total Tests:        20" in report
        assert "Passed:             20" in report
        assert "Pass Rate:          100.0%" in report
        assert "Failure Distribution:" in report
        assert "Severity Distribution:" in report
        assert "Dimension Averages:" in report

    def test_report_mentions_run_id(self) -> None:
        summary = make_summary(None)
        assert f"Run ID:         {summary.run_id}" in build_console_report(summary)
