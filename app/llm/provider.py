import logging
from typing import Type, TypeVar, Any
from pydantic import BaseModel, ValidationError
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic.v1.error_wrappers import ValidationError as PydanticV1ValidationError

from .base import LLMProvider, LLMProviderError, GenerationResult, ProviderMetadata, TextGenerationResult
import time

T = TypeVar('T', bound=BaseModel)
logger = logging.getLogger(__name__)

class LangChainProvider(LLMProvider):
    def __init__(self, provider_name: str, model_name: str, api_key: str = None):
        self.provider_name = provider_name
        self.model_name = model_name
        self.llm: BaseChatModel = self._init_model(provider_name, model_name, api_key)

    def _init_model(self, provider_name: str, model_name: str, api_key: str) -> BaseChatModel:
        if provider_name.lower() == "openai":
            return ChatOpenAI(model=model_name, api_key=api_key, temperature=0.1)
        elif provider_name.lower() == "google":
            return ChatGoogleGenerativeAI(model=model_name, google_api_key=api_key, temperature=0.1)
        else:
            raise ValueError(f"Unsupported provider: {provider_name}")

    # Retry up to 3 times for validation or network errors
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    def generate_structured(self, prompt: str, schema: Type[T]) -> GenerationResult[T]:
        start = time.time()
        try:
            structured_llm = self.llm.with_structured_output(schema)
            result = structured_llm.invoke([HumanMessage(content=prompt)])
            if not isinstance(result, schema):
                raise ValueError("Structured output did not match expected schema.")
            duration = int((time.time() - start) * 1000)
            meta = ProviderMetadata(model=self.model_name, duration_ms=duration, retry_count=0) # simplified for LangChainProvider
            return GenerationResult(value=result, metadata=meta)
        except Exception as e:
            logger.warning(f"Error in generate_structured (will retry if attempts remain): {str(e)}")
            raise

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    def generate_text(self, prompt: str) -> TextGenerationResult:
        start = time.time()
        try:
            result = self.llm.invoke([HumanMessage(content=prompt)])
            duration = int((time.time() - start) * 1000)
            meta = ProviderMetadata(model=self.model_name, duration_ms=duration, retry_count=0)
            return TextGenerationResult(value=result.content, metadata=meta)
        except Exception as e:
            logger.warning(f"Error in generate_text (will retry if attempts remain): {str(e)}")
            raise

def get_provider(provider_name: str, model_name: str, api_key: str = None) -> LLMProvider:
    if provider_name.lower() == "mock":
        from .mock import MockProvider
        return MockProvider()
    elif provider_name.lower() == "groq":
        from .groq import GroqProvider
        return GroqProvider(model_name, api_key)
    return LangChainProvider(provider_name, model_name, api_key)
