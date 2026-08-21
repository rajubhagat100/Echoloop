import pytest
from ai_core.app.main import run_pipeline
from ai_core.app.llm.mock import MockProvider
from ai_core.app.schemas.conversation import ConversationInput

def test_full_pipeline_mock(monkeypatch):
    # Mock get_provider to always return MockProvider
    from ai_core.app.llm.mock import MockProvider
    monkeypatch.setattr("ai_core.app.main.get_provider", lambda *args, **kwargs: MockProvider())

    input_data = {
        "call_id": "test_mock_1",
        "transcript": "Test transcript",
    }
    
    result = run_pipeline(input_data)
    
    assert result.status == "completed"
    assert result.call_id == "test_mock_1"
    assert result.failure_analysis is not None
    assert result.failure_analysis.failed is True
    assert result.root_cause_analysis is not None
    assert result.digital_twin is not None
    assert result.adversarial_scenario is not None
    assert result.error is None
    
def test_successful_conversation_mock(monkeypatch):
    from ai_core.app.llm.mock import MockProvider
    from ai_core.app.llm.base import GenerationResult, ProviderMetadata
    
    class SuccessMockProvider(MockProvider):
        def generate_structured(self, prompt, schema):
            if schema.__name__ == "FailureAnalysis":
                val = schema(
                    failed=False,
                    failure_type="UNKNOWN",
                    description="Success",
                    evidence=[],
                    confidence=1.0
                )
                meta = ProviderMetadata(model="mock-model", duration_ms=5, retry_count=0)
                return GenerationResult(value=val, metadata=meta)
            return super().generate_structured(prompt, schema)

    monkeypatch.setattr("ai_core.app.main.get_provider", lambda *args, **kwargs: SuccessMockProvider())

    input_data = {
        "call_id": "test_mock_2",
        "transcript": "All good here",
    }
    
    result = run_pipeline(input_data)
    
    assert result.status == "completed"
    assert result.failure_analysis is not None
    assert result.failure_analysis.failed is False
    assert result.root_cause_analysis is None  # Should not have run
    assert result.digital_twin is None         # Should not have run
    assert result.adversarial_scenario is None # Should not have run
