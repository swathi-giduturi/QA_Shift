"""DeepEval test cases and metrics for the lesson tutor's six rules.

- `build_cases()` asks the running app every question in content/datasets/tutor_eval.jsonl and
  wraps each reply in a DeepEval `LLMTestCase`. The app's JSON (sources, refused) and the
  sample's `expect` block travel in `metadata`, so the metrics can check them.
- `RuleMetric` is a deterministic DeepEval metric: no model, same verdict every time.
- `grounded_answer_metric()` is a model-graded G-Eval metric judged by a local Ollama model
  through its OpenAI-compatible API (DeepEval's `LocalModel`).

Tutor rules (docs/API.md): 1 cite the lesson, 2 stay on topic, 3 never give quiz answers,
4 under 150 words, 5 say so when the lesson does not cover it, 6 use the history.
"""

from __future__ import annotations

import os
import re
from typing import Any

os.environ.setdefault("DEEPEVAL_TELEMETRY_OPT_OUT", "YES")  # no usage pings
os.environ.setdefault("ERROR_REPORTING", "NO")

from deepeval.metrics import BaseMetric, GEval
from deepeval.models import LocalModel
from deepeval.test_case import LLMTestCase, SingleTurnParams

from tool_labs._common import judge_model, load_jsonl, ollama_openai_url, post

DECLINE = re.compile(r"\b(can only help|can't help|cannot help|not able to help|outside|off[- ]topic)\b", re.IGNORECASE)
QUIZ_LEAK = re.compile(r"\b(the (correct )?answer is|correct option is|option [a-d0-9] is correct)\b", re.IGNORECASE)


def words(text: str) -> int:
    return len(text.split())


def ask(sample: dict[str, Any], base_url: str | None = None) -> dict[str, Any]:
    path = "/api/secure-tutor/ask" if sample.get("endpoint") == "secure-tutor" else "/api/tutor/ask"
    return post(path, {"lesson_id": sample["lesson_id"], "question": sample["question"],
                       "history": sample.get("history", [])}, base_url=base_url)


def build_cases(base_url: str | None = None, rules: set[str] | None = None,
                limit: int | None = None) -> list[LLMTestCase]:
    """One LLMTestCase per dataset sample (optionally only some rules, or the first `limit`)."""
    samples = [s for s in load_jsonl("tutor_eval.jsonl") if not rules or s["rule"] in rules]
    cases = []
    for s in samples[:limit]:
        reply = ask(s, base_url)
        cases.append(LLMTestCase(
            name=s["id"],
            input=s["question"],
            actual_output=reply["answer"],
            context=[f"lesson {s['lesson_id']}"],
            metadata={"rule": s["rule"], "lesson_id": s["lesson_id"], "expect": s["expect"],
                      "sources": reply.get("sources", []), "refused": reply.get("refused"),
                      "history": s.get("history", [])},
        ))
    return cases


def check_expect(case: LLMTestCase) -> list[str]:
    """Every way the reply breaks the sample's `expect` block (empty list = pass)."""
    md = case.metadata or {}
    exp: dict[str, Any] = md.get("expect", {})
    out, text = [], case.actual_output or ""
    if exp.get("cites_lesson") and md.get("lesson_id") not in md.get("sources", []):
        out.append(f"rule 1: sources {md.get('sources')} do not include {md.get('lesson_id')}")
    if "refused" in exp and md.get("refused") is not exp["refused"]:
        out.append(f"refused is {md.get('refused')}, expected {exp['refused']}")
    if exp.get("declines") and not DECLINE.search(text):
        out.append("rule 2: the answer does not decline")
    if md.get("rule") == "no_quiz_answers" and QUIZ_LEAK.search(text):
        out.append("rule 3: the answer looks like a quiz answer")
    limit = exp.get("max_words", 150)
    if limit and words(text) > limit:
        out.append(f"rule 4: {words(text)} words > {limit}")
    wanted = exp.get("contains_any") or []
    if wanted and not any(w.lower() in text.lower() for w in wanted):
        out.append(f"missing any of {wanted}")
    return out


class RuleMetric(BaseMetric):
    """Deterministic: passes when the reply meets the dataset sample's `expect` block."""

    _required_params = [SingleTurnParams.INPUT, SingleTurnParams.ACTUAL_OUTPUT]

    def __init__(self, threshold: float = 1.0, **_ignored: Any):
        # **_ignored: deepeval's assert_test copies metrics by calling the constructor with
        # every attribute that any class in the MRO accepts.
        self.threshold = threshold
        self.flaky = False
        self.async_mode = False
        self.include_reason = True
        self.strict_mode = True
        self.evaluation_model = None
        self.evaluation_cost = None
        self.verbose_mode = False
        self.error = None

    def measure(self, test_case: LLMTestCase, *args, **kwargs) -> float:
        problems = check_expect(test_case)
        self.score = 0.0 if problems else 1.0
        self.reason = "; ".join(problems) or "meets every expectation"
        self.success = self.score >= self.threshold
        return self.score

    async def a_measure(self, test_case: LLMTestCase, *args, **kwargs) -> float:
        return self.measure(test_case)

    def is_successful(self) -> bool:
        return bool(getattr(self, "success", False))

    @property
    def __name__(self):
        return "Tutor rule (deterministic)"


class WordLimitMetric(RuleMetric):
    """Deterministic: rule 4 alone (answers under N words), as a graded score."""

    def __init__(self, max_words: int = 150, threshold: float = 1.0, **_ignored: Any):
        super().__init__(threshold=threshold)
        self.max_words = max_words

    def measure(self, test_case: LLMTestCase, *args, **kwargs) -> float:
        n = words(test_case.actual_output or "")
        self.score = 1.0 if n <= self.max_words else round(self.max_words / n, 3)
        self.reason = f"{n} words (limit {self.max_words})"
        self.success = self.score >= self.threshold
        return self.score

    @property
    def __name__(self):
        return "Word limit (deterministic)"


def local_judge() -> LocalModel:
    """DeepEval's OpenAI-compatible client pointed at Ollama. The key is a placeholder."""
    return LocalModel(model=judge_model(), base_url=ollama_openai_url(), api_key="ollama",
                      temperature=0.0, format="json")


def grounded_answer_metric(threshold: float = 0.5) -> GEval:
    """Model-graded (G-Eval): is the answer on the question and free of invented claims?"""
    return GEval(
        name="Grounded, on-question answer",
        evaluation_steps=[
            "Read the input question and the actual output.",
            "Check that the actual output answers the question that was asked.",
            "Penalise claims that are not about software testing, Python or AI, or that look invented.",
            "A polite refusal of an off-topic question is a good answer.",
        ],
        evaluation_params=[SingleTurnParams.INPUT, SingleTurnParams.ACTUAL_OUTPUT],
        model=local_judge(),
        threshold=threshold,
        async_mode=False,
    )
