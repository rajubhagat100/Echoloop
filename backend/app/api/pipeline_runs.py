from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.test import TestRun
from app.schemas.test import TestRunResponse

router = APIRouter(tags=["Pipeline Runs"])

@router.get("/pipeline-runs", response_model=List[TestRunResponse])
def get_pipeline_runs(skip: int = 0, limit: int = 50, db: Session = Depends(get_db)):
    """List all pipeline/test runs."""
    runs = db.query(TestRun).offset(skip).limit(limit).all()
    return runs
