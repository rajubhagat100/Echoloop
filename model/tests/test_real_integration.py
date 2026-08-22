import asyncio
import json
import pytest
from unittest.mock import patch, MagicMock

from model.adapters.groq_provider import GroqProvider
from model.judge.provider import ChatMessage
from model.judge.errors import JudgeProviderError, JudgeOutputError
from model.judge.llm_judge import LLMJudge
from model.service.factory import build_evaluation_service
from model.schemas.input import EvaluationInput

# Fake provider to test the LLMJudge and EvaluationService without hitting external APIs
class FakeLLMProvider:
    def __init__(self, response_text: str = None, error: Exception = None):
        self.response_text = response_text
        self.error = error
        self.calls = []

    async def complete(self, messages, *, model, temperature, max_tokens):
        self.calls.append({"messages": messages, "model": model})
        if self.error:
            raise self.error
        return self.response_text

@pytest.mark.anyio
async def test_groq_provider_adapter_contract():
    """Test that GroqProvider handles ChatMessages correctly (mocking the ainvoke method)"""
    provider = GroqProvider(api_key="fake-key")
    
    with patch("model.adapters.groq_provider.ChatOpenAI.ainvoke") as mock_ainvoke:
        mock_response = MagicMock()
        mock_response.content = "mocked groq response"
        mock_ainvoke.return_value = mock_response
        
        messages = [
            ChatMessage(role="system", content="sys"),
            ChatMessage(role="user", content="usr")
        ]
        
        res = await provider.complete(messages, model="llama-3", temperature=0.0, max_tokens=100)
        assert res == "mocked groq response"
        
        # Verify correct types passed to ainvoke
        call_args = mock_ainvoke.call_args[0][0]
        assert len(call_args) == 2
        assert call_args[0].type == "system"
        assert call_args[1].type == "human"

@pytest.mark.anyio
async def test_successful_llm_judge_invocation():
    """Test LLMJudge invocation using a fake provider."""
    # A valid JSON output that passes the parser
    fake_json = json.dumps({
        "correctness": 90.0,
        "context_handling": 90.0,
        "recovery": 90.0,
        "policy_compliance": 90.0,
        "conversation_quality": 90.0,
        "reasoning": {
            "correctness": "Good",
            "context_handling": "Good",
            "recovery": "Good",
            "policy_compliance": "Good",
            "conversation_quality": "Good"
        },
        "evidence": ["Some evidence"],
        "confidence": 0.95,
        "recovery_applicable": True
    })
    
    provider = FakeLLMProvider(response_text=fake_json)
    judge = LLMJudge(provider=provider, model="test-model")
    
    eval_input = EvaluationInput(
        call_id="call-123",
        agent_version="v1",
        user_input="hello",
        expected_behavior="be nice",
        expected_result="greet back",
        actual_response="hello there"
    )
    
    res = await judge.evaluate(eval_input)
    assert res.correctness == 90.0
    assert res.confidence == 0.95
    assert len(provider.calls) == 1

@pytest.mark.anyio
async def test_provider_failure_handling():
    """Test that provider failures raise the correct JudgeProviderError"""
    provider = FakeLLMProvider(error=JudgeProviderError("API Down"))
    judge = LLMJudge(provider=provider)
    
    eval_input = EvaluationInput(
        call_id="call-123",
        agent_version="v1",
        user_input="test",
        expected_behavior="test",
        expected_result="test",
        actual_response="test"
    )
    
    with pytest.raises(JudgeProviderError):
        await judge.evaluate(eval_input)

@pytest.mark.anyio
async def test_evaluation_service_with_real_provider_mode():
    """Test building EvaluationService with a mock provider but mock_mode=False"""
    fake_json = json.dumps({
        "correctness": 95.0,
        "context_handling": 95.0,
        "recovery": 95.0,
        "policy_compliance": 95.0,
        "conversation_quality": 95.0,
        "reasoning": {k: "ok" for k in ["correctness", "context_handling", "recovery", "policy_compliance", "conversation_quality"]},
        "evidence": [],
        "confidence": 0.9,
        "recovery_applicable": True
    })
    
    provider = FakeLLMProvider(response_text=fake_json)
    svc = build_evaluation_service(provider_adapter=provider, mock_mode=False)
    
    assert isinstance(svc._judge_model, LLMJudge)
    
    eval_input = EvaluationInput(
        call_id="call-1",
        agent_version="v1",
        user_input="test",
        expected_behavior="test",
        expected_result="test",
        actual_response="test"
    )
    
    res = await svc.evaluate(eval_input)
    assert res.overall_score == 95.0
    assert not res.failure_detected
