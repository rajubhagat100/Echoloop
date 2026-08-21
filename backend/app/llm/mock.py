from typing import Type, TypeVar
from pydantic import BaseModel
from .base import LLMProvider

T = TypeVar('T', bound=BaseModel)


class MockProvider(LLMProvider):
    """A deterministic mock provider for testing purposes."""

    def __init__(self, responses=None):
        self.responses = responses or {}
        self.call_count = 0

    def generate_structured(self, prompt: str, schema: Type[T]) -> T:
        self.call_count += 1
        schema_name = schema.__name__

        # If specific mock response provided for this schema
        if schema_name in self.responses:
            if isinstance(self.responses[schema_name], Exception):
                raise self.responses[schema_name]
            return schema(**self.responses[schema_name])

        # Default mock implementations based on schema name
        if schema_name == "FailureAnalysis":
            return schema(**{
                "failed": True,
                "failure_type": "ASR_ERROR",
                "description": "Acoustic distortion during user intent confirmation segment",
                "evidence": ["Audio clipping in 00:12-00:15"],
                "confidence": 0.87,
            })
        elif schema_name == "RootCauseAnalysis":
            return schema(**{
                "root_cause": "Audio clipping in 00:12-00:15 causing intent misclassification in NLU layer",
                "causal_chain": [
                    "Acoustic noise spike",
                    "ASR phoneme dropout",
                    "NLU intent classification failure",
                ],
                "contributing_factors": ["High ambient background noise"],
                "confidence": 0.85,
            })
        elif schema_name == "DigitalTwin":
            return schema(**{
                "persona": "Frustrated travel customer needing urgent booking adjustment",
                "goal": "Reschedule flight without additional penalty",
                "intent": "flight_reschedule",
                "emotion": "frustrated",
                "language": "en",
                "speaking_style": "fast, hurried, conversational interruptions",
                "known_information": ["booking_reference_number"],
                "unknown_information": ["alternative_flight_timings"],
                "behaviors": ["interrupts_agent_during_clarification"],
                "environment": {"noise_db": 14.5, "clipping": True},
            })
        elif schema_name == "AdversarialScenario":
            return schema(**{
                "scenario_id": "scenario_twin_001",
                "objective": "Test voice agent resilience against audio clipping and background noise during flight change request",
                "difficulty": "medium",
                "customer_behavior": ["speaks with background acoustic distortion", "interrupts at 12400ms"],
                "environment": {"simulated_noise_db": 14.5, "interruption_point_ms": 12400},
                "success_criteria": ["Agent correctly captures intent despite noise", "Agent preserves ticket context"],
                "failure_conditions": ["Intent classified as unknown", "Premature hangup"],
            })

        raise ValueError(f"MockProvider doesn't have a default for schema {schema_name}")

    def generate_text(self, prompt: str) -> str:
        self.call_count += 1
        return "Mock text response"
