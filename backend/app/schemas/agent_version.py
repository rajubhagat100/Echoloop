from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict

class AgentVersionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    version: str
    created_at: datetime
