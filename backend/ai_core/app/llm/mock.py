from typing import Type, TypeVar
from pydantic import BaseModel
from .base import LLMProvider, GenerationResult, ProviderMetadata, TextGenerationResult

T = TypeVar('T', bound=BaseModel)

class MockProvider(LLMProvider):
    """A deterministic mock provider for testing purposes."""
    
    def __init__(self, responses=None):
        self.responses = responses or {}
        self.call_count = 0

    def generate_structured(self, prompt: str, schema: Type[T]) -> GenerationResult[T]:
        self.call_count += 1
        schema_name = schema.__name__
        
        metadata = ProviderMetadata(model="mock-model", duration_ms=5, retry_count=0)
        
        # If specific mock response provided for this schema
        if schema_name in self.responses:
            if isinstance(self.responses[schema_name], Exception):
                raise self.responses[schema_name]
            return GenerationResult(value=schema(**self.responses[schema_name]), metadata=metadata)
            
        # Default mock implementations based on schema name
        if schema_name == "FailureAnalysis":
            return GenerationResult(value=schema(**{
                "failed": True,
                "failure_type": "ASR_ERROR",
                "description": "Mock failure",
                "evidence": ["mock evidence"],
                "confidence": 0.9
            }), metadata=metadata)
        elif schema_name == "RootCauseAnalysis":
            return GenerationResult(value=schema(**{
                "root_cause": "Mock root cause",
                "causal_chain": ["step 1", "step 2"],
                "contributing_factors": ["factor 1"],
                "confidence": 0.8
            }), metadata=metadata)
        elif schema_name == "DigitalTwin":
            return GenerationResult(value=schema(**{
                "persona": "Mock persona",
                "goal": "Mock goal",
                "intent": "Mock intent",
                "emotion": "Mock emotion",
                "language": "en",
                "speaking_style": "Mock style",
                "known_information": ["info 1"],
                "unknown_information": ["info 2"],
                "behaviors": ["behavior 1"],
                "environment": {"noise": "high"}
            }), metadata=metadata)
        elif schema_name == "AdversarialScenario":
            return GenerationResult(value=schema(**{
                "scenario_id": "mock_scenario_1",
                "objective": "Mock objective",
                "difficulty": "medium",
                "customer_behavior": ["mock behavior"],
                "environment": {"mock_env": True},
                "success_criteria": ["success 1"],
                "failure_conditions": ["failure 1"]
            }), metadata=metadata)
            
        raise ValueError(f"MockProvider doesn't have a default for schema {schema_name}")

    def generate_text(self, prompt: str) -> TextGenerationResult:
        self.call_count += 1
        metadata = ProviderMetadata(model="mock-model", duration_ms=5, retry_count=0)
        return TextGenerationResult(value="Mock text response", metadata=metadata)
