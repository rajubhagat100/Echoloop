from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from app.database.connection import get_db
from app.models.call import Call
from app.models.failure import Failure
from app.models.test import TestCase, TestRun, Evaluation
from app.schemas.overview import OverviewMetricsResponse, LoopMetrics, UsageMetrics

router = APIRouter(tags=["Overview"])

@router.get("/overview/metrics", response_model=OverviewMetricsResponse)
def get_overview_metrics(db: Session = Depends(get_db)):
    failures = db.query(Failure).all()
    failedCount = len(failures)
    
    test_runs = db.query(TestRun).all()
    runningCount = sum(1 for r in test_runs if r.status == "pending" or r.status == "running")
    
    evals = db.query(Evaluation).all()
    if evals:
        valid_evals = [e.score for e in evals if e.score is not None]
        avgScore = sum(valid_evals) / len(valid_evals) if valid_evals else 0.0
    else:
        avgScore = 0.0

    highRiskCount = sum(1 for f in failures if getattr(f, 'severity', 'Medium') == 'High' and f.status == 'Analyzed')
    testCasesCount = db.query(TestCase).count()

    analyzed = sum(1 for f in failures if f.status == 'completed' or f.status == 'analyzed')
    twins = sum(1 for f in failures if f.digital_twins)
    replayed = sum(1 for f in failures if f.status == 'needs_human_review' or f.status == 'accepted')
    evaluated = sum(1 for e in evals if e.status in ('completed', 'accepted', 'needs_human_review'))
    
    # Simple protected metric
    protected = db.query(TestCase).count()

    loop = LoopMetrics(
        failed=failedCount,
        analyzed=analyzed,
        twins=twins,
        replayed=replayed,
        evaluated=evaluated,
        protected=protected
    )

    usage = UsageMetrics(
        dailyCost=0.0,
        monthlyCost=0.0,
        monthlyBudget=1000.0,
        evaluationCost=0.0,
        replayCost=0.0
    )

    return OverviewMetricsResponse(
        failedCount=failedCount,
        runningCount=runningCount,
        avgScore=round(avgScore, 1),
        highRiskCount=highRiskCount,
        testCasesCount=testCasesCount,
        loop=loop,
        usage=usage
    )
