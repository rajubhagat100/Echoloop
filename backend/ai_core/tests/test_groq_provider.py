import pytest
from unittest.mock import MagicMock, patch
from ai_core.app.llm.groq import GroqProvider
from ai_core.app.llm.base import LLMProviderError
from pydantic import BaseModel
import openai

class DummySchema(BaseModel):
    test_field: str

def test_groq_provider_initialization():
    provider = GroqProvider("openai/gpt-oss-120b", "dummy_key")
    assert provider.model_name == "openai/gpt-oss-120b"
    assert provider.llm.openai_api_base == "https://api.groq.com/openai/v1"

@patch("ai_core.app.llm.groq.ChatOpenAI.invoke")
def test_auth_error_no_retry(mock_invoke, monkeypatch):
    provider = GroqProvider("model", "dummy_key")
    
    mock_invoke.side_effect = openai.AuthenticationError(
        message="Auth Failed",
        response=MagicMock(),
        body=None
    )
    
    with pytest.raises(LLMProviderError) as exc_info:
        provider.generate_text("test")
        
    assert "Authentication Error" in str(exc_info.value)
    assert mock_invoke.call_count == 1

@patch("ai_core.app.llm.groq.ChatOpenAI.invoke")
def test_rate_limit_retry(mock_invoke, monkeypatch):
    provider = GroqProvider("model", "dummy_key")
    
    # Fail twice with RateLimit, then succeed
    mock_invoke.side_effect = [
        openai.RateLimitError(message="Rate limit", response=MagicMock(), body=None),
        openai.RateLimitError(message="Rate limit", response=MagicMock(), body=None),
        MagicMock(content="Success")
    ]
    
    # Mock time.sleep to avoid waiting during tests
    monkeypatch.setattr("time.sleep", lambda x: None)
    
    result = provider.generate_text("test")
    assert result.value == "Success"
    assert result.metadata.retry_count == 2
    assert mock_invoke.call_count == 3

@patch("ai_core.app.llm.groq.ChatOpenAI.with_structured_output")
def test_structured_metadata_propagation(mock_with_structured):
    provider = GroqProvider("model", "dummy_key")
    
    mock_structured_llm = MagicMock()
    mock_structured_llm.invoke.return_value = DummySchema(test_field="Success")
    mock_with_structured.return_value = mock_structured_llm
    
    result = provider.generate_structured("test", DummySchema)
    
    assert result.value.test_field == "Success"
    assert result.metadata.retry_count == 0
    assert result.metadata.model == "model"
