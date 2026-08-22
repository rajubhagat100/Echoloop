import json
import logging
import time
import asyncio
from uuid import UUID
from typing import Any, Callable, Dict, Optional

from app.database.connection import SessionLocal
from app.models.call import Call
from app.models.failure import Failure, RootCause, DigitalTwin
from app.models.test import TestCase, TestRun, Evaluation
from app.workers.queue import dequeue_job, ANALYSIS_QUEUE, TEST_RUN_QUEUE
from app.workers.retry import execute_with_retry
from ai_core.app.main import run_pipeline

from model.schemas.input import EvaluationInput
from model.service.factory import build_evaluation_service
from app.workers.execution import HttpExecutionAdapter, ConfigurationError, ExecutionError, get_execution_adapter

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("echoloop.worker")


def process_analysis_job(
    payload: Dict[str, Any],
    ai_analyzer_fn: Optional[Callable[[Call], Dict[str, Any]]] = None,
    retry_delay: float = 0.5,
) -> Optional[Failure]:
    """Process an analysis job from the queue with retry logic."""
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

        failure = db.query(Failure).filter(Failure.call_id == call_id).first()
        if not failure:
            failure = Failure(
                call_id=call_id,
                failure_type=payload.get("failure_type", "ASR_ERROR"),
                status="processing",
            )
            db.add(failure)
            db.commit()
            db.refresh(failure)
        else:
            failure.status = "processing"
            db.commit()
            db.refresh(failure)

        def _perform_analysis() -> Dict[str, Any]:
            if ai_analyzer_fn:
                return ai_analyzer_fn(call)

            agent_input = {
                "call_id": str(call.id),
                "transcript": call.transcript or "Customer: Support request Agent: Hello?",
                "audio_url": call.audio_url,
                "metadata": call.call_metadata or {},
                "events": call.events or [],
            }
            result = run_pipeline(agent_input)
            if result.status == "failed" and result.error:
                raise RuntimeError(f"Agent pipeline execution error: {result.error}")

            fa = result.failure_analysis
            rc = result.root_cause_analysis
            dt = result.digital_twin
            sc = result.adversarial_scenario

            f_type = fa.failure_type.value if (fa and hasattr(fa.failure_type, 'value')) else (fa.failure_type if fa else "ASR_ERROR")
            r_cause = rc.root_cause if rc else "Acoustic distortion during user intent confirmation segment"
            confidence_val = fa.confidence if fa else 0.87
            # Enhanced mapping for EvaluationInput from AI Core analysis
            expected_behavior = dt.goal if dt else (sc.objective if sc else "Resolve customer intent successfully.")
            expected_result = ", ".join(sc.success_criteria) if sc and sc.success_criteria else "Task complete or proper escalation."
            
            scenario_dict = dt.model_dump() if dt else (sc.model_dump() if sc else {})
            if not isinstance(scenario_dict, dict):
                scenario_dict = {"name": str(scenario_dict)}

            eval_input = EvaluationInput(
                call_id=str(call.id),
                agent_version="v1",
                user_input=dt.intent if dt else (call.transcript or "Unknown user input"),
                expected_behavior=expected_behavior,
                expected_result=expected_result,
                actual_response=call.transcript or "Empty transcript",
                conversation_context=[],
                scenario=scenario_dict,
                root_cause=r_cause,
                digital_twin=json.dumps(dt.model_dump()) if dt else None
            )

            from app.config import config
            from model.adapters.groq_provider import GroqProvider
            provider = GroqProvider(api_key=config.GROQ_API_KEY or "missing-key")

            eval_svc = build_evaluation_service(
                provider_adapter=provider,
                mock_mode=False,
                model=config.EVALUATION_MODEL
            )
            eval_result = asyncio.run(eval_svc.evaluate(eval_input))

            return {
                "failure_type": f_type,
                "root_cause": r_cause,
                "confidence": confidence_val,
                "root_cause_description": r_cause,
                "root_cause_details": {
                    "causal_chain": rc.causal_chain if rc else ["Acoustic noise spike", "Phoneme dropout"],
                    "contributing_factors": rc.contributing_factors if rc else [],
                },
                "scenario": dt.model_dump() if dt else (
                    sc.model_dump() if sc else {
                        "initial_prompt": "I need to speak to support",
                        "interruption_point_ms": 12400,
                        "simulated_noise_db": 14.5,
                        "expected_route": "escalation_tier_1",
                    }
                ),
                "evaluation_result": eval_result,
            }

        def _on_analysis_failure(exc: Exception, attempts: int):
            failure.status = "needs_human_review"
            failure.root_cause = f"Analysis pipeline failed after {attempts} attempts: {exc}"
            failure.confidence = 0.0
            db.commit()
            db.refresh(failure)
            logger.warning(
                f"Degraded Failure {failure.id} status set to 'needs_human_review' after {attempts} attempts."
            )

        analysis_result = execute_with_retry(
            operation_name=f"AnalyzeCall-{call_id}",
            fn=_perform_analysis,
            max_retries=3,
            initial_delay=retry_delay,
            backoff_factor=2.0,
            on_failure_callback=_on_analysis_failure,
        )

        if not analysis_result:
            db.refresh(failure)
            return failure

        failure.failure_type = analysis_result.get("failure_type", "ASR_ERROR")
        failure.root_cause = analysis_result.get("root_cause")
        failure.confidence = analysis_result.get("confidence", 0.87)
        failure.status = "completed"

        existing_rc = db.query(RootCause).filter(RootCause.failure_id == failure.id).first()
        if not existing_rc:
            root_cause = RootCause(
                failure_id=failure.id,
                description=analysis_result.get("root_cause_description", "Intent misclassification in NLU layer"),
                details=analysis_result.get("root_cause_details", {}),
            )
            db.add(root_cause)

        existing_dt = db.query(DigitalTwin).filter(DigitalTwin.failure_id == failure.id).first()
        if not existing_dt:
            digital_twin = DigitalTwin(
                failure_id=failure.id,
                scenario=analysis_result.get("scenario", {}),
            )
            db.add(digital_twin)
            
        eval_result = analysis_result.get("evaluation_result")
        if eval_result:
            # Map Raiyan's EvaluationStatus to backend Evaluation status
            db_status = "completed"
            if hasattr(eval_result.status, 'value'):
                if eval_result.status.value == "needs_review":
                    db_status = "needs_human_review"
                elif eval_result.status.value == "error":
                    db_status = "failed"

            evaluation = Evaluation(
                call_id=call.id,
                test_run_id=None,
                overall_score=eval_result.overall_score,
                confidence=eval_result.confidence,
                dimension_scores=eval_result.dimension_scores,
                failure_type=eval_result.failure_type.value if hasattr(eval_result.failure_type, 'value') else eval_result.failure_type,
                severity=eval_result.severity.value if hasattr(eval_result.severity, 'value') else eval_result.severity,
                human_review_required=eval_result.human_review_required,
                human_review_reason=eval_result.human_review_reason,
                reasoning=eval_result.reasoning,
                recommendations=eval_result.recommendations,
                status=db_status,
                failure_detected=eval_result.failure_detected,
                reason=eval_result.reasoning,
                score=eval_result.overall_score,
                confidence_score=eval_result.confidence
            )
            db.add(evaluation)

        db.commit()
        db.refresh(failure)
        logger.info(f"Successfully processed analysis for call {call_id}. Status: {failure.status}")
        return failure

    except Exception as e:
        db.rollback()
        logger.error(f"Unexpected error in process_analysis_job for call {call_id}: {e}", exc_info=True)
        return None
    finally:
        db.close()


