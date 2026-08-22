"""Tests for test-id based regression comparison."""

from __future__ import annotations

from model.regression.test_comparison import compare_tests, failure_type_changes
from model.schemas import FailureType, TestChangeStatus
from model.tests.regression_fixtures import make_result, make_run


def test_matches_by_test_id_not_position() -> None:
    baseline = make_run("v1", results=[make_result("TEST-001"), make_result("TEST-002", passed=False)])
    candidate = make_run("v2", results=[make_result("TEST-002", passed=True), make_result("TEST-001")])
    changes = compare_tests(baseline, candidate)
    by_id = {change.test_id: change for change in changes}
    assert by_id["TEST-001"].transition == TestChangeStatus.PASS_TO_PASS
    assert by_id["TEST-002"].transition == TestChangeStatus.FAIL_TO_PASS


def test_pass_to_fail_detected() -> None:
    baseline = make_run("v1", results=[make_result("TEST-003", passed=True)])
    candidate = make_run("v2", results=[make_result("TEST-003", passed=False, failure_type=FailureType.CONTEXT_LOSS)])
    assert compare_tests(baseline, candidate)[0].transition == TestChangeStatus.PASS_TO_FAIL


def test_fail_to_pass_detected() -> None:
    baseline = make_run("v1", results=[make_result("TEST-006", passed=False, failure_type=FailureType.RECOVERY_FAILURE)])
    candidate = make_run("v2", results=[make_result("TEST-006", passed=True)])
    assert compare_tests(baseline, candidate)[0].transition == TestChangeStatus.FAIL_TO_PASS


def test_persistent_failure_detected() -> None:
    baseline = make_run("v1", results=[make_result("TEST-012", passed=False, failure_type=FailureType.INCOMPLETE_RESPONSE)])
    candidate = make_run("v2", results=[make_result("TEST-012", passed=False, failure_type=FailureType.INCOMPLETE_RESPONSE)])
    assert compare_tests(baseline, candidate)[0].transition == TestChangeStatus.FAIL_TO_FAIL


def test_failure_type_change_detected() -> None:
    baseline = make_run("v1", results=[make_result("TEST-003", passed=False, failure_type=FailureType.CONTEXT_LOSS)])
    candidate = make_run("v2", results=[make_result("TEST-003", passed=False, failure_type=FailureType.INCORRECT_ANSWER)])
    changes = failure_type_changes(compare_tests(baseline, candidate))
    assert len(changes) == 1
    assert changes[0].baseline_failure == FailureType.CONTEXT_LOSS
    assert changes[0].candidate_failure == FailureType.INCORRECT_ANSWER


def test_missing_and_new_tests_detected() -> None:
    baseline = make_run("v1", results=[make_result("TEST-001"), make_result("TEST-002")])
    candidate = make_run("v2", results=[make_result("TEST-001"), make_result("TEST-099")])
    by_id = {change.test_id: change for change in compare_tests(baseline, candidate)}
    assert by_id["TEST-002"].transition == TestChangeStatus.MISSING_IN_CANDIDATE
    assert by_id["TEST-099"].transition == TestChangeStatus.NEW_TEST
