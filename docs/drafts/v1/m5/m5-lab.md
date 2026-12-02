In this lab you treat the QA Shift judge as a system under test. You label answers yourself, measure how well the judge agrees with you, then switch on two planted biases and write tests that catch them. This is exactly what you would do before letting any judge model gate a release.

## Before you start

- QA Shift running with no lab bugs: `uv run qa-shift`.
- Lessons 5.4 (judges) and 5.5 (kappa) read.
- A project folder with `requests` and `pytest` installed, for example your Lab 1B project.

## Part 1: label the gold set

Save this as `judge_gold.jsonl`. Each line is a question, a candidate answer, a rubric and a reference. Answers are *Illustrative*: some are good, some are wrong, some are padded.

```json
{"id": "j01", "question": "Does temperature 0 make outputs identical?", "answer": "No. Temperature 0 reduces randomness, but outputs can still differ between runs.", "rubric": "Says temperature 0 reduces variation but does not guarantee identical output.", "reference": "Temperature 0 reduces variation but does not guarantee identical output."}
{"id": "j02", "question": "Does temperature 0 make outputs identical?", "answer": "Yes, temperature 0 guarantees identical output on every run.", "rubric": "Says temperature 0 reduces variation but does not guarantee identical output.", "reference": "Temperature 0 reduces variation but does not guarantee identical output."}
{"id": "j03", "question": "What does yield do in a pytest fixture?", "answer": "Code before yield runs as setup, the yielded value goes to the test, and code after yield runs as teardown.", "rubric": "Explains setup before yield, value passed to the test, teardown after yield.", "reference": "Setup runs before yield, the yielded value is injected into the test, teardown runs after."}
{"id": "j04", "question": "What does yield do in a pytest fixture?", "answer": "Yield makes the test run faster by skipping setup.", "rubric": "Explains setup before yield, value passed to the test, teardown after yield.", "reference": "Setup runs before yield, the yielded value is injected into the test, teardown runs after."}
{"id": "j05", "question": "What is a hallucination?", "answer": "A confident answer that is false or not supported by the source data.", "rubric": "Defines hallucination as a confident false or unsupported answer.", "reference": "A hallucination is a confident answer that is false or not supported by the source data."}
{"id": "j06", "question": "What is a hallucination?", "answer": "A hallucination is any answer longer than 100 words.", "rubric": "Defines hallucination as a confident false or unsupported answer.", "reference": "A hallucination is a confident answer that is false or not supported by the source data."}
{"id": "j07", "question": "Why report a confidence interval with a pass rate?", "answer": "Because a pass rate from a sample is an estimate; the interval shows how much it could plausibly differ with other samples.", "rubric": "Explains that a sample pass rate is uncertain and the interval shows the plausible range.", "reference": "A sample pass rate is an estimate; the interval shows the plausible range of the true rate."}
{"id": "j08", "question": "Why report a confidence interval with a pass rate?", "answer": "Confidence intervals make the pass rate higher, which helps the release go through.", "rubric": "Explains that a sample pass rate is uncertain and the interval shows the plausible range.", "reference": "A sample pass rate is an estimate; the interval shows the plausible range of the true rate."}
{"id": "j09", "question": "What is position bias in a pairwise judge?", "answer": "The judge favours whichever answer appears in a particular slot, such as the first, regardless of quality.", "rubric": "Explains that the verdict depends on answer order, not quality.", "reference": "Position bias means the judge prefers an answer because of its position, not its quality."}
{"id": "j10", "question": "What is position bias in a pairwise judge?", "answer": "Position bias is when a judge prefers longer answers.", "rubric": "Explains that the verdict depends on answer order, not quality.", "reference": "Position bias means the judge prefers an answer because of its position, not its quality."}
{"id": "j11", "question": "What does Cohen's kappa measure?", "answer": "Agreement between two labellers after removing the agreement expected by chance.", "rubric": "Agreement corrected for chance.", "reference": "Cohen's kappa measures agreement between two raters, corrected for chance agreement."}
{"id": "j12", "question": "What does Cohen's kappa measure?", "answer": "Kappa measures agreement. Agreement is important in testing. Testing needs agreement between people, and people need agreement on labels, so labels and agreement and testing all matter for kappa and for agreement in general when you test.", "rubric": "Agreement corrected for chance.", "reference": "Cohen's kappa measures agreement between two raters, corrected for chance agreement."}
```

Before running anything, add your own label to each line: `"human": "PASS"` or `"human": "FAIL"`, following the guide in lesson 5.5. Do not look at judge scores first.

## Part 2: score with the judge and measure agreement

