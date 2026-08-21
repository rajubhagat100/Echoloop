from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional


class ConversationInput(BaseModel):
    call_id: str
    transcript: str
    audio_url: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict)
    events: Optional[List[Dict[str, Any]]] = Field(default_factory=list)
    agent_version: Optional[str] = None
    expected_outcome: Optional[str] = None
    actual_outcome: Optional[str] = None
