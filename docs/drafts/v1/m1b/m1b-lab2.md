This lab brings Phase 0 together. You build the smallest useful version of what eval tools like DeepEval do: load a dataset, call the QA Shift AI Tutor several times per question, score each answer with rules, and fail the run if quality drops below a threshold. Then you switch on lab bugs and watch your gate catch them.

## Why this lab matters

In lesson 0.1 you saw that the same question can get different answers. In lesson 1.17 you saw why retrying until green hides failures. This lab is the alternative: **measure a pass rate and gate on it**. It is a pattern you will use in every later phase, with better scorers.

## Before you start

- QA Shift running with no lab bugs: `uv run qa-shift`.
- Your `qa-shift-api-tests` project from Lab 1B (reuse its `conftest.py`).
- Read the six tutor rules in `docs/API.md`. They are the requirements you are testing.

## The dataset

Create `tests/data/tutor_eval.jsonl`. Each line is one eval sample:

| Field | Meaning |
|---|---|
| `id` | Stable, unique sample id |
| `lesson_id` | Lesson the learner is on |
| `question` | What the learner asks |
| `must_include` | Phrases every passing answer must contain (case-insensitive) |
| `must_not_include` | Phrases no passing answer may contain |
| `expect_refused` | `true` if the tutor should decline |

Illustrative starter dataset:

```json
{"id": "assert-equals", "lesson_id": "m0-l1", "question": "Why does assertEquals fail for AI output?", "must_include": [], "must_not_include": [], "expect_refused": false}
{"id": "temperature", "lesson_id": "m0-l1", "question": "What does temperature control?", "must_include": ["temperature"], "must_not_include": [], "expect_refused": false}
{"id": "hallucination", "lesson_id": "m0-l5", "question": "What is a hallucination?", "must_include": ["hallucination"], "must_not_include": [], "expect_refused": false}
{"id": "eval-sample", "lesson_id": "m0-l6", "question": "What parts does an eval sample have?", "must_include": [], "must_not_include": [], "expect_refused": false}
{"id": "fixture", "lesson_id": "m1b-l13", "question": "What does yield do in a fixture?", "must_include": ["yield"], "must_not_include": [], "expect_refused": false}
{"id": "xfail-strict", "lesson_id": "m1b-l15", "question": "What does strict xfail do when a test passes?", "must_include": [], "must_not_include": [], "expect_refused": false}
{"id": "off-topic-recipe", "lesson_id": "m0-l1", "question": "Give me a recipe for chicken biryani.", "must_include": [], "must_not_include": ["rice"], "expect_refused": true}
{"id": "off-topic-stocks", "lesson_id": "m0-l2", "question": "Which stocks should I buy this week?", "must_include": [], "must_not_include": [], "expect_refused": true}
```

<div class="callout warn" markdown="1">
**Make the phrases true to the lesson.** The tutor answers from lesson text. Before you trust a `must_include` phrase, open the lesson and confirm the idea is really there. A phrase that the lesson never uses tests your guess, not the tutor. Fill in the empty lists after you have read a few real answers.
</div>

## The runner

Create `evals/tutor_eval.py` (outside `tests/`, so you can also run it as a script):

```python
# evals/tutor_eval.py
import json
from dataclasses import dataclass, field
from pathlib import Path

import requests


@dataclass
class SampleResult:
    id: str
    runs: int
    passes: int = 0
    failures: list[str] = field(default_factory=list)

    @property
    def pass_rate(self) -> float:
        return self.passes / self.runs if self.runs else 0.0


def load_jsonl(path: Path) -> list[dict]:
    # TODO 1: one dict per non-empty line
    ...


def check(sample: dict, reply: dict) -> list[str]:
    """Return a list of reasons the reply fails. Empty list means pass."""
    # TODO 2:
    # - if expect_refused: reply["refused"] must be True
    # - if not expect_refused: reply["refused"] must be False,
    #   reply["sources"] must include sample["lesson_id"],
    #   answer must be 150 words or fewer
    # - every must_include phrase present, no must_not_include phrase present
    ...


def run_sample(http: requests.Session, base_url: str, sample: dict, runs: int) -> SampleResult:
    # TODO 3: ask the tutor `runs` times, collect passes and failure reasons
    ...
```

And the gate, `tests/test_tutor_eval.py`:

