import unittest
import uuid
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
from app.workers.queue import enqueue_job, dequeue_job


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
        self.assertIn("status", front_dict)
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

    def test_03_analysis_and_failures_api(self):
        """Test POST /analyze, GET /failures, and GET /failures/{id}."""
        # Create a call first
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

        # Fetch failures list
        failures = get_failures(db=self.db)
        self.assertGreater(len(failures), 0)

        # Fetch specific failure
        failure = get_failure(analysis_resp.failure_id, db=self.db)
        self.assertEqual(failure.id, analysis_resp.failure_id)
        self.assertEqual(failure.call_id, call.id)
        self.assertGreater(len(failure.root_causes), 0)
        self.assertGreater(len(failure.digital_twins), 0)

    def test_04_tests_and_evaluations_api(self):
        """Test POST /tests, GET /tests, POST /tests/run, and GET /evaluations/{id}."""
        # Create test case
        test_in = TestCaseCreate(
            name="Acoustic Noise Resilience Test",
            expected_result={"max_turns": 4, "intent_preserved": True},
        )
        created_test = create_test_case(test_in, db=self.db)
        self.assertIsNotNone(created_test.id)
        self.assertEqual(created_test.name, "Acoustic Noise Resilience Test")

        # List tests
        tests_list = list_test_cases(db=self.db)
        self.assertGreater(len(tests_list), 0)

        # Trigger test run
        run_trigger = TestRunTriggerRequest(test_case_id=created_test.id)
        run_resp = trigger_test_run(run_trigger, db=self.db)
        self.assertEqual(run_resp.status, "enqueued")
        self.assertIsNotNone(run_resp.test_run_id)

        # Execute worker on test run
        processed_run = process_test_run_job({"test_run_id": str(run_resp.test_run_id)})
        self.assertIsNotNone(processed_run)
        self.assertEqual(processed_run.status, "completed")

        # Fetch evaluation created by the worker
        eval_record = self.db.query(Evaluation).filter(Evaluation.test_run_id == run_resp.test_run_id).first()
        self.assertIsNotNone(eval_record)
        fetched_eval = get_evaluation(eval_record.id, db=self.db)
        self.assertEqual(fetched_eval.id, eval_record.id)
        self.assertGreater(fetched_eval.score, 0.0)

    def test_05_redis_queue_and_worker(self):
        """Test queue enqueueing and worker processing."""
        call = Call(
            transcript="User: Reschedule flight to tomorrow.",
            audio_url="https://echoloop.storage/calls/reschedule.mp3",
            events=[],
            call_metadata={"type": "travel_booking"},
        )
        self.db.add(call)
        self.db.commit()
        self.db.refresh(call)

        job_id = enqueue_job("echoloop:test_temp_queue", {"call_id": str(call.id), "action": "test"})
        self.assertIsNotNone(job_id)

        # Process analysis job directly
        failure = process_analysis_job({"call_id": str(call.id)})
        self.assertIsNotNone(failure)
        self.assertEqual(failure.call_id, call.id)


if __name__ == "__main__":
    unittest.main()