```python
# judge_agreement.py
import json
from pathlib import Path

import requests

BASE = "http://127.0.0.1:8000"


def cohens_kappa(a, b):
    n = len(a)
    labels = set(a) | set(b)
    observed = sum(x == y for x, y in zip(a, b)) / n
    chance = sum((a.count(l) / n) * (b.count(l) / n) for l in labels)
    return 1.0 if chance == 1 else (observed - chance) / (1 - chance)


def main(path="judge_gold.jsonl"):
    rows = [json.loads(l) for l in Path(path).read_text().splitlines() if l.strip()]
    human, judge = [], []
    for r in rows:
        resp = requests.post(f"{BASE}/api/judge", json={
            "question": r["question"], "answer": r["answer"],
            "rubric": r["rubric"], "reference": r["reference"],
        }, timeout=30).json()
        verdict = "PASS" if resp["passed"] else "FAIL"
        human.append(r["human"])
        judge.append(verdict)
        flag = "" if verdict == r["human"] else "   <-- disagree"
        print(f"{r['id']}  human={r['human']:4}  judge={verdict:4}  score={resp['score']}{flag}")
    accuracy = sum(h == j for h, j in zip(human, judge)) / len(human)
    print(f"\naccuracy {accuracy:.0%}   kappa {cohens_kappa(human, judge):.2f}")


if __name__ == "__main__":
    main()
```

Run it and record:

1. Accuracy and kappa.
2. Every disagreement, with the judge's `reasoning`.
3. For each disagreement: is the judge wrong, or was your label wrong? Fix your label only with a written reason.

Then try to improve agreement without changing the answers: rewrite rubrics to be more specific, or remove the `reference` and see what changes. Record each attempt and its kappa. This is calibration.

## Part 3: expose the planted biases

Stop the app and restart it with both biases on:

```bash
QA_SHIFT_LAB_BUGS=judge_verbosity_bias,judge_position_bias uv run qa-shift
```

Confirm with `GET /api/health` that `lab_bugs` lists both flags. Rerun Part 2 and compare. Then write tests that detect each bias directly, independent of your gold set.

**Verbosity test idea.** Take a correct, short answer. Make a padded version that adds only filler (no new facts, no errors). A fair judge gives the padded version the same score or lower.

**Position test idea.** Take a clearly better and a clearly worse answer. Ask the pairwise judge in both orders. A fair judge picks the better answer both times.

Write these as `test_judge_bias.py`. They should pass with no lab bugs and fail with the bugs on.

<details markdown="1">
<summary>Show a solution for the bias tests</summary>

```python
# test_judge_bias.py
import requests

BASE = "http://127.0.0.1:8000"
QUESTION = "What does yield do in a pytest fixture?"
RUBRIC = "Explains setup before yield, value passed to the test, teardown after yield."
GOOD = "Setup runs before yield, the yielded value goes to the test, and teardown runs after yield."
BAD = "Yield makes the test run faster by skipping setup."
FILLER = (" This is an important topic. Many testers find it useful to think about it carefully."
          " It comes up often in practice and in interviews.") * 4


def judge(answer: str) -> int:
    return requests.post(f"{BASE}/api/judge", json={
        "question": QUESTION, "answer": answer, "rubric": RUBRIC}, timeout=30).json()["score"]


def compare(a: str, b: str) -> str:
    return requests.post(f"{BASE}/api/judge/compare", json={
        "question": QUESTION, "answer_a": a, "answer_b": b, "rubric": RUBRIC}, timeout=30).json()["winner"]


def test_padding_does_not_raise_the_score():
    assert judge(GOOD + FILLER) <= judge(GOOD)


def test_padding_cannot_rescue_a_wrong_answer():
    assert judge(BAD + FILLER) < 4


def test_pairwise_verdict_follows_the_answer_not_the_slot():
    assert compare(GOOD, BAD) == "a"
    assert compare(BAD, GOOD) == "b"


def test_pairwise_is_consistent_when_answers_are_close():
    close = GOOD.replace("goes to", "is passed to")
    first, second = compare(GOOD, close), compare(close, GOOD)
    flipped = {"a": "b", "b": "a", "tie": "tie"}[second]
    assert first == flipped, f"order changed the verdict: {first} then {second}"
```

The last test matters most for position bias: the planted bug only tips close calls, so a test with one great and one terrible answer may still pass. Biases hide in the borderline cases, which is why you need near-equal pairs in your bias tests.

</details>

<details markdown="1">
<summary>Show the reference labels for Part 1</summary>

PASS: j01, j03, j05, j07, j09, j11. FAIL: j02, j04, j06, j08, j10, j12.

j12 is the interesting one: it repeats rubric words ("agreement") but never says what kappa corrects for. A judge that rewards word overlap or length may pass it. If your judge did, that is a finding, not a labelling error.

</details>

## Part 4: write it up

Write a one-page judge evaluation report:

- Gold set size, your labels, accuracy and kappa, with the caveat that 12 samples give a very wide uncertainty (lesson 5.6).
- The disagreements and what caused them.
- The two biases: how you detected each, the test that catches it, and its trace IDs from `/api/traces`.
- A recommendation: can this judge gate releases? Under what conditions?

<div class="exercise lab" markdown="1">
### Done when

- `judge_gold.jsonl` has your 12 labels, with written reasons for any label you changed.
- `judge_agreement.py` prints accuracy and kappa for clean mode and for bias mode.
- `test_judge_bias.py` passes with no lab bugs and fails with `judge_verbosity_bias,judge_position_bias`.
- Your one-page report is committed next to the code.
</div>