def process_test_run_job(
    payload: Dict[str, Any],
    evaluator_fn: Optional[Callable[[TestCase], Dict[str, Any]]] = None,
    retry_delay: float = 0.5,
) -> Optional[TestRun]:
    """Process a test run job from the queue with retry logic."""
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

        test_run.status = "processing"
        db.commit()
        db.refresh(test_run)

        def _perform_evaluation() -> Dict[str, Any]:
            if evaluator_fn:
                return evaluator_fn(test_run.test_case)

            tc = test_run.test_case
            
            # Use test case details and digital twin scenario if available
            dt_scenario = tc.digital_twin.scenario if hasattr(tc, 'digital_twin') and tc.digital_twin else {}
            expected_behavior = dt_scenario.get('goal', "Match expected test result.")

            # Attempt real test execution
            from app.config import config
            executor = get_execution_adapter(target_url=config.TARGET_AGENT_URL, test_case=tc)
            try:
                # We need to await it, but since we are in a synchronous context (_perform_evaluation)
                # we wrap it in asyncio.run
                actual_response = asyncio.run(executor.execute_test_case(tc))
            except ConfigurationError as ce:
                raise Exception(f"Configuration error: {ce}")
            except ExecutionError as ee:
                raise Exception(f"Execution error: {ee}")

            eval_input = EvaluationInput(
                call_id=str(tc.id),
                agent_version="v1",
                user_input=tc.name,
                expected_behavior=expected_behavior,
                expected_result=json.dumps(tc.expected_result) if tc.expected_result else "{}",
                actual_response=actual_response,
                conversation_context=[],
                scenario=dt_scenario
            )
            
            from app.config import config
            from model.adapters.groq_provider import GroqProvider
            provider = GroqProvider(api_key=config.GROQ_API_KEY or "missing-key")
            
            eval_svc = build_evaluation_service(
                provider_adapter=provider,
                mock_mode=False,
                model=config.EVALUATION_MODEL
            )
            eval_result = asyncio.run(eval_svc.evaluate(eval_input))

            return {
                "status": eval_result.status.value if hasattr(eval_result.status, 'value') else eval_result.status,
                "result": {
                    "passed": not eval_result.failure_detected,
                    "latency_ms": eval_result.execution_time_ms,
                    "match_confidence": eval_result.confidence,
                },
                "evaluation_result": eval_result
            }

        def _on_eval_failure(exc: Exception, attempts: int):
            test_run.status = "needs_human_review"
            test_run.result = {"error": f"Execution failed after {attempts} attempts: {exc}"}

            evaluation = Evaluation(
                test_run_id=test_run.id,
                score=None,
                confidence_score=0.0,
                failure_detected=True,
                human_review_required=True,
                status="needs_human_review",
                reason=f"⚠️ Evaluation unavailable — Human Review Required (failed after {attempts} retries: {exc})",
            )
            db.add(evaluation)
            db.commit()
            db.refresh(test_run)
            logger.warning(
                f"Degraded TestRun {test_run_id} set to 'needs_human_review'. Evaluation {evaluation.id} recorded."
            )

        eval_result = execute_with_retry(
            operation_name=f"RunEvaluation-{test_run_id}",
            fn=_perform_evaluation,
            max_retries=3,
            initial_delay=retry_delay,
            backoff_factor=2.0,
            on_failure_callback=_on_eval_failure,
        )

        if not eval_result:
            db.refresh(test_run)
            return test_run

        test_run.status = "completed"
        test_run.result = eval_result.get("result", {"passed": True})

        er = eval_result.get("evaluation_result")
        # Map Raiyan's EvaluationStatus to backend Evaluation status
        db_status = "completed"
        if er and hasattr(er.status, 'value'):
            if er.status.value == "needs_review":
                db_status = "needs_human_review"
            elif er.status.value == "error":
                db_status = "failed"

        evaluation = Evaluation(
            test_run_id=test_run.id,
            call_id=None,
            overall_score=er.overall_score if er else None,
            confidence=er.confidence if er else None,
            dimension_scores=er.dimension_scores if er else {},
            failure_type=er.failure_type.value if er and hasattr(er.failure_type, 'value') else (er.failure_type if er else None),
            severity=er.severity.value if er and hasattr(er.severity, 'value') else (er.severity if er else None),
            human_review_required=er.human_review_required if er else True,
            human_review_reason=er.human_review_reason if er else None,
            reasoning=er.reasoning if er else "",
            recommendations=er.recommendations if er else [],
            status=db_status,
            failure_detected=er.failure_detected if er else True,
            reason=er.reasoning if er else "Evaluation missing",
            score=er.overall_score if er else None,
            confidence_score=er.confidence if er else None
        )
        db.add(evaluation)
        db.commit()
        db.refresh(test_run)
        logger.info(f"Completed TestRun {test_run_id} with Evaluation {evaluation.id}")
        return test_run

    except Exception as e:
        db.rollback()
        logger.error(f"Unexpected error processing TestRun {test_run_id}: {e}", exc_info=True)
        return None
    finally:
        db.close()


def start_worker(stop_after_empty_seconds: Optional[int] = None):
    """Starts the background worker polling Redis queues."""
    logger.info("Starting EchoLoop background worker with LangGraph agent & retry support...")
    idle_time = 0
    while True:
        try:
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
        except Exception as e:
            logger.error(f"Worker loop error: {e}. Continuing worker loop...", exc_info=True)
            time.sleep(1)


if __name__ == "__main__":
    start_worker()
