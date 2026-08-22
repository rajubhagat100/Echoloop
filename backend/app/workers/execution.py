import logging
import httpx
from typing import Protocol, Optional
from app.models.test import TestCase

logger = logging.getLogger("echoloop.execution")

class ConfigurationError(Exception):
    pass

class ExecutionError(Exception):
    pass

class TestExecutionAdapter(Protocol):
    async def execute_test_case(self, test_case: TestCase) -> str:
        """Executes a test case against a target agent and returns the actual string response."""
        ...

class HttpExecutionAdapter:
    def __init__(self, target_url: Optional[str] = None):
        self.target_url = target_url

    async def execute_test_case(self, test_case: TestCase) -> str:
        if not self.target_url:
            raise ConfigurationError("TARGET_AGENT_URL is not configured for test execution.")
        
        # Design for future voice/wav integration: we can use test_case metadata or check voices directory
        # For now, we send a text/JSON request to the target agent
        payload = {
            "test_case_id": str(test_case.id),
            "input_text": test_case.name,
            # Placeholder for future voice integration:
            # "audio_path": f"voices/generated/{test_case.id}.wav"
        }
        
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(self.target_url, json=payload)
                response.raise_for_status()
                data = response.json()
                return data.get("actual_response", "")
        except httpx.HTTPError as e:
            logger.error(f"HTTP error during target agent execution: {e}")
            raise ExecutionError(f"HTTP execution failed: {e}")
        except Exception as e:
            logger.error(f"Unexpected error during target agent execution: {e}")
            raise ExecutionError(f"Unexpected execution failure: {e}")

class VoiceExecutionAdapter:
    def __init__(self, target_url: Optional[str] = None):
        self.target_url = target_url

    async def execute_test_case(self, test_case: TestCase) -> str:
        if not self.target_url:
            raise ConfigurationError("TARGET_AGENT_URL is not configured for voice test execution.")
        
        audio_path = None
        # Attempt to find the audio file path in the digital twin scenario or test case name
        if hasattr(test_case, 'digital_twin') and test_case.digital_twin and hasattr(test_case.digital_twin, 'scenario'):
            audio_path = test_case.digital_twin.scenario.get('audio_path')
            
        # Fallback to generated if just an ID or name convention
        if not audio_path:
            import os
            potential_path = f"voices/generated/{test_case.id}.wav"
            if os.path.exists(potential_path):
                audio_path = potential_path

        if not audio_path:
            raise ExecutionError(f"No audio file path found for test case {test_case.id}")

        import os
        if not os.path.exists(audio_path):
            raise ExecutionError(f"Audio file not found at {audio_path}")
            
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                with open(audio_path, 'rb') as f:
                    files = {'audio': (os.path.basename(audio_path), f, 'audio/wav')}
                    data = {'test_case_id': str(test_case.id)}
                    response = await client.post(self.target_url, data=data, files=files)
                    response.raise_for_status()
                    
                    response_data = response.json()
                    return response_data.get("actual_response", "")
        except httpx.HTTPError as e:
            logger.error(f"HTTP error during voice target agent execution: {e}")
            raise ExecutionError(f"Voice HTTP execution failed: {e}")
        except Exception as e:
            logger.error(f"Unexpected error during voice target agent execution: {e}")
            raise ExecutionError(f"Unexpected voice execution failure: {e}")

def get_execution_adapter(target_url: Optional[str], test_case: TestCase) -> TestExecutionAdapter:
    audio_path = None
    if hasattr(test_case, 'digital_twin') and test_case.digital_twin and hasattr(test_case.digital_twin, 'scenario'):
        audio_path = test_case.digital_twin.scenario.get('audio_path')
        
    if not audio_path:
        import os
        potential_path = f"voices/generated/{test_case.id}.wav"
        if os.path.exists(potential_path):
            audio_path = potential_path

    if audio_path:
        return VoiceExecutionAdapter(target_url=target_url)
    return HttpExecutionAdapter(target_url=target_url)


