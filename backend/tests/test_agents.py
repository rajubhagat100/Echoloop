import unittest
from unittest.mock import patch
from pydantic import ValidationError

from app.agents.pipeline import run_pipeline
from app.llm.mock import MockProvider
from app.schemas.conversation import ConversationInput
from app.schemas.failure import FailureAnalysis, FailureCategory


class TestAgentPipeline(unittest.TestCase):
    def test_full_pipeline_mock(self):
        input_data = {
            "call_id": "test_mock_1",
            "transcript": "Agent: Support. Customer: My booking is cancelled. Agent: Sorry, goodbye.",
        }
        result = run_pipeline(input_data, provider_override=MockProvider())
        self.assertEqual(result.status, "completed")
        self.assertEqual(result.call_id, "test_mock_1")
        self.assertIsNotNone(result.failure_analysis)
        self.assertTrue(result.failure_analysis.failed)
        self.assertIsNotNone(result.root_cause_analysis)
        self.assertIsNotNone(result.digital_twin)
        self.assertIsNotNone(result.adversarial_scenario)
        self.assertIsNone(result.error)

    def test_successful_conversation_mock(self):
        class SuccessMockProvider(MockProvider):
            def generate_structured(self, prompt, schema):
                if schema.__name__ == "FailureAnalysis":
                    return schema(
                        failed=False,
                        failure_type="UNKNOWN",
                        description="Success",
                        evidence=[],
                        confidence=1.0,
                    )
                return super().generate_structured(prompt, schema)

        input_data = {
            "call_id": "test_mock_2",
            "transcript": "Agent: How can I help? Customer: Just checking my balance. Agent: It is $50. Customer: Thanks.",
        }
        result = run_pipeline(input_data, provider_override=SuccessMockProvider())
        self.assertEqual(result.status, "completed")
        self.assertIsNotNone(result.failure_analysis)
        self.assertFalse(result.failure_analysis.failed)
        self.assertIsNone(result.root_cause_analysis)
        self.assertIsNone(result.digital_twin)
        self.assertIsNone(result.adversarial_scenario)

    def test_error_handling_invalid_input(self):
        input_data = {}
        result = run_pipeline(input_data)
        self.assertEqual(result.status, "failed")
        self.assertIn("Input Validation Error", result.error)

    def test_error_handling_provider_failure(self):
        class FailingMockProvider(MockProvider):
            def generate_structured(self, prompt, schema):
                raise Exception("API Timeout")

        input_data = {
            "call_id": "test_err_1",
            "transcript": "Test transcript",
        }
        result = run_pipeline(input_data, provider_override=FailingMockProvider())
        self.assertEqual(result.status, "failed")
        self.assertIn("FailureAnalysis Node Error: API Timeout", result.error)

    def test_agent_schemas(self):
        data = {"call_id": "123", "transcript": "Hello"}
        obj = ConversationInput(**data)
        self.assertEqual(obj.call_id, "123")
        self.assertEqual(obj.transcript, "Hello")

        with self.assertRaises(ValidationError):
            ConversationInput(call_id="123")

        fail_data = {
            "failed": True,
            "failure_type": "ASR_ERROR",
            "description": "desc",
            "evidence": ["ev"],
            "confidence": 0.9,
        }
        f_obj = FailureAnalysis(**fail_data)
        self.assertEqual(f_obj.failure_type, FailureCategory.ASR_ERROR)


if __name__ == "__main__":
    unittest.main()
