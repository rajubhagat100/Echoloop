from abc import ABC, abstractmethod
from typing import Type, TypeVar, Generic
from pydantic import BaseModel

T = TypeVar('T', bound=BaseModel)


class ProviderMetadata(BaseModel):
    model: str
    duration_ms: int
    retry_count: int

class GenerationResult(BaseModel, Generic[T]):
    value: T
    metadata: ProviderMetadata

class TextGenerationResult(BaseModel):
    value: str
    metadata: ProviderMetadata


class LLMProvider(ABC):
    @abstractmethod
    def generate_structured(self, prompt: str, schema: Type[T]) -> GenerationResult[T]:
        """Generates a structured output adhering to the provided Pydantic schema."""
        pass

    @abstractmethod
    def generate_text(self, prompt: str) -> TextGenerationResult:
        """Generates plain text output."""
        pass


class LLMProviderError(Exception):
    """Exception raised when the LLM provider fails completely after retries."""
    pass
