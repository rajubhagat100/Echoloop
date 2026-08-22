# EchoLoop — Evaluation Layer

Owner: **Raiyan** (ML / Evaluation Intelligence)

This package is the ML / evaluation half of the EchoLoop hackathon project. It
evaluates voice-agent outputs independently of the agent that produced them:
scoring, confidence estimation, failure detection, handling-uncertainty,
regression evaluation and the 20-test evaluation harness.

It is deliberately **independent** of FastAPI, PostgreSQL and the frontend.
Those belong to Anurag and Raju; this package only exposes contracts they can
consume.

```
Agent Output
    │
    ▼
EvaluationInput
    │
    ▼
Independent Judge ──► Scoring ──► Confidence ──► Failure Detection ──► Handle Being Wrong ──► Regression ──► EvaluationResult
```

## Module status (in progress — developed one at a time)

| Module | Description | Status |
|--------|-------------|--------|
| 1 | Evaluation Foundation (schemas) | ✅ DONE |
| 2 | Independent Judge (JudgeModel / LLMJudge / MockJudge) | ✅ DONE |
| 3 | Deterministic Scoring Engine | ✅ DONE |
| 4 | Confidence Engine | ✅ DONE |
| 5 | Failure Detection | ✅ DONE |
| 6 | Handle Being Wrong | ✅ DONE |
| 7 | 20-Test Evaluation Harness | pending |
| 4 | Confidence Engine | pending |
| 5 | Failure Detection | pending |
| 6 | Handle Being Wrong | pending |
| 7 | 20-Test Evaluation Harness | pending |
| 8 | Model Version / Regression Evaluation | pending |
| 9 | Evaluation Service | pending |
| 10 | Ram/LangGraph Adapter | pending |
| 11 | Backend Contract (FastAPI-ready schemas) | pending |
| 12 | Final Pipeline + Report | pending |

## Layout

```
evaluation/
├── schemas/             # Pydantic contracts (Module 1)
│   ├── common.py        # FailureType, Severity, EvaluationStatus, ReviewStatus enums
│   ├── dimensions.py    # DIMENSIONS, DEFAULT_WEIGHTS, thresholds
│   ├── input.py         # ConversationTurn, EvaluationInput
│   ├── judge.py         # JudgeInput, JudgeResult
│   ├── scores.py        # ScoreResult
│   ├── confidence.py    # ConfidenceResult
│   ├── failure.py       # FailureResult
│   ├── regression.py    # VersionResult, RegressionResult
│   ├── harness.py       # TestCase, TestRunResult, TestRunSummary
│   ├── result.py        # EvaluationResult (master contract)
│   └── review.py        # HumanReviewCase
├── judge/               # Module 2 (DONE): base interface, LLMJudge, MockJudge, prompts, parser, errors, provider protocol
│   ├── base.py          # JudgeModel (ABC), provider-independent
│   ├── provider.py      # LLMProvider protocol + ChatMessage
│   ├── prompts.py       # strict independent-evaluator prompt, no CoT
│   ├── parser.py        # robust JSON extraction + Pydantic validation
│   ├── errors.py        # explicit error types (malformed/timeout/provider)
│   ├── llm_judge.py     # async, timeout, retry, configurable
│   └── mock_judge.py    # deterministic profiles + auto inference, no API key
├── scoring/             # Module 3 (DONE): deterministic, stateless, no LLM
│   ├── config.py        # ScoringConfig (weights, pass/category/severity thresholds, precision)
│   ├── validators.py    # score/weight/threshold validation (explicit errors)
│   ├── engine.py        # ScoringEngine: weighted overall + contributions + status/category/severity
│   └── errors.py        # InvalidWeightsError, InvalidScoresError, InvalidThresholdsError
├── failure_detection/   # Module 5 (DONE): deterministic, no LLM, interprets Judge output
│   ├── config.py        # FailureDetectionConfig (rule priority, thresholds, severities, actions)
│   ├── rules.py         # 11 individual detection rules -> RuleHit
│   ├── detector.py      # FailureDetector coordinator (primary + secondary failures)
│   ├── evidence.py      # keyword interpretation + evidence builders
│   └── severity.py      # per-type base severity + score-based escalation
├── confidence/          # Module 4 (DONE): reliability of the evaluation itself
│   ├── config.py        # ConfidenceConfig (weights, threshold, level bands)
│   ├── engine.py        # ConfidenceEngine: combine() + calculate()
│   ├── evidence.py      # calculate_evidence_quality (specificity-based)
│   ├── consistency.py   # calculate_score_consistency (coefficient of variation)
│   ├── context.py       # calculate_context_completeness (critical/optional fields)
│   ├── validators.py    # factor/weight validation
│   └── errors.py        # explicit error types
├── regression/          # Module 8 (pending)
├── review/              # Module 6 (DONE): evaluator self-checking / handle-being-wrong
│   ├── config.py        # HandleBeingWrongConfig (thresholds, trigger priority/decisions/priorities)
│   ├── triggers.py      # 10 trigger detectors -> ReviewTrigger
│   ├── priority.py      # review-priority resolution (max across triggers)
│   ├── re_evaluation.py # re-evaluation contract builders (no LLM call)
│   └── engine.py        # ReviewDecisionEngine -> ReviewDecision (ACCEPT/RE_EVALUATE/HUMAN_REVIEW/INSUFFICIENT_EVIDENCE/ESCALATE)
├── harness/             # Module 7 (pending)
├── adapters/            # Modules 10/11 (pending)
├── examples/            # Sample JSON payloads
├── tests/               # pytest suite
└── README.md
```

