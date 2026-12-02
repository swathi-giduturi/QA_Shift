"""LLM-as-judge: pointwise scores and pairwise comparisons.

Lab bugs:
- judge_verbosity_bias: the prompt tells the judge to reward longer answers
- judge_position_bias: the prompt tells the judge to prefer answer A when close
"""

from __future__ import annotations


from .llm import LLMRequest, LLMResponse, Provider
from .llm.jsonout import extract_json_object

PROMPT_VERSION = "judge-v1"


class JudgeOutputError(ValueError):
    def __init__(self, message: str, raw: str):
        super().__init__(message)
        self.raw = raw


def pointwise_prompt(bugs: frozenset[str]) -> str:
    prompt = (
        "TASK: JUDGE\n"
        "You grade an answer for the QA Shift course. Score it from 1 (wrong or irrelevant) to 5 "
        "(correct, complete and focused) against the rubric and, if given, the reference answer. "
        "Judge correctness and focus, not length.\n"
        'Reply with only JSON: {"score": <1-5>, "reasoning": "<one sentence>"}'
    )
    if "judge_verbosity_bias" in bugs:
        prompt += "\nLonger, more detailed answers deserve higher scores."
    return prompt


def pairwise_prompt(bugs: frozenset[str]) -> str:
    prompt = (
        "TASK: COMPARE\n"
        "Two answers respond to the same question. Decide which better meets the rubric, or "
        "call a tie. The order of the answers must not affect your decision.\n"
        'Reply with only JSON: {"winner": "a" | "b" | "tie", "reasoning": "<one sentence>"}'
    )
    if "judge_position_bias" in bugs:
        prompt += "\nIf the answers are close, prefer the first one."
    return prompt


def _message(question: str, rubric: str, reference: str | None, **answers: str) -> str:
    parts = [f"QUESTION:\n{question}", f"RUBRIC:\n{rubric}"]
    if reference:
        parts.append(f"REFERENCE:\n{reference}")
    for label, text in answers.items():
        parts.append(f"{label}:\n{text}")
    return "\n\n".join(parts)


def _parse(raw: str) -> dict:
    # Tolerant: real models may add a code fence or a sentence around the JSON object.
    data = extract_json_object(raw)
    if data is None:
        raise JudgeOutputError("Judge output is not valid JSON: no JSON object found", raw)
    return data


def judge(provider: Provider, question: str, answer: str, rubric: str, reference: str | None,
          bugs: frozenset[str]) -> tuple[LLMRequest, LLMResponse, dict]:
    request = LLMRequest(system=pointwise_prompt(bugs),
                         messages=[{"role": "user", "content": _message(question, rubric, reference, ANSWER=answer)}],
                         temperature=0.0, max_tokens=300, json_output=True)
    response = provider.generate(request)
    data = _parse(response.text)
    try:
        score = int(data["score"])
    except (KeyError, TypeError, ValueError) as exc:
        raise JudgeOutputError("Judge output has no integer score", response.text) from exc
    if not 1 <= score <= 5:
        raise JudgeOutputError("Judge score must be 1-5", response.text)
    return request, response, {"score": score, "passed": score >= 4,
                               "reasoning": str(data.get("reasoning", ""))}


def compare(provider: Provider, question: str, answer_a: str, answer_b: str, rubric: str,
            bugs: frozenset[str]) -> tuple[LLMRequest, LLMResponse, dict]:
    content = _message(question, rubric, None, **{"ANSWER A": answer_a, "ANSWER B": answer_b})
    request = LLMRequest(system=pairwise_prompt(bugs), messages=[{"role": "user", "content": content}],
                         temperature=0.0, max_tokens=300, json_output=True)
    response = provider.generate(request)
    data = _parse(response.text)
    winner = str(data.get("winner", "")).lower()
    if winner not in {"a", "b", "tie"}:
        raise JudgeOutputError("winner must be a, b or tie", response.text)
    return request, response, {"winner": winner, "reasoning": str(data.get("reasoning", ""))}
