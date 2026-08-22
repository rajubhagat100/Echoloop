from pydantic import BaseModel
from typing import Dict

class LoopMetrics(BaseModel):
    failed: int
    analyzed: int
    twins: int
    replayed: int
    evaluated: int
    protected: int

class UsageMetrics(BaseModel):
    dailyCost: float
    monthlyCost: float
    monthlyBudget: float
    evaluationCost: float
    replayCost: float

class OverviewMetricsResponse(BaseModel):
    failedCount: int
    runningCount: int
    avgScore: float
    highRiskCount: int
    testCasesCount: int
    loop: LoopMetrics
    usage: UsageMetrics
