"""Tests for Module 8 regression report rendering, JSON export, and loading."""

from __future__ import annotations

import json

from model.regression.engine import RegressionEngine, load_run_json
from model.regression.reporter import build_console_report, save_report_json
from model.schemas import FailureType, RegressionType, TestRunResult
from model.tests.regression_fixtures import make_result, make_run


def make_report():
    baseline = make_run("v1", score=72.4, pass_rate=0.70, failure_rate=0.30, confidence=0.72, results=[make_result("TEST-003", passed=False, failure_type=FailureType.CONTEXT_LOSS)])
    candidate = make_run("v2", score=84.1, pass_rate=0.90, failure_rate=0.10, confidence=0.84, results=[make_result("TEST-003", passed=True)])
    return RegressionEngine().compare(baseline, candidate)


def test_report_contains_required_fields() -> None:
    report = make_report()
    assert report.baseline_version == "v1"
    assert report.candidate_version == "v2"
    assert report.score_change == 11.7
    assert report.pass_rate_change == 0.2
    assert report.failure_rate_change == -0.2
    assert report.confidence_change == 0.12
    assert report.overall_status == RegressionType.SIGNIFICANT_IMPROVEMENT
    assert report.improved_tests == ["TEST-003"]


def test_console_report() -> None:
    report = make_report()
    text = build_console_report(report)
    assert "ECHOLOOP REGRESSION REPORT" in text
    assert "Baseline:  v1" in text
    assert "Candidate: v2" in text
    assert "Change: +11.70" in text
    assert "Change: +20.0pp" in text
    assert "Change: -20.0pp" in text
    assert "SIGNIFICANT IMPROVEMENT" in text


def test_json_export(tmp_path) -> None:
    report = make_report()
    path = save_report_json(report, tmp_path)
    assert path == tmp_path / "regression-v1-v2.json"
    assert (tmp_path / "latest.json").exists()
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["baseline_version"] == "v1"
    assert data["candidate_version"] == "v2"
    assert data["recommendations"]


def test_load_run_json(tmp_path) -> None:
    run = make_run("v1", score=80)
    path = tmp_path / "v1.json"
    path.write_text(json.dumps(run.model_dump(mode="json")), encoding="utf-8")
    loaded = load_run_json(path)
    assert isinstance(loaded, TestRunResult)
    assert loaded.agent_version == "v1"
