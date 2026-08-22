from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.model_version import ModelVersion
from app.schemas.agent_version import AgentVersionResponse

router = APIRouter(tags=["Agent Versions"])

@router.get("/agent-versions", response_model=List[AgentVersionResponse])
def get_agent_versions(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    agents = db.query(ModelVersion).offset(skip).limit(limit).all()
    return agents