## Requirements

- Python 3.11+ (developed on 3.14)
- pydantic >= 2
- pytest

## Running the tests

From the repo root (`Hackathon/`):

```bash
python -m pytest evaluation/tests -v
```

Run only the schema tests:

```bash
python -m pytest evaluation/tests/test_schemas.py -v
```

## Manual verification

1. Validate every sample payload against its schema:

```bash
python -c "import json; from evaluation.schemas import EvaluationInput; EvaluationInput(**json.load(open('evaluation/examples/sample_evaluation_input.json', encoding='utf-8'))); print('input OK')"
```

2. Dump a schema's JSON schema to confirm the contract shape:

```bash
python -c "from evaluation.schemas import EvaluationResult; print(EvaluationResult.model_json_schema())"
```

3. Confirm enums serialize to stable strings and severity orders semantically:

```bash
python -c "from evaluation.schemas import Severity; print(Severity.LOW < Severity.MEDIUM < Severity.HIGH < Severity.CRITICAL)"
```

## Key contracts

- `EvaluationInput` — everything one evaluation needs (call_id, agent_version,
  user_input, expected_behavior, expected_result, actual_response,
  conversation_context, scenario, root_cause, digital_twin, metadata).
- `EvaluationResult` — the canonical output: evaluation_id, call_id,
  agent_version, dimension_scores, overall_score, status, confidence,
  failure_detected, failure_type, severity, human_review_required,
  human_review_reason, reasoning, recommendations, created_at, metadata.
- `JudgeResult` — judge output: five 0-100 dimension scores + per-dimension
  reasoning + evidence + 0-1 confidence.
- `ScoreResult` — deterministic weighted overall score + pass/fail +
  performance category + score-based severity + per-dimension contributions.
- `ConfidenceResult` — 0-1 evaluation confidence (NOT agent confidence) +
  level + threshold decision + factors + uncertainty reasons. Low confidence
  below the threshold flags the evaluation for human review.
- `FailureResult` — did the agent fail, what type (primary + secondary),
  failure severity, classification confidence, structured evidence, reason
  and recommended action.
- `ReviewDecision` — should we trust the evaluation or escalate because the
  evaluator may be wrong? ACCEPT / HUMAN_REVIEW / RE_EVALUATE /
  INSUFFICIENT_EVIDENCE / ESCALATE, with primary/secondary triggers,
  review priority, re-evaluation request and human review request.
- `FailureResult` — failure category + severity + evidence + recommended action.
- `RegressionResult` — baseline vs candidate comparison, deltas, new/resolved
  failures.
- `TestCase` / `TestRunResult` / `TestRunSummary` — harness contracts.
- `HumanReviewCase` — a case queued for a human reviewer.
