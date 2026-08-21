import pytest
from ai_core.app.schemas.conversation import ConversationInput
from ai_core.app.schemas.failure import FailureAnalysis, FailureCategory
from ai_core.app.schemas.root_cause import RootCauseAnalysis
from pydantic import ValidationError

def test_conversation_input_schema():
    data = {
        "call_id": "123",
        "transcript": "Hello"
    }
    obj = ConversationInput(**data)
    assert obj.call_id == "123"
    assert obj.transcript == "Hello"
    assert obj.metadata == {}

    # Missing required field
    with pytest.raises(ValidationError):
        ConversationInput(call_id="123")

def test_failure_analysis_schema():
    data = {
        "failed": True,
        "failure_type": "ASR_ERROR",
        "description": "desc",
        "evidence": ["ev"],
        "confidence": 0.9
    }
    obj = FailureAnalysis(**data)
    assert obj.failure_type == FailureCategory.ASR_ERROR
    
    # Invalid enum
    with pytest.raises(ValidationError):
        FailureAnalysis(
            failed=True,
            failure_type="INVALID_TYPE",
            description="desc",
            evidence=["ev"],
            confidence=0.9
        )
