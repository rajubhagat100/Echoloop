import unittest
import uuid
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi import HTTPException

from app.database.connection import SessionLocal
from app.models.call import Call
from app.models.failure import Failure, RootCause, DigitalTwin
from app.models.test import TestCase, TestRun, Evaluation
from app.models.model_version import ModelVersion
from app.schemas.contracts import (
    BackendToAIRequest,
    AIToBackendResponse,
    EvaluationToBackendResponse,
    BackendToFrontendResponse,
)
from app.schemas.call import CallCreate, CallResponse
from app.schemas.failure import FailureResponse, AnalyzeRequest, AnalyzeResponse
from app.schemas.test import TestCaseCreate, TestCaseResponse, TestRunTriggerRequest
from app.schemas.evaluation import EvaluationResponse
from app.api.calls import create_call, get_call
from app.api.analysis import analyze_call
from app.api.failures import get_failures, get_failure
from app.api.tests import create_test_case, list_test_cases, trigger_test_run
from app.api.evaluations import get_evaluation
from app.workers.worker import process_analysis_job, process_test_run_job
from app.workers.queue import enqueue_job, dequeue_job, QueueUnavailableError
from app.workers.retry import execute_with_retry
from app.main import check_dependencies


class TestEchoLoopBackend(unittest.TestCase):
    def setUp(self):
        self.db = SessionLocal()

    def tearDown(self):
        self.db.close()

    def test_01_frozen_contracts(self):
        """Verify strict adherence to frozen interface contracts."""
        # 1. Backend -> AI Contract (Ram)
        ai_req = BackendToAIRequest(
            call_id="call_001",
            transcript="Hello, I want to return my item.",
            audio_url="https://s3.amazonaws.com/echoloop/call_001.wav",
            events=[{"timestamp": 12.4, "type": "interruption"}],
            metadata={"agent_id": "support-v2", "duration_sec": 45},
        )
        ai_dict = ai_req.model_dump()
        self.assertIn("call_id", ai_dict)
        self.assertIn("transcript", ai_dict)
        self.assertIn("audio_url", ai_dict)
        self.assertIn("events", ai_dict)
        self.assertIn("metadata", ai_dict)

        # 2. AI -> Backend Contract (Ram)
        ai_resp = AIToBackendResponse(
            failure_type="ASR_ERROR",
            root_cause="Acoustic echo cancellation failed at 00:12",
            confidence=0.87,
            digital_twin={"simulated_noise_db": 12.0},
            scenario={"target_intent": "refund_request"},
        )
        ai_resp_dict = ai_resp.model_dump()
        self.assertEqual(ai_resp_dict["failure_type"], "ASR_ERROR")
        self.assertEqual(ai_resp_dict["confidence"], 0.87)

        # 3. Evaluation -> Backend Contract (Raiyan)
        eval_resp = EvaluationToBackendResponse(
            score=78,
            confidence_score=0.64,
            failure_detected=True,
            human_review_required=False,
            reason="Noise floor caused 1 turn failure",
        )
        eval_dict = eval_resp.model_dump()
        self.assertEqual(eval_dict["score"], 78)
        self.assertEqual(eval_dict["failure_detected"], True)
        self.assertEqual(eval_dict["human_review_required"], False)

        # 4. Backend -> Frontend Contract (Raju)
        front_resp = BackendToFrontendResponse(
            status="completed",
            failure={"type": "ASR_ERROR"},
            root_cause={"summary": "Audio clipping"},
            evaluation={"score": 92.0},
            regression_test={"test_id": "test_123"},
        )
        front_dict = front_resp.model_dump()
        self.assertEqual(front_dict["status"], "completed")
        self.assertIn("failure", front_dict)
        self.assertIn("root_cause", front_dict)
        self.assertIn("evaluation", front_dict)
        self.assertIn("regression_test", front_dict)

    def test_02_calls_api_and_model(self):
        """Test POST /calls and GET /calls/{id}."""
        call_in = CallCreate(
            transcript="Agent: How can I help? User: My order #1234 is delayed.",
            audio_url="https://echoloop.storage/calls/test_call_01.mp3",
            events=[{"offset_ms": 1500, "event": "user_speech_start"}],
            metadata={"caller_tier": "gold", "customer_id": "cust_9988"},
        )
        created_call = create_call(call_in, db=self.db)
        self.assertIsNotNone(created_call.id)
        self.assertEqual(created_call.transcript, call_in.transcript)

        # Retrieve call
        fetched_call = get_call(created_call.id, db=self.db)
        self.assertEqual(fetched_call.id, created_call.id)
        self.assertEqual(fetched_call.call_metadata, {"caller_tier": "gold", "customer_id": "cust_9988"})

    @patch("app.api.analysis.enqueue_job")
    def test_03_analysis_and_failures_api_and_status(self, mock_enqueue):
        """Test POST /analyze, GET /failures, and GET /failures/{id} with status field."""
        mock_enqueue.return_value = "mock_task_id"
        call = Call(
            transcript="User: I want to cancel my ticket. Agent: Goodbye.",
            audio_url="https://echoloop.storage/calls/premature_hangup.mp3",
            events=[],
            call_metadata={"issue": "abrupt_hangup"},
        )
        self.db.add(call)
        self.db.commit()
        self.db.refresh(call)

        # Trigger analysis
        req = AnalyzeRequest(call_id=call.id)
        analysis_resp = analyze_call(req, db=self.db)
        self.assertEqual(analysis_resp.status, "enqueued")
        self.assertIsNotNone(analysis_resp.failure_id)

        # Fetch failure and verify status field
        failure = get_failure(analysis_resp.failure_id, db=self.db)
        self.assertEqual(failure.id, analysis_resp.failure_id)
        self.assertEqual(failure.call_id, call.id)
        self.assertIn(failure.status, ["pending", "processing", "completed", "needs_human_review"])
        self.assertGreater(len(failure.root_causes), 0)
        self.assertGreater(len(failure.digital_twins), 0)

    @patch("app.api.tests.enqueue_job")
    @patch("app.workers.execution.HttpExecutionAdapter.execute_test_case", new_callable=AsyncMock)
    @patch("model.adapters.groq_provider.ChatOpenAI.ainvoke")
    def test_04_tests_and_evaluations_api(self, mock_ainvoke, mock_execute, mock_enqueue):
        """Test POST /tests, GET /tests, POST /tests/run, and GET /evaluations/{id} with status."""
        mock_enqueue.return_value = "mock_task_id"
        mock_execute.return_value = "Mock target agent response"
        
        import json
        from unittest.mock import MagicMock
        mock_response = MagicMock()
        mock_response.content = json.dumps({
            "correctness": 90.0,
            "context_handling": 90.0,
            "recovery": 90.0,
            "policy_compliance": 90.0,
            "conversation_quality": 90.0,
            "reasoning": {
                "correctness": "ok",
                "context_handling": "ok",
                "recovery": "ok",
                "policy_compliance": "ok",
                "conversation_quality": "ok"
            },
            "evidence": [],
            "confidence": 0.9,
            "recovery_applicable": True
        })
        mock_ainvoke.return_value = mock_response

        test_in = TestCaseCreate(
            name="Acoustic Noise Resilience Test",
            expected_result={"max_turns": 4, "intent_preserved": True},
        )
        created_test = create_test_case(test_in, db=self.db)
        self.assertIsNotNone(created_test.id)
        self.assertEqual(created_test.name, "Acoustic Noise Resilience Test")

        # Trigger test run
        run_trigger = TestRunTriggerRequest(test_case_id=created_test.id)
        run_resp = trigger_test_run(run_trigger, db=self.db)
        self.assertEqual(run_resp.status, "enqueued")
        self.assertIsNotNone(run_resp.test_run_id)

        # Execute worker on test run
        processed_run = process_test_run_job({"test_run_id": str(run_resp.test_run_id)})
        self.assertIsNotNone(processed_run)
        self.assertEqual(processed_run.status, "completed")

        # Fetch evaluation created by the worker and verify status
        eval_record = self.db.query(Evaluation).filter(Evaluation.test_run_id == run_resp.test_run_id).first()
        self.assertIsNotNone(eval_record)
        self.assertEqual(eval_record.status, "completed")
        fetched_eval = get_evaluation(eval_record.id, db=self.db)
        self.assertEqual(fetched_eval.id, eval_record.id)
        self.assertEqual(fetched_eval.status, "completed")
        self.assertGreater(fetched_eval.score, 0.0)

    def test_05_retry_logic_and_degradation(self):
        """Test generic retry logic: transient retry success and exhausted retry fallback."""
        attempt_count = 0

        def flaky_func():
            nonlocal attempt_count
            attempt_count += 1
            if attempt_count < 3:
                raise ConnectionResetError("Temporary network reset")
            return "recovered_value"

        # 1. Transient recovery
        res = execute_with_retry("FlakyOp", flaky_func, max_retries=3, initial_delay=0.01)
        self.assertEqual(res, "recovered_value")
        self.assertEqual(attempt_count, 3)

        # 2. Exhausted retries triggering callback
        failed_attempts = 0
        callback_invoked = False

        def always_fail():
            nonlocal failed_attempts
            failed_attempts += 1
            raise TimeoutError("Downstream service timed out")

        def on_fail(exc, retries):
            nonlocal callback_invoked
            callback_invoked = True
            self.assertEqual(retries, 3)

        res2 = execute_with_retry(
            "FailingOp",
            always_fail,
            max_retries=3,
            initial_delay=0.01,
            on_failure_callback=on_fail,
        )
        self.assertIsNone(res2)
        self.assertEqual(failed_attempts, 3)
        self.assertTrue(callback_invoked)

    def test_06_worker_graceful_degradation_on_failure(self):
        """Test worker transitioning status to 'needs_human_review' when downstream calls fail."""
        # 1. Analysis failure degradation
        call = Call(
            transcript="User: I cannot hear anything. Agent: Hello?",
            audio_url="https://echoloop.storage/calls/silent_failure.mp3",
            events=[],
            call_metadata={"type": "audio_issue"},
        )
        self.db.add(call)
        self.db.commit()
        self.db.refresh(call)

        def failing_ai_analyzer(_call):
            raise RuntimeError("Ram's LangGraph model API unreachable / 503")

        degraded_failure = process_analysis_job(
            {"call_id": str(call.id)},
            ai_analyzer_fn=failing_ai_analyzer,
            retry_delay=0.01,
        )
        self.assertIsNotNone(degraded_failure)
        self.assertEqual(degraded_failure.status, "needs_human_review")
        self.assertIn("Analysis pipeline failed", degraded_failure.root_cause)

        # 2. Test run evaluation failure degradation
        test_case = TestCase(name="Failing Test Case", expected_result={})
        self.db.add(test_case)
        self.db.commit()
        self.db.refresh(test_case)

        test_run = TestRun(test_case_id=test_case.id, status="pending")
        self.db.add(test_run)
        self.db.commit()
        self.db.refresh(test_run)

        def failing_evaluator(_tc):
            raise ConnectionError("Raiyan's evaluation judge model timed out")

        degraded_run = process_test_run_job(
            {"test_run_id": str(test_run.id)},
            evaluator_fn=failing_evaluator,
            retry_delay=0.01,
        )
        self.assertIsNotNone(degraded_run)
        self.assertEqual(degraded_run.status, "needs_human_review")

        # Verify evaluation record created with needs_human_review
        degraded_eval = self.db.query(Evaluation).filter(Evaluation.test_run_id == test_run.id).first()
        self.assertIsNotNone(degraded_eval)
        self.assertEqual(degraded_eval.status, "needs_human_review")
        self.assertTrue(degraded_eval.human_review_required)
        self.assertIn("Human Review Required", degraded_eval.reason)

    def test_07_api_error_handling_and_dependencies_health(self):
        """Test API 503 error handling when Redis fails and GET /health/dependencies."""
        # 1. Dependency check returns status ok when live
        resp = check_dependencies()
        import json
        data = json.loads(resp.body.decode("utf-8"))
        self.assertIn("database", data)
        self.assertIn("redis", data)
        self.assertIn(data["status"], ["ok", "degraded"])

        # 2. API graceful 503 when Redis is unavailable
        call = Call(
            transcript="Test call for redis failure.",
            call_metadata={},
        )
        self.db.add(call)
        self.db.commit()
        self.db.refresh(call)

        with patch("app.api.analysis.enqueue_job", side_effect=QueueUnavailableError("Redis down")):
            with self.assertRaises(HTTPException) as cm:
                analyze_call(AnalyzeRequest(call_id=call.id), db=self.db)
            self.assertEqual(cm.exception.status_code, 503)

        # 3. Test run trigger 503 when Redis is unavailable
        test_case = TestCase(name="Test Case For Redis Failure", expected_result={})
        self.db.add(test_case)
        self.db.commit()
        self.db.refresh(test_case)

        with patch("app.api.tests.enqueue_job", side_effect=QueueUnavailableError("Redis down")):
            with self.assertRaises(HTTPException) as cm:
                trigger_test_run(TestRunTriggerRequest(test_case_id=test_case.id), db=self.db)
            self.assertEqual(cm.exception.status_code, 503)


if __name__ == "__main__":
    unittest.main()
