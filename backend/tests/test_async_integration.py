import unittest
from unittest.mock import patch, MagicMock
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.database.connection import SessionLocal
from app.models.call import Call
from app.models.failure import Failure, RootCause, DigitalTwin
from app.workers.worker import process_analysis_job
from ai_core.app.schemas.result import EchoLoopResult, PipelineMetadata
from ai_core.app.schemas.failure import FailureAnalysis, FailureCategory
from ai_core.app.schemas.root_cause import RootCauseAnalysis
from ai_core.app.schemas.digital_twin import DigitalTwin as CoreDigitalTwin
from ai_core.app.schemas.scenario import AdversarialScenario


class TestAsyncIntegration(unittest.TestCase):
    def setUp(self):
        self.db = SessionLocal()
        self.client = TestClient(app)

    def tearDown(self):
        self.db.close()

    def test_ai_core_import(self):
        """Test A: AI Core import"""
        from ai_core.app.main import run_pipeline
        self.assertIsNotNone(run_pipeline)

    @patch("model.adapters.groq_provider.ChatOpenAI.ainvoke")
    @patch("app.workers.worker.run_pipeline")
    def test_worker_processing_success(self, mock_run_pipeline, mock_ainvoke):
        """Test B, D, E: Backend worker integration and successful DB persistence"""
        # Mock LLMJudge successful output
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

        # Create a real call in DB
        call = Call(
            transcript="Agent: Hello. Customer: This is a test. Agent: Okay.",
            audio_url="https://test.com/audio.mp3",
            events=[],
            call_metadata={}
        )
        self.db.add(call)
        self.db.commit()
        self.db.refresh(call)

        # Mock the AI core response
        mock_result = EchoLoopResult(
            status="completed",
            call_id=str(call.id),
            failure_analysis=FailureAnalysis(
                failed=True,
                failure_type=FailureCategory.ASR_ERROR,
                description="Failed to recognize audio",
                evidence=["noise"],
                confidence=0.92
            ),
            root_cause_analysis=RootCauseAnalysis(
                root_cause="Heavy background noise",
                causal_chain=["noise"],
                contributing_factors=["mic"],
                confidence=0.9
            ),
            digital_twin=CoreDigitalTwin(
                persona="Test Persona",
                goal="Test Goal",
                intent="Test Intent",
                emotion="Neutral",
                language="English",
                speaking_style="Normal",
                known_information=["info"],
                unknown_information=["unknown"],
                behaviors=["behavior"],
                environment={"simulated_noise_db": 20.0, "interruption_point_ms": 1000}
            ),
            pipeline_metadata=PipelineMetadata(
                model="test-model",
                duration_ms=100,
                retry_count=0
            ),
            error=None
        )
        mock_run_pipeline.return_value = mock_result

        # Run worker processing behavior
        failure = process_analysis_job({"call_id": str(call.id)})
        
        # Verify worker invokes ai_core.app.main.run_pipeline
        mock_run_pipeline.assert_called_once()
        
        # Verify database persistence after successful result
        self.assertIsNotNone(failure)
        self.assertEqual(failure.status, "completed")
        self.assertEqual(failure.failure_type, "ASR_ERROR")
        self.assertEqual(failure.confidence, 0.92)

        root_cause = self.db.query(RootCause).filter(RootCause.failure_id == failure.id).first()
        self.assertIsNotNone(root_cause)
        self.assertEqual(root_cause.description, "Heavy background noise")

        digital_twin = self.db.query(DigitalTwin).filter(DigitalTwin.failure_id == failure.id).first()
        self.assertIsNotNone(digital_twin)
        self.assertEqual(digital_twin.scenario.get("environment", {}).get("simulated_noise_db"), 20.0)

    @patch("app.workers.worker.run_pipeline")
    def test_worker_processing_failure(self, mock_run_pipeline):
        """Test F: Failure handling when AI Core returns status='failed'"""
        call = Call(
            transcript="Agent: Hello. Customer: This is a test. Agent: Okay.",
            audio_url="https://test.com/audio.mp3",
        )
        self.db.add(call)
        self.db.commit()
        self.db.refresh(call)

        mock_result = EchoLoopResult(
            status="failed",
            call_id=str(call.id),
            pipeline_metadata=PipelineMetadata(
                model="test-model",
                duration_ms=10,
                retry_count=0
            ),
            error="API limit reached"
        )
        mock_run_pipeline.return_value = mock_result

        # process_analysis_job raises an exception when run_pipeline fails, leading to needs_human_review
        failure = process_analysis_job({"call_id": str(call.id)}, retry_delay=0.01)
        
        self.assertIsNotNone(failure)
        self.assertEqual(failure.status, "needs_human_review")
        self.assertIn("Agent pipeline execution error", failure.root_cause)

    @patch("model.adapters.groq_provider.ChatOpenAI.ainvoke")
    @patch("app.api.analysis.enqueue_job")
    @patch("app.workers.worker.dequeue_job")
    @patch("app.workers.worker.run_pipeline")
    def test_true_async_integration(self, mock_run_pipeline, mock_dequeue, mock_enqueue, mock_ainvoke):
        """Test 10 & C: True async integration test for POST /analyze -> Redis -> Worker -> Mock AI Core -> DB"""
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

        # Create a call
        call = Call(transcript="Hello world")
        self.db.add(call)
        self.db.commit()
        self.db.refresh(call)

        # 1. API Request
        mock_enqueue.return_value = str(uuid4())
        response = self.client.post("/analyze", json={"call_id": str(call.id)})
        self.assertEqual(response.status_code, 200)
        
        # Verify it was enqueued
        mock_enqueue.assert_called_once()
        args, kwargs = mock_enqueue.call_args
        queue_name = args[0]
        job_payload = args[1]
        self.assertEqual(queue_name, "echoloop:analysis_queue")
        self.assertEqual(job_payload["call_id"], str(call.id))

        # 2. Worker Simulation
        # Instead of actually running a background process, we simulate the loop popping the job
        mock_dequeue.return_value = {"job_id": "test-job", **job_payload}
        
        # Mock the AI Core output
        mock_run_pipeline.return_value = EchoLoopResult(
            status="completed",
            call_id=str(call.id),
            failure_analysis=FailureAnalysis(
                failed=True,
                failure_type=FailureCategory.ASR_ERROR,
                description="ASR failed",
                evidence=[],
                confidence=0.88
            ),
            pipeline_metadata=PipelineMetadata(model="test", duration_ms=10, retry_count=0),
            error=None
        )

        # Run process_analysis_job explicitly (which the worker loop would do)
        failure = process_analysis_job(job_payload)

        # Verify AI Core was called and DB updated
        mock_run_pipeline.assert_called_once()
        self.assertIsNotNone(failure)
        self.assertEqual(failure.status, "completed")
        self.assertEqual(failure.failure_type, "ASR_ERROR")

if __name__ == "__main__":
    unittest.main()
