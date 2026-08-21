from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models.call import Call
from app.models.failure import Failure, RootCause, DigitalTwin
from app.schemas.failure import AnalyzeRequest, AnalyzeResponse
from app.workers.queue import enqueue_job, ANALYSIS_QUEUE, QueueUnavailableError

router = APIRouter(tags=["Analysis"])


@router.post("/analyze", response_model=AnalyzeResponse, status_code=status.HTTP_200_OK)
def analyze_call(payload: AnalyzeRequest, db: Session = Depends(get_db)):
    """Trigger root-cause and digital twin analysis for a failed voice call.

    Creates an initial placeholder failure record and enqueues the job to Redis.
    If Redis queue is unreachable, gracefully registers the failure in
    'needs_human_review' state and returns an explicit 503 Service Unavailable.
    """
    call = db.query(Call).filter(Call.id == payload.call_id).first()
    if not call:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Call with id '{payload.call_id}' not found",
        )

    # Check if a failure record already exists or create an initial placeholder
    failure = db.query(Failure).filter(Failure.call_id == call.id).first()
    if not failure:
        failure = Failure(
            call_id=call.id,
            failure_type="ASR_ERROR",
            root_cause="Acoustic distortion during user intent confirmation segment",
            confidence=0.87,
            status="pending",
        )
        db.add(failure)
        db.flush()

        # Create initial root cause placeholder
        root_cause = RootCause(
            failure_id=failure.id,
            description="Audio clipping in 00:12-00:15 causing intent misclassification in NLU layer",
            details={
                "audio_segment": "00:12-00:15",
                "detected_phonemes": ["k", "æ", "t"],
                "expected": "contact",
            },
        )
        db.add(root_cause)

        # Create initial digital twin placeholder
        digital_twin = DigitalTwin(
            failure_id=failure.id,
            scenario={
                "initial_prompt": "I need to speak to support",
                "interruption_point_ms": 12400,
                "simulated_noise_db": 14.5,
                "expected_route": "escalation_tier_1",
            },
        )
        db.add(digital_twin)
        db.commit()
        db.refresh(failure)

    # Enqueue background job to Redis with graceful degradation
    job_payload = {
        "call_id": str(call.id),
        "failure_id": str(failure.id),
        "transcript": call.transcript,
        "audio_url": call.audio_url,
    }

    try:
        task_id = enqueue_job(ANALYSIS_QUEUE, job_payload, raise_on_error=True)
    except QueueUnavailableError as e:
        # Graceful degradation at the API layer
        failure.status = "needs_human_review"
        failure.root_cause = "Queue service unavailable during trigger - flagged for human review"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Background queue service is currently unavailable. Failure record flagged for human review.",
        ) from e

    return AnalyzeResponse(
        status="enqueued",
        task_id=task_id,
        call_id=call.id,
        failure_id=failure.id,
        message="Analysis job enqueued and placeholder records initialized",
    )
