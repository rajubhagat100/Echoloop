from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.call import Call
from app.schemas.call import CallCreate, CallResponse

router = APIRouter(tags=["Calls"])


@router.post("/calls", response_model=CallResponse, status_code=status.HTTP_201_CREATED)
def create_call(call_in: CallCreate, db: Session = Depends(get_db)):
    """Create a new voice-agent call record."""
    call = Call(
        transcript=call_in.transcript,
        audio_url=call_in.audio_url,
        events=call_in.events,
        call_metadata=call_in.metadata,
    )
    db.add(call)
    db.commit()
    db.refresh(call)
    return call


@router.get("/calls/{id}", response_model=CallResponse)
def get_call(id: UUID, db: Session = Depends(get_db)):
    """Retrieve a call record by its UUID."""
    call = db.query(Call).filter(Call.id == id).first()
    if not call:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Call with id '{id}' not found",
        )
    return call
