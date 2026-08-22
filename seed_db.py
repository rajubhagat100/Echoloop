import sys
import os
import uuid
import datetime

# Add backend to sys.path
sys.path.append(os.path.join(os.path.dirname(__file__), "backend"))

from app.database.connection import SessionLocal
from app.models.call import Call
from app.models.failure import Failure, RootCause, DigitalTwin
from app.models.test import Evaluation, TestCase, TestRun

db = SessionLocal()

try:
    print("Seeding Call...")
    c = Call(
        id=uuid.uuid4(),
        transcript="Agent: Hello. Customer: Bye.",
        audio_url="http://example.com/audio.wav",
        events=[{"type": "system", "message": "Call started"}],
        call_metadata={"customer": "Test User", "agent_version": "1.0", "issue": "Disconnect", "severity": "High"}
    )
    db.add(c)
    
    print("Seeding TestCase...")
    tc = TestCase(
        id=uuid.uuid4(),
        name="Disconnect Scenario",
        expected_result={"outcome": "Agent should say goodbye properly"}
    )
    db.add(tc)

    print("Seeding TestRun...")
    tr = TestRun(
        id=uuid.uuid4(),
        test_case_id=tc.id,
        status="completed",
        result={"score": 100, "details": "Perfect"}
    )
    db.add(tr)

    print("Seeding Failure...")
    f = Failure(
        id=uuid.uuid4(),
        call_id=c.id,
        failure_type="Logic",
        root_cause="Agent model ignored rule",
        confidence=0.95,
        status="Needs Review"
    )
    db.add(f)

    print("Seeding RootCause...")
    rc = RootCause(
        id=uuid.uuid4(),
        failure_id=f.id,
        description="Agent didn't say goodbye",
        details={
            "observed": "Agent didn't say goodbye",
            "reason": "Agent model ignored rule",
            "root_cause_verdict": "Model hallucination",
            "confidence_score": 0.95,
            "suggested_fix": "Update prompt",
            "evidence": []
        }
    )
    db.add(rc)

    print("Seeding DigitalTwin...")
    dt = DigitalTwin(
        id=uuid.uuid4(),
        failure_id=f.id,
        scenario={
            "original_state": {"emotion": "neutral"},
            "variations": [{"id": "var1", "name": "Angry", "description": "Customer is angry", "stateDiff": {"emotion": "angry"}}]
        }
    )
    db.add(dt)

    print("Seeding Evaluation...")
    ev = Evaluation(
        id=uuid.uuid4(),
        call_id=c.id,
        test_run_id=tr.id,
        score=40.0,
        confidence=0.9,
        failure_detected=True,
        human_review_required=True,
        reason="Needs Review",
        status="Needs Review"
    )
    db.add(ev)

    db.commit()
    print("Data seeded successfully!")
except Exception as e:
    db.rollback()
    print("Error seeding data:", e)
finally:
    db.close()
