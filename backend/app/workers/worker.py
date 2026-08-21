import json
import logging
import time
from uuid import UUID
from typing import Any, Dict, Optional

from app.database.connection import SessionLocal
from app.models.call import Call
from app.models.failure import Failure, RootCause, DigitalTwin
from app.models.test import TestCase, TestRun, Evaluation
from app.workers.queue import dequeue_job, ANALYSIS_QUEUE, TEST_RUN_QUEUE

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("echoloop.worker")


def process_analysis_job(payload: Dict[str, Any]) -> Optional[Failure]:
    """Process an analysis job from the queue.

    Scaffold for Ram's LangGraph root-cause analysis agent.
    """
    call_id_str = payload.get("call_id")
    if not call_id_str:
        logger.error("Analysis job missing call_id")
        return None

    call_id = UUID(str(call_id_str))
    db = SessionLocal()
    try:
        call = db.query(Call).filter(Call.id == call_id).first()
        if not call:
            logger.warning(f"Call with id {call_id} not found")
            return None

        # Check if failure already exists for this call or create one
        failure = db.query(Failure).filter(Failure.call_id == call_id).first()
        if not failure:
            failure = Failure(
                call_id=call_id,
                failure_type=payload.get("failure_type", "ASR_ERROR"),
                root_cause=payload.get("root_cause", "Acoustic distortion during user intent confirmation segment"),
                confidence=payload.get("confidence", 0.87),
            )
            db.add(failure)
            db.flush()

            # Create placeholder root cause
            root_cause = RootCause(
                failure_id=failure.id,
                description="Audio clipping in 00:12-00:15 causing intent misclassification in NLU layer",
                details={"audio_segment": "00:12-00:15", "detected_phonemes": ["k", "æ", "t"], "expected": "contact"},
            )
            db.add(root_cause)

            # Create placeholder digital twin
            digital_twin = DigitalTwin(
                failure_id=failure.id,
                scenario={
                    "initial_prompt": "I need to speak to support",
                    "interruption_point_ms": 12400,
                    "simulated_noise_db": 14.5,
                    "expected_route": "escalation_tier_1",
                },
            )
            db.add(digital_twin)
            db.commit()
            db.refresh(failure)
            logger.info(f"Processed analysis for call {call_id}. Generated Failure ID: {failure.id}")
        else:
            logger.info(f"Failure already exists for call {call_id}: {failure.id}")

        return failure
    except Exception as e:
        db.rollback()
        logger.error(f"Error processing analysis job for call {call_id}: {e}", exc_info=True)
        return None
    finally:
        db.close()


def process_test_run_job(payload: Dict[str, Any]) -> Optional[TestRun]:
    """Process a test run job from the queue.

    Scaffold for Raiyan's 20-test evaluation harness & judge model.
    """
    test_run_id_str = payload.get("test_run_id")
    if not test_run_id_str:
        logger.error("Test run job missing test_run_id")
        return None

    test_run_id = UUID(str(test_run_id_str))
    db = SessionLocal()
    try:
        test_run = db.query(TestRun).filter(TestRun.id == test_run_id).first()
        if not test_run:
            logger.warning(f"TestRun with id {test_run_id} not found")
            return None

        # Simulate execution
        test_run.status = "completed"
        test_run.result = {
            "passed": True,
            "latency_ms": 1340,
            "turns_completed": 3,
            "match_confidence": 0.94,
        }

        # Create evaluation record (scaffold for Raiyan's evaluation)
        evaluation = Evaluation(
            test_run_id=test_run.id,
            score=88.5,
            confidence_score=0.91,
            failure_detected=False,
            human_review_required=False,
            reason="Voice twin simulation passed regression criteria; acoustic intent recognized correctly.",
        )
        db.add(evaluation)
        db.commit()
        db.refresh(test_run)
        logger.info(f"Completed TestRun {test_run_id} with Evaluation {evaluation.id}")
        return test_run
    except Exception as e:
        db.rollback()
        logger.error(f"Error processing TestRun {test_run_id}: {e}", exc_info=True)
        return None
    finally:
        db.close()


def start_worker(stop_after_empty_seconds: Optional[int] = None):
    """Starts the background worker polling Redis queues."""
    logger.info("Starting EchoLoop background worker...")
    idle_time = 0
    while True:
        job = dequeue_job(ANALYSIS_QUEUE, timeout=2)
        if job:
            idle_time = 0
            logger.info(f"Picked up analysis job from queue: {job.get('job_id')}")
            process_analysis_job(job)
            continue

        test_job = dequeue_job(TEST_RUN_QUEUE, timeout=2)
        if test_job:
            idle_time = 0
            logger.info(f"Picked up test run job from queue: {test_job.get('job_id')}")
            process_test_run_job(test_job)
            continue

        idle_time += 2
        if stop_after_empty_seconds and idle_time >= stop_after_empty_seconds:
            logger.info("No more jobs in queue. Stopping worker.")
            break


if __name__ == "__main__":
    start_worker()
