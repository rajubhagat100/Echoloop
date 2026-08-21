import pytest
from ai_core.app.main import run_pipeline
from ai_core.app.llm.mock import MockProvider

def test_error_handling_invalid_input():
    input_data = {
        # missing call_id and transcript
    }
    result = run_pipeline(input_data)
    assert result.status == "failed"
    assert "Input Validation Error" in result.error

def test_error_handling_provider_failure(monkeypatch):
    from ai_core.app.llm.mock import MockProvider
    
    class FailingMockProvider(MockProvider):
        def generate_structured(self, prompt, schema):
            raise Exception("API Timeout")

    monkeypatch.setattr("ai_core.app.main.get_provider", lambda *args, **kwargs: FailingMockProvider())

    input_data = {
        "call_id": "test_err_1",
        "transcript": "Test transcript",
    }
    
    result = run_pipeline(input_data)
    
    assert result.status == "failed"
    assert "FailureAnalysis Node Error: API Timeout" in result.error
