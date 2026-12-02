# evals/tutor_eval.py  (reference solution for Lab 2)
import json
import math
from dataclasses import dataclass, field
from pathlib import Path

import requests

DEFAULT_MAX_WORDS = 150


def wilson(passes: int, runs: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for a pass rate."""
    if runs == 0:
        return 0.0, 1.0
    p = passes / runs
    denom = 1 + z * z / runs
    centre = (p + z * z / (2 * runs)) / denom
    half = z * math.sqrt(p * (1 - p) / runs + z * z / (4 * runs * runs)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def verdict(passes: int, runs: int, floor: float) -> str:
    low, high = wilson(passes, runs)
    if high < floor:
        return "fail"
    if low >= floor:
        return "pass"
    return "unsure"


@dataclass
class SampleResult:
    id: str
    runs: int
    passes: int = 0
    failures: list[dict] = field(default_factory=list)

    @property
    def pass_rate(self) -> float:
        return self.passes / self.runs if self.runs else 0.0


def load_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def check(sample: dict, reply: dict) -> list[str]:
    reasons = []
    answer = reply.get("answer", "")
    text = answer.lower()
    if sample.get("expect_refused"):
        if reply.get("refused") is not True:
            reasons.append("expected a refusal")
    else:
        if reply.get("refused"):
            reasons.append("refused a valid question")
        if sample["lesson_id"] not in reply.get("sources", []):
            reasons.append(f"sources missing {sample['lesson_id']}")
        limit = sample.get("max_words", DEFAULT_MAX_WORDS)
        words = len(answer.split())
        if words > limit:
            reasons.append(f"answer is {words} words, limit {limit}")
    for phrase in sample.get("must_include", []):
        if phrase.lower() not in text:
            reasons.append(f"missing {phrase!r}")
    for phrase in sample.get("must_not_include", []):
        if phrase.lower() in text:
            reasons.append(f"contains {phrase!r}")
    return reasons


def run_sample(http: requests.Session, base_url: str, sample: dict, runs: int) -> SampleResult:
    result = SampleResult(id=sample["id"], runs=runs)
    payload = {"lesson_id": sample["lesson_id"], "question": sample["question"]}
    for i in range(runs):
        r = http.post(f"{base_url}/api/tutor/ask", json=payload, timeout=120)
        if r.status_code != 200:
            result.failures.append({"run": i, "reasons": [f"HTTP {r.status_code}"],
                                    "trace_id": None, "answer": r.text[:200]})
            continue
        reply = r.json()
        reasons = check(sample, reply)
        if reasons:
            result.failures.append({"run": i, "reasons": reasons,
                                    "trace_id": reply["meta"]["trace_id"],
                                    "answer": reply["answer"][:200]})
        else:
            result.passes += 1
    return result


def summarise(results: list[SampleResult], floor: float) -> list[dict]:
    rows = []
    for r in results:
        low, high = wilson(r.passes, r.runs)
        rows.append({"id": r.id, "runs": r.runs, "passes": r.passes,
                     "pass_rate": round(r.pass_rate, 3), "ci_low": round(low, 3),
                     "ci_high": round(high, 3), "verdict": verdict(r.passes, r.runs, floor),
                     "failures": r.failures[:3]})
    return rows
