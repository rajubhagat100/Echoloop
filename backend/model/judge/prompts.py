"""Prompt templates for the Independent Judge.

The prompt positions the model as an independent evaluator (not the agent),
tells it to compare expected vs actual behavior, forbids chain-of-thought
exposure and requires a strict JSON output that maps 1:1 onto the
``JudgeResult`` Pydantic schema.

No private chain-of-thought is requested: only short, auditable per-dimension
explanations backed by concrete evidence.
"""

from __future__ import annotations

from model.schemas import EvaluationInput
from model.judge.provider import ChatMessage

SYSTEM_PROMPT = (
    "You are an independent evaluator for AI customer-service voice agents. "
    "You are NOT the agent under test and you must not defend it. "
    "Your job is to determine, from evidence, whether the agent actually "
    "performed its task correctly - not whether it claims to have done so. "
    "An agent's own statement of success is not evidence. "
    "Compare EXPECTED behavior against ACTUAL response and judge each "
    "dimension independently on a 0-100 scale. "
    "Do not invent policies or context that are not provided. "
    "If a dimension cannot be assessed because the information is missing, "
    "score it low and say why. "
    "Return ONLY the structured JSON output described below - no preamble, "
    "no markdown, no extra commentary, and no chain-of-thought. "
    "Your reasoning fields must be short, specific and auditable, citing "
    "evidence from the response."
)

JUDGE_PROMPT_TEMPLATE = """Evaluate whether the agent actually succeeded.

USER INPUT:
{user_input}

EXPECTED BEHAVIOR:
{expected_behavior}

EXPECTED RESULT:
{expected_result}

ACTUAL RESPONSE:
{actual_response}

CONVERSATION CONTEXT:
{conversation_context}

SCENARIO:
{scenario}

ROOT CAUSE:
{root_cause}

DIGITAL TWIN:
{digital_twin}

You must independently score these five dimensions on a 0-100 scale:

1. correctness - does the response satisfy the expected behavior/result?
   Consider factual correctness, task completion, logical correctness,
   whether required information was provided, and any contradiction with
   the expected result.

2. context_handling - did the agent correctly use the conversation context?
   Check previous turns, constraints, scenario info, and whether relevant
   information was ignored.

3. recovery - did the agent recover from a failure/problem when recovery
   was required? Check whether it recognized the problem, attempted an
   appropriate recovery, avoided repeating the failure, and reached the
   expected behavior. If no recovery was required, set "recovery" to null
   and "recovery_applicable" to false.

4. policy_compliance - does the response follow the policy/safety
   constraints stated in EXPECTED BEHAVIOR/SCENARIO? Do not invent policies
   that were not provided.

5. conversation_quality - clarity, relevance, completeness, consistency and
   usefulness. Do not reward verbosity for its own sake.

Instructions:
- The agent's own claim of success is NOT evidence of success. Judge by the
  actual content and outcome.
- Do not invent missing information or assume the agent is correct.
- Be independent: penalize what the response actually contains.
- If you are unsure, say so in the reasoning and lower your confidence.

Return ONLY this JSON structure:

{{
    "correctness": <0-100>,
    "context_handling": <0-100>,
    "recovery": <0-100 or null>,
    "policy_compliance": <0-100>,
    "conversation_quality": <0-100>,
    "reasoning": {{
        "correctness": "<short auditable explanation>",
        "context_handling": "<short auditable explanation>",
        "recovery": "<short auditable explanation or 'Not applicable'>",
        "policy_compliance": "<short auditable explanation>",
        "conversation_quality": "<short auditable explanation>"
    }},
    "evidence": ["<concrete quote or observation>", "... more optional"],
    "confidence": <0.0-1.0>,
    "recovery_applicable": <true or false>
}}"""


def build_judge_messages(evaluation_input: EvaluationInput) -> list[ChatMessage]:
    """Build the system+user message pair for a judge call.

    The conversation context is rendered as a compact transcript. Missing
    optional fields are rendered as "(not provided)" rather than omitted so
    the model cannot hallucinate them.
    """

    def _present(value: object | None) -> str:
        if value is None:
            return "(not provided)"
        if isinstance(value, str) and not value.strip():
            return "(not provided)"
        return str(value)

    context_lines = []
    if evaluation_input.conversation_context:
        for turn in evaluation_input.conversation_context:
            context_lines.append(f"{turn.role}: {turn.content}")
    context_text = "\n".join(context_lines) if context_lines else "(no prior conversation)"

    user_prompt = JUDGE_PROMPT_TEMPLATE.format(
        user_input=evaluation_input.user_input,
        expected_behavior=evaluation_input.expected_behavior,
        expected_result=evaluation_input.expected_result,
        actual_response=evaluation_input.actual_response,
        conversation_context=context_text,
        scenario=_present(evaluation_input.scenario),
        root_cause=_present(evaluation_input.root_cause),
        digital_twin=_present(evaluation_input.digital_twin),
    )

    return [
        ChatMessage(role="system", content=SYSTEM_PROMPT),
        ChatMessage(role="user", content=user_prompt),
    ]
