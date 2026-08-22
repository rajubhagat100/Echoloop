from typing import List
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.database.connection import get_db
from app.models.test import TestCase, TestRun
from app.schemas.test import (
    TestCaseCreate,
    TestCaseResponse,
    TestRunResponse,
    TestRunTriggerRequest,
    TestRunTriggerResponse,
)
from app.workers.queue import enqueue_job, TEST_RUN_QUEUE, QueueUnavailableError

router = APIRouter(tags=["Tests"])


@router.post("/tests", response_model=TestCaseResponse, status_code=status.HTTP_201_CREATED)
def create_test_case(test_in: TestCaseCreate, db: Session = Depends(get_db)):
    """Create a new regression test case from a digital twin scenario or standalone."""
    test_case = TestCase(
        name=test_in.name,
        scenario_id=test_in.scenario_id,
        expected_result=test_in.expected_result,
    )
    db.add(test_case)
    db.commit()
    db.refresh(test_case)
    return test_case


@router.get("/tests", response_model=List[TestCaseResponse])
def list_test_cases(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
):
    """List all registered test cases."""
    test_cases = db.query(TestCase).offset(skip).limit(limit).all()
    return test_cases


@router.post("/tests/run", response_model=TestRunTriggerResponse, status_code=status.HTTP_200_OK)
def trigger_test_run(payload: TestRunTriggerRequest, db: Session = Depends(get_db)):
    """Trigger execution of a test case against the voice-agent simulation harness."""
    test_case = db.query(TestCase).filter(TestCase.id == payload.test_case_id).first()
    if not test_case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"TestCase with id '{payload.test_case_id}' not found",
        )

    # Create a pending test run
    test_run = TestRun(
        test_case_id=test_case.id,
        status="pending",
        result={},
    )
    db.add(test_run)
    db.commit()
    db.refresh(test_run)

    # Enqueue to Redis for background evaluation worker with graceful degradation
    job_payload = {
        "test_run_id": str(test_run.id),
        "test_case_id": str(test_case.id),
        "scenario_id": str(test_case.scenario_id) if test_case.scenario_id else None,
    }

    try:
        task_id = enqueue_job(TEST_RUN_QUEUE, job_payload, raise_on_error=True)
    except QueueUnavailableError as e:
        test_run.status = "needs_human_review"
        test_run.result = {"error": "Background queue unavailable during trigger"}
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Background queue service is currently unavailable. Test run flagged for manual evaluation.",
        ) from e

    return TestRunTriggerResponse(
        status="enqueued",
        task_id=task_id,
        test_run_id=test_run.id,
        test_case_id=test_case.id,
        message="Test run job enqueued for evaluation",
    )


@router.post("/mock_target")
def mock_target_agent(payload: dict):
    """Mock target agent endpoint for E2E testing."""
    input_text = payload.get("input_text", "")
    return {"actual_response": f"Mock response for: {input_text}"}
