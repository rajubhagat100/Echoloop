"""EchoLoop evaluation layer public schema surface.

Modules import from here instead of individual schema files so the
internal layout can change without breaking consumers.
"""

from __future__ import annotations

from .common import (
    ConfidenceLevel,
    EvaluationStatus,
    FailureType,
    PerformanceCategory,
    ReviewDecisionType,
    ReviewPriority,
    ReviewStatus,
    ReviewTrigger,
    Severity,
)
from .confidence import ConfidenceResult
from .dimensions import (
    DEFAULT_CONFIDENCE_THRESHOLD,
    DEFAULT_PASS_THRESHOLD,
    DEFAULT_WEIGHTS,
    DIMENSIONS,
)
from .failure import FailureEvidence, FailureResult, FailureSeverity
from .harness import (
    EvaluationTestCase,
    EvaluationTestResult,
    TestError,
    TestMismatch,
    TestRunResult,
)
from .input import ConversationTurn, EvaluationInput
from .judge import JudgeInput, JudgeResult
from .regression import (
    AgentVersion,
    DimensionChange,
    DimensionChangeStatus,
    FailureTypeChange,
    MetricComparison,
    RegressionDecision,
    RegressionReport,
    RegressionResult,
    RegressionType,
    TestChangeStatus,
    TestComparison,
    VersionResult,
)
from .langgraph import LangGraphExecutionInput, LangGraphEvaluationOutput
from .result import EvaluationError, EvaluationResult
from .review import (
    HumanReviewCase,
    HumanReviewRequest,
    OriginalEvaluation,
    ReEvaluationRequest,
    ReviewDecision,
)
from .scores import DimensionContribution, ScoreResult

__all__ = [
    "AgentVersion",
    "DEFAULT_CONFIDENCE_THRESHOLD",
    "DEFAULT_PASS_THRESHOLD",
    "DEFAULT_WEIGHTS",
    "DIMENSIONS",
    "ConfidenceLevel",
    "ConfidenceResult",
    "ConversationTurn",
    "DimensionChange",
    "DimensionChangeStatus",
    "DimensionContribution",
    "EvaluationInput",
    "EvaluationError",
    "EvaluationResult",
    "EvaluationStatus",
    "EvaluationTestCase",
    "EvaluationTestResult",
    "FailureEvidence",
    "FailureResult",
    "FailureSeverity",
    "FailureTypeChange",
    "FailureType",
    "HumanReviewCase",
    "HumanReviewRequest",
    "JudgeInput",
    "JudgeResult",
    "MetricComparison",
    "OriginalEvaluation",
    "PerformanceCategory",
    "ReEvaluationRequest",
    "RegressionDecision",
    "RegressionReport",
    "RegressionResult",
    "RegressionType",
    "ReviewDecision",
    "ReviewDecisionType",
    "ReviewPriority",
    "ReviewStatus",
    "ReviewTrigger",
    "ScoreResult",
    "Severity",
    "TestChangeStatus",
    "TestComparison",
    "TestError",
    "TestMismatch",
    "TestRunResult",
    "VersionResult",
    "LangGraphExecutionInput",
    "LangGraphEvaluationOutput",
]
