import time
import logging
from typing import Type, TypeVar
from pydantic import BaseModel
import openai
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

from .base import LLMProvider, GenerationResult, ProviderMetadata, TextGenerationResult, LLMProviderError

T = TypeVar('T', bound=BaseModel)
logger = logging.getLogger(__name__)

class GroqProvider(LLMProvider):
    def __init__(self, model_name: str, api_key: str):
        self.model_name = model_name
        self.llm = ChatOpenAI(
            model=model_name,
            api_key=api_key,
            base_url="https://api.groq.com/openai/v1",
            max_retries=0  # We handle retries manually
        )

    def _execute_with_retry(self, operation, operation_name: str):
        max_attempts = 4 # initial + 3 retries
        attempt = 0
        start_time = time.time()
        
        while attempt < max_attempts:
            attempt += 1
            try:
                result = operation()
                duration_ms = int((time.time() - start_time) * 1000)
                metadata = ProviderMetadata(
                    model=self.model_name,
                    duration_ms=duration_ms,
                    retry_count=attempt - 1
                )
                return result, metadata
            except openai.AuthenticationError as e:
                logger.error(f"Authentication error in {operation_name}: {str(e)}")
                # Do not retry on auth errors
                raise LLMProviderError(f"Authentication Error: {str(e)}") from e
            except openai.RateLimitError as e:
                if attempt == max_attempts:
                    raise LLMProviderError(f"Rate Limit Error exhausted: {str(e)}") from e
                logger.warning(f"Rate limit hit in {operation_name}, retrying... Attempt {attempt}/{max_attempts}")
                # Exponential backoff or respect retry header if we were parsing it
                time.sleep(2 ** attempt)
            except (openai.APIConnectionError, openai.APITimeoutError) as e:
                if attempt == max_attempts:
                    raise LLMProviderError(f"Network Error exhausted: {str(e)}") from e
                logger.warning(f"Network error in {operation_name}, retrying... Attempt {attempt}/{max_attempts}")
                time.sleep(2 ** attempt)
            except Exception as e:
                if attempt == max_attempts:
                    raise LLMProviderError(f"Unexpected Error exhausted: {str(e)}") from e
                logger.warning(f"Error in {operation_name}: {str(e)}. Retrying... Attempt {attempt}/{max_attempts}")
                time.sleep(2 ** attempt)
                
        raise LLMProviderError(f"{operation_name} failed after {max_attempts} attempts.")

    def generate_structured(self, prompt: str, schema: Type[T]) -> GenerationResult[T]:
        def _op():
            # Groq supports native JSON Schema structured output
            structured_llm = self.llm.with_structured_output(schema, method="json_schema", strict=True)
            result = structured_llm.invoke([HumanMessage(content=prompt)])
            if not isinstance(result, schema):
                raise ValueError("Structured output did not match expected schema.")
            return result

        val, metadata = self._execute_with_retry(_op, "generate_structured")
        return GenerationResult(value=val, metadata=metadata)

    def generate_text(self, prompt: str) -> TextGenerationResult:
        def _op():
            result = self.llm.invoke([HumanMessage(content=prompt)])
            return result.content
            
        val, metadata = self._execute_with_retry(_op, "generate_text")
        return TextGenerationResult(value=val, metadata=metadata)
