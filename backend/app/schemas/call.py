from datetime import datetime
from typing import Any, Dict, List, Optional
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class CallCreate(BaseModel):
    transcript: Optional[str] = None
    audio_url: Optional[str] = None
    events: List[Any] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class CallResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: UUID
    transcript: Optional[str] = None
    audio_url: Optional[str] = None
    events: Optional[List[Any]] = Field(default_factory=list)
    metadata: Optional[Dict[str, Any]] = Field(default_factory=dict, validation_alias="call_metadata")
    created_at: datetime