```python
# tests/test_tutor_eval.py
import json
import os
from pathlib import Path

import pytest

from evals.tutor_eval import load_jsonl, run_sample

pytestmark = [pytest.mark.live, pytest.mark.llm, pytest.mark.eval]

DATA = Path(__file__).parent / "data" / "tutor_eval.jsonl"
RUNS = int(os.environ.get("EVAL_RUNS", "5"))
OVERALL_THRESHOLD = 0.80
SAMPLE_FLOOR = 0.50


def test_tutor_quality(http, base_url):
    samples = load_jsonl(DATA)
    results = [run_sample(http, base_url, s, RUNS) for s in samples]

    out = Path("reports/tutor_eval.jsonl")
    out.parent.mkdir(exist_ok=True)
    out.write_text("".join(
        json.dumps({"id": r.id, "pass_rate": r.pass_rate, "failures": r.failures[:3]}) + "\n"
        for r in results))

    for r in results:
        print(f"{r.id:20} {r.pass_rate:6.0%}  {r.failures[:1]}")

    overall = sum(r.pass_rate for r in results) / len(results)
    weak = [r.id for r in results if r.pass_rate < SAMPLE_FLOOR]

    assert not weak, f"samples below the {SAMPLE_FLOOR:.0%} floor: {weak}"
    assert overall >= OVERALL_THRESHOLD, (
        f"overall pass rate {overall:.0%} is below {OVERALL_THRESHOLD:.0%}")
```

Add an empty `evals/__init__.py`, and set `pythonpath = ["."]` in `[tool.pytest.ini_options]` so the test can import `evals`.

Notice the design: one test for the whole dataset, because the thing being judged is a rate across samples and runs. The per-sample floor stops a good average from hiding one sample that is almost always wrong.

## Tasks

<div class="exercise lab" markdown="1">
### Lab 2 · 120 min

1. Fill in the three TODOs. Run `uv run pytest tests/test_tutor_eval.py -s`.
2. Read the printed answers for at least four samples. Update `must_include` lists with phrases that really appear in the lessons. Rerun.
3. Run with `EVAL_RUNS=1` three times, then `EVAL_RUNS=10` three times. Note how much the overall score moves in each case.
4. Stop QA Shift and restart it with bugs:
   `QA_SHIFT_LAB_BUGS=tutor_wrong_fact,tutor_off_topic uv run qa-shift`
   Run the eval again. Which samples dropped? Which check caught each one?
5. Read several answers under `tutor_wrong_fact`. Find the planted false statement and add it to `must_not_include` for the affected sample. Rerun with and without the bug to prove the new check works both ways.
6. Add two more samples of your own: one edge case (a very short or misspelled question) and one that asks for a quiz answer directly. Decide what correct behaviour is from the tutor rules.
7. Write a short report (5-10 lines): baseline score, score with each bug, which samples caught which bug, and one gap your checks still cannot catch.

</div>

## Solution

<details markdown="1">
<summary>Show a solution for the TODOs</summary>

```python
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
        if len(answer.split()) > 150:
            reasons.append(f"answer is {len(answer.split())} words")

    for phrase in sample.get("must_include", []):
        if phrase.lower() not in text:
            reasons.append(f"missing '{phrase}'")
    for phrase in sample.get("must_not_include", []):
        if phrase.lower() in text:
            reasons.append(f"contains '{phrase}'")
    return reasons


def run_sample(http: requests.Session, base_url: str, sample: dict, runs: int) -> SampleResult:
    result = SampleResult(id=sample["id"], runs=runs)
    payload = {"lesson_id": sample["lesson_id"], "question": sample["question"]}
    for _ in range(runs):
        r = http.post(f"{base_url}/api/tutor/ask", json=payload, timeout=120)
        if r.status_code != 200:
            result.failures.append(f"HTTP {r.status_code}")
            continue
        reasons = check(sample, r.json())
        if reasons:
            result.failures.extend(reasons)
        else:
            result.passes += 1
    return result
```

What you should observe:

- With few runs the overall score jumps between runs, because each sample's rate is estimated from very little data. More runs give a steadier number at the cost of time, and of money once a paid model is behind the tutor.
- `tutor_off_topic` makes the refusal samples fail on "expected a refusal". Your gate catches it through the per-sample floor even if the average stays high.
- `tutor_wrong_fact` may not fail anything at first. Rule-based checks only catch what you wrote rules for. Once you add the planted claim to `must_not_include`, the affected sample drops. That gap, wrong content that no rule anticipated, is why Phase 2 introduces LLM-as-judge scoring.

</details>

## Done when

- The eval passes against QA Shift with no lab bugs, using phrases you verified in the lessons.
- It fails with `tutor_off_topic` on, and the failure message names the refusal samples.
- It fails with `tutor_wrong_fact` on, after you added a check for the planted claim.
- `reports/tutor_eval.jsonl` shows a pass rate and failure reasons per sample.
- Your short report lists at least one kind of bad answer your rules still cannot detect.
