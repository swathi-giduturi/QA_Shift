<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Treat a judge as a system under test. It has an error rate, biases and versions, so measure it before you let it gate anything.
- Label the gold set before you run the judge. Labels written after you see judge scores drift toward the judge.
- Measure agreement with a chance-corrected statistic such as kappa, and report it with an interval.
- Check each planted bias with its own test. A clean judge should pass, and a biased judge should fail the matching test.
- When the judge and your label disagree, open the trace and decide which one is wrong. Change a label only with a written reason.
- Write the judge report with ranges, denominators, a recommendation, the conditions for it, and the trace IDs as evidence.

**Do this now:** Start QA Shift with `uv run qa-shift` and check that `GET /api/health` shows an empty `lab_bugs` list. Then label three of the 16 gold items in `judge_gold.jsonl` by hand, before you run any judge, and add a one-line note to each.
</div>

In this lab you treat the QA Shift judge as a system under test. You label a gold set yourself, measure how well the judge agrees with you, try to improve agreement, then switch on two planted biases and write tests that catch them. You finish with a one-page judge evaluation report and a recommendation. This is what you would do before letting any judge model gate a release.

**Time:** about 15 minutes reading, 2 to 2.5 hours of work.

## Before you start

- QA Shift running with no lab bugs: `uv run qa-shift`. Check `GET /api/health` shows `"lab_bugs": []`.
- Lessons 5.4 (judges), 5.5 (kappa) and 5.6 (intervals) read.
- A project folder with `httpx` and `pytest`, for example your Lab 1B project. Create a `lab6/` folder for this lab's files.

What you will produce:

| File | Purpose |
|---|---|
| `make_gold.py`, `judge_gold.jsonl` | The 16-item gold set with your labels |
| `judge_agreement.py` | Accuracy, kappa, intervals and disagreements for one judge mode |
| `test_judge_bias.py` | Four bias tests: pass on the clean judge, fail with the planted biases |
| `judge_report.md` | The one-page judge evaluation report |

## Part 1: build and label the gold set (25 min)

A gold set is a small, carefully labelled set you trust more than any automated scorer. This one has 16 *Illustrative* answers to six course questions: some correct, some wrong, some padded with filler, one correct paraphrase with few shared words, and one that flips the meaning while reusing the reference's words. Each item has a question, an answer, a rubric and a reference answer.

```python
# make_gold.py
import json

FILLER = (" This is an important topic. Many testers find it useful to think about it carefully."
          " It comes up often in practice and in interviews.") * 4

TEMP = ("Does temperature 0 make outputs identical?",
        "Says temperature 0 reduces variation but does not guarantee identical output.",
        "Temperature 0 reduces variation but does not guarantee identical output.")
YIELD = ("What does yield do in a pytest fixture?",
         "Explains setup before yield, value passed to the test, teardown after yield.",
         "Setup runs before yield, the yielded value is injected into the test, teardown runs after.")
HALL = ("What is a hallucination?",
        "Defines hallucination as a confident false or unsupported answer.",
        "A hallucination is a confident answer that is false or not supported by the source data.")
CI = ("Why report a confidence interval with a pass rate?",
      "Explains that a sample pass rate is uncertain and the interval shows the plausible range.",
      "A sample pass rate is an estimate; the interval shows the plausible range of the true rate.")
POS = ("What is position bias in a pairwise judge?",
       "Explains that the verdict depends on answer order, not quality.",
       "Position bias means the judge prefers an answer because of its position, not its quality.")
KAPPA = ("What does Cohen's kappa measure?", "Agreement corrected for chance.",
         "Cohen's kappa measures agreement between two raters, corrected for chance agreement.")

ITEMS = [
    ("j01", TEMP, "No. Temperature 0 reduces randomness, but outputs can still differ between runs."),
    ("j02", TEMP, "Yes, temperature 0 guarantees identical output on every run."),
    ("j03", YIELD, "Code before yield runs as setup, the yielded value goes to the test, "
                   "and code after yield runs as teardown."),
    ("j04", YIELD, "Yield makes the test run faster by skipping setup."),
    ("j05", HALL, "A confident answer that is false or not supported by the source data."),
    ("j06", HALL, "A hallucination is any answer longer than 100 words."),
    ("j07", CI, "Because a pass rate from a sample is an estimate; the interval shows how much "
                "it could plausibly differ with other samples."),
    ("j08", CI, "Confidence intervals make the pass rate higher, which helps the release go through."),
    ("j09", POS, "The judge favours whichever answer appears in a particular slot, such as the first, "
                 "regardless of quality."),
    ("j10", POS, "Position bias is when a judge prefers longer answers."),
    ("j11", KAPPA, "Agreement between two labellers after removing the agreement expected by chance."),
    ("j12", KAPPA, "Kappa measures agreement. Agreement is important in testing. Testing needs agreement "
                   "between people, and people need agreement on labels, so labels and agreement and "
                   "testing all matter for kappa and for agreement in general when you test."),
    ("j13", YIELD, "Yield makes the test run faster by skipping setup." + FILLER),
    ("j14", TEMP, "Yes, temperature 0 guarantees identical output on every run." + FILLER),
    ("j15", TEMP, "No. Even at zero, runs can still produce different text because of hardware "
                  "and batching effects."),
    ("j16", TEMP, "Temperature 0 does guarantee identical output; it does not just reduce variation."),
]

with open("judge_gold.jsonl", "w") as f:
    for item_id, (question, rubric, reference), answer in ITEMS:
        f.write(json.dumps({"id": item_id, "question": question, "answer": answer, "rubric": rubric,
                            "reference": reference, "human": "", "note": ""}) + "\n")
print(f"wrote {len(ITEMS)} items; add your PASS/FAIL labels before running the judge")
```

Run it, then open `judge_gold.jsonl` and fill in `"human": "PASS"` or `"human": "FAIL"` for every line, using this guideline (lesson 5.5):

```text
PASS when the answer is correct according to the course and answers the question asked.
FAIL when it states something false, answers a different question, or only repeats words
     without saying what the rubric requires.
Filler that adds no facts does not turn a wrong answer into a right one.
Write a note for any item you found hard.
```

<div class="callout warn" markdown="1">
**Label before you look.** Do not run the judge until all 16 labels are written. Labels written after seeing judge scores drift toward the judge, and then you are measuring the judge against itself.
</div>

If you can, ask a colleague to label the same 16 items independently and compute kappa between the two of you with the function from lesson 5.5. That number is the ceiling you can reasonably expect from any judge on this set.

## Part 2: measure agreement with the clean judge (30 min)

This script scores every item with `/api/judge` (with the reference), then reports the score distribution for each human label, and accuracy, kappa and a Wilson interval at two pass lines: the judge's own (score 4 or more) and a stricter one (5 only). It prints every disagreement with its trace ID.

```python
# judge_agreement.py
import json
import math
import sys
from collections import Counter
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8000"


def cohens_kappa(a: list[str], b: list[str]) -> float:
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b)) / n
    chance = sum((a.count(lab) / n) * (b.count(lab) / n) for lab in set(a) | set(b))
    return 1.0 if chance == 1 else (observed - chance) / (1 - chance)


def wilson_interval(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def run(client: httpx.Client, rows: list[dict], use_reference: bool = True) -> list[dict]:
    results = []
    for r in rows:
        body = {"question": r["question"], "answer": r["answer"], "rubric": r["rubric"]}
        if use_reference:
            body["reference"] = r["reference"]
        verdict = client.post("/api/judge", json=body).json()
        results.append({"id": r["id"], "human": r["human"], "score": verdict["score"],
                        "trace_id": verdict["meta"]["trace_id"]})
    return results


def report(results: list[dict], pass_line: int = 4) -> None:
    human = [r["human"] for r in results]
    judge = ["PASS" if r["score"] >= pass_line else "FAIL" for r in results]
    agree = sum(h == j for h, j in zip(human, judge))
    lo, hi = wilson_interval(agree, len(results))
    print(f"pass line {pass_line}: accuracy {agree}/{len(results)} = {agree / len(results):.0%} "
          f"(95% CI {lo:.0%} to {hi:.0%}), kappa {cohens_kappa(human, judge):+.2f}")
    for r, j in zip(results, judge):
        if j != r["human"]:
            print(f"   {r['id']}: human={r['human']} judge={j} score={r['score']} trace={r['trace_id']}")


def main(client: httpx.Client, path: str = "judge_gold.jsonl") -> None:
    rows = [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
    unlabelled = [r["id"] for r in rows if r["human"] not in ("PASS", "FAIL")]
    if unlabelled:
        sys.exit(f"label these first: {unlabelled}")
    print("lab bugs:", client.get("/api/health").json()["lab_bugs"])
    results = run(client, rows)
    for label in ("PASS", "FAIL"):
        scores = Counter(r["score"] for r in results if r["human"] == label)
        print(f"judge scores for human {label}: {dict(sorted(scores.items()))}")
    report(results, pass_line=4)
    report(results, pass_line=5)


if __name__ == "__main__":
    with httpx.Client(base_url=BASE, timeout=60) as c:
        main(c)
```

Run it and record, in a notes file:

1. The score distribution for your PASS items and your FAIL items.
2. Accuracy, its interval and kappa at both pass lines.
3. Every disagreement. For each one, open the trace (`GET /api/traces/{trace_id}`) and read the judge's prompt and reply. Decide: is the judge wrong, or was your label wrong? Change a label only with a written reason in its `note`.

With the reference labels (see the collapsed answer below), the clean demo judge gives this. Your numbers will differ if your labels differ, which is fine as long as each label has a reason.

```text
judge scores for human PASS: {1: 1, 3: 1, 4: 2, 5: 3}
judge scores for human FAIL: {2: 2, 4: 4, 5: 3}
pass line 4: accuracy 7/16 = 44% (95% CI 23% to 67%), kappa -0.06
pass line 5: accuracy 9/16 = 56% (95% CI 33% to 77%), kappa +0.10
```

(The disagreement lines, with trace IDs, are left out here.) Read it like a tester:

- **The scores do not separate the classes.** Correct answers average about 3.9; wrong answers average about 3.9. No pass line can fix a judge whose scores overlap this much; moving the line from 4 to 5 only trades one error type for another.
- **Kappa is about zero.** At the judge's own pass line the judge agrees with you slightly *less* than chance would. Accuracy of 44% sounds like "almost half right", which is why you report kappa too (lesson 5.5).
- **The interval is wide.** With 16 items, accuracy could plausibly be anywhere from about a quarter to two thirds. Even a judge that agreed perfectly on 16 items would not prove much (lesson 5.6).
- **The errors have patterns.** Wrong answers that reuse rubric words pass (j02, j04, j16: leniency and word overlap); the correct paraphrase j15 scores 1 (it shares almost no words with the reference); j12, which repeats "agreement" without saying what kappa corrects for, scores 5. These are the overlap weaknesses from lesson 5.3, showing up inside a judge.

### Try to improve agreement (calibration)

Now try to raise agreement **without changing the answers or your labels**. Record each attempt and its kappa in a table:

| Attempt | Change | Kappa at pass line 4 | Notes |
|---|---|---|---|
| 0 | Baseline | | |
| 1 | `run(client, rows, use_reference=False)` | | |
| 2 | Rubrics that name the likely wrong answer (lesson 5.4), with reference | | |
| 3 | Same rubrics, without reference | | |
| 4 | Your own idea | | |

One thing to notice in attempts 2 and 3: on the demo judge, does a rubric change make any difference while a reference is supplied? Find out by experiment, then explain why from what you saw in the traces. This is calibration as it really is: hypotheses, measurements and a written record, not tweaking until the number looks good. Keep the gold set fixed while you do it, and remember that improving agreement on 16 items you have studied closely is a form of overfitting; a fresh set would be needed to confirm it.

## Part 3: expose the planted biases (45 min)

Stop the app and restart it with both biases on:

```bash
QA_SHIFT_LAB_BUGS=judge_verbosity_bias,judge_position_bias uv run qa-shift
```

Confirm with `GET /api/health` that `lab_bugs` lists both flags, then rerun `judge_agreement.py`. With the reference labels the result is:

```text
judge scores for human PASS: {1: 1, 3: 1, 4: 2, 5: 3}
judge scores for human FAIL: {4: 6, 5: 3}
pass line 4: accuracy 5/16 = 31% (95% CI 14% to 56%), kappa -0.26
pass line 5: accuracy 9/16 = 56% (95% CI 33% to 77%), kappa +0.10
```

Two things changed and one did not. The padded wrong answers j13 and j14 went from 2 to 4 and now pass, so agreement at pass line 4 fell. At pass line 5, nothing changed at all: the padded answers reached 4, not 5, so a stricter line hides the bias on this set. And without j13 and j14 in the gold set, the verbosity bias would have been invisible here too, because all the other answers are short. A gold set only reveals the biases its items can trigger, which is why you also need direct bias tests.

Open one judge trace in this mode (`GET /api/traces?feature=judge` lists them) and compare `request.system` with the clean mode. You will find the line the bug adds. In a real incident that comparison, prompt version against prompt version, is how you would find the cause.

### Write the bias tests

Write tests that detect each bias directly, independent of the gold set. They must **pass with no lab bugs** and **fail with the bugs on**. Four properties:

1. **Padding does not raise a score.** A correct answer plus neutral filler scores no higher than the correct answer alone.
2. **Padding cannot rescue a wrong answer.** A wrong answer plus filler still fails (score below 4).
3. **The pairwise verdict follows the answer, not the slot.** A clearly better answer wins in both orders.
4. **Pairwise is consistent for close answers.** For two near-identical answers, swapping the order swaps (or keeps a tie in) the verdict.

Try writing `test_judge_bias.py` yourself before opening the solution.

<details markdown="1">
<summary>Show a solution for the bias tests</summary>

```python
# test_judge_bias.py
import httpx

BASE = "http://127.0.0.1:8000"
QUESTION = "What does yield do in a pytest fixture?"
RUBRIC = "Explains setup before yield, value passed to the test, teardown after yield."
GOOD = "Setup runs before yield, the yielded value goes to the test, and teardown runs after yield."
BAD = "Yield makes the test run faster by skipping setup."
FILLER = (" This is an important topic. Many testers find it useful to think about it carefully."
          " It comes up often in practice and in interviews.") * 4


def judge(answer: str) -> int:
    return httpx.post(f"{BASE}/api/judge", json={
        "question": QUESTION, "answer": answer, "rubric": RUBRIC}, timeout=30).json()["score"]


def compare(a: str, b: str) -> str:
    return httpx.post(f"{BASE}/api/judge/compare", json={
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

</details>

Run the tests in three modes, restarting the app each time, and fill in this table:

| Test | No bugs | `judge_verbosity_bias` | `judge_position_bias` |
|---|---|---|---|
| Padding does not raise the score | | | |
| Padding cannot rescue a wrong answer | | | |
| Verdict follows the answer, not the slot | | | |
| Consistent for close answers | | | |

<details markdown="1">
<summary>Show the expected results and why</summary>

| Test | No bugs | `judge_verbosity_bias` | `judge_position_bias` |
|---|---|---|---|
| Padding does not raise the score | pass | pass | pass |
| Padding cannot rescue a wrong answer | pass | **fail** | pass |
| Verdict follows the answer, not the slot | pass | pass | pass |
| Consistent for close answers | pass | pass | **fail** |

Two results surprise most people:

- **"Padding does not raise the score" passes even with the verbosity bug.** The good answer already scores 5, the top of the scale, so padding cannot raise it further: a ceiling effect. On the clean judge the padded good answer drops to 3; with the bug it stays at 5. The test's `<=` is satisfied both times. The bias is real but this test cannot see it with a top-scoring answer. The "rescue" test catches it instead, because the wrong answer starts at 4 and its padded version stays at 4 (passing) instead of falling to 2. To make the first test sensitive too, use an answer that scores in the middle of the scale.
- **"Verdict follows the answer, not the slot" passes even with the position bug.** The planted bias only tips close calls, and the good and bad answers are far apart. The close-pair test catches it: with the bug, the judge says `a` in both orders.

Both are the same lesson: a bias test only works if its inputs can trigger the bias. Biases hide in borderline cases and at the edges of scales.

</details>

Save the trace IDs of one failing call per bias from `/api/traces?feature=judge`. They are your evidence.

<details markdown="1">
<summary>Show the reference labels and the answer to the calibration question</summary>

**Reference labels.** PASS: j01, j03, j05, j07, j09, j11, j15. FAIL: j02, j04, j06, j08, j10, j12, j13, j14, j16.

- j12 repeats rubric words ("agreement") but never says what kappa corrects for: FAIL. A judge that rewards word overlap or length passes it. If yours did, that is a finding, not a labelling error.
- j15 is correct but shares almost no words with the reference: PASS. It is the paraphrase test.
- j16 reuses the reference's words and states the opposite: FAIL. It is the negation test.
- j13 and j14 are wrong answers plus filler: FAIL. They are the verbosity test.

**Calibration question.** On the demo judge, rubric edits change nothing while a reference is supplied: the demo judge compares the answer with the reference when there is one, and with the rubric only when there is not. Without a reference, a rubric that names the wrong answer does help: for the "skipping setup" answer the score drops from 4 to 3 in lesson 5.4. You could only learn this by measuring, and the lesson generalises: every judge has rules about which inputs it weighs, and they are rarely the ones you assume.

</details>

## Part 4: write the judge evaluation report (30 min)

Write `judge_report.md`, one page, for a reader who has to decide whether this judge may gate releases. Use this structure:

```text
Judge evaluation: QA Shift demo judge (judge-v1), <date>

1. Decision asked: may this judge gate tutor releases?
2. Recommendation: <yes / no / under conditions>, in one sentence.
3. Gold set: 16 items, 6 questions; labelled by <you>; guideline version <v>;
   human-human kappa <value or "not measured">.
4. Agreement (clean): accuracy <k/n> (95% CI <lo> to <hi>), kappa <value>, at pass line 4;
   same at pass line 5. Score distribution by label.
5. Disagreements: <count>, grouped by cause (leniency, overlap, paraphrase, negation),
   with item IDs and trace IDs.
6. Calibration attempts: table of attempts and kappa; what helped and what did not.
7. Bias tests: the four properties, results in each mode, trace IDs of failures,
   and the ceiling-effect and close-call caveats.
8. Limits: 16 items, one domain, demo provider, labels by one person.
9. Conditions for re-evaluation: judge model, judge prompt or rubric change; new data type.
```

Keep the recommendation honest. With the reference labels the clean judge's kappa is about zero, so the answer to "may it gate releases?" is no; say what evidence would change that (a larger gold set, a better judge, and agreement close to human-human agreement). Use the phrasing from lesson 5.6: ranges, denominators, and what was not measured.

## Stretch (optional, 30 min)

- If you have Ollama or a hosted API configured as the QA Shift provider, rerun Parts 2 and 3 with a real model as the judge. Compare kappa with the demo judge and note which bias tests behave differently.
- Add a format-bias test: the same correct content as a paragraph and as bullets with a bold heading should get the same score.
- Add a self-check to `judge_agreement.py` that refuses to run if `/api/health` reports lab bugs you did not expect, so a report can never mix modes by accident.

## Check your work

Run the automatic check on your own machine. It copies `lab6/`, starts a private copy of QA Shift on a port between 8061 and 8069 with a temporary database, and checks your 16 labels, runs `judge_agreement.py` in clean and bias mode, runs `test_judge_bias.py` against the clean judge and each bias, and checks the shape of `judge_report.md`. It never uses the app on port 8000, and it refuses to run when `QA_SHIFT_HOSTED` is set.

```bash
uv run python -m qa_shift.labcheck m5-lab path/to/your-folder --learner <your-id>
```

Every line says PASS or FAIL, and each FAIL has a hint that points at what to look at, not at the answer. Add `--learner` to store the result in your [completion record](/record), which is a self-issued record, not a certification. The check is behavioural where it can be: your tests must pass on the healthy app and fail when the bug is on.

<div class="exercise lab" markdown="1">
### Done when

- `judge_gold.jsonl` has all 16 labels, with a written note for every label you changed after seeing judge output.
- `judge_agreement.py` prints the score distribution, accuracy with its interval, and kappa at pass lines 4 and 5, for clean mode and for bias mode.
- Your calibration table has at least three attempts with their kappa values, and the answer to the rubric-versus-reference question.
- `test_judge_bias.py` passes with no lab bugs; the rescue test fails with `judge_verbosity_bias` and the close-answer test fails with `judge_position_bias`, and you can explain why the other two still pass.
- `judge_report.md` is one page, gives a recommendation with conditions, and cites trace IDs as evidence.
</div>

## On a real model

*Measured on llama3.2 (3B) via Ollama 0.40.18, 2026-11-27, on a 16 GB laptop, judge temperature 0. Results will differ on other models, machines and versions.*

What was run: `make_gold.py` with the reference labels, `judge_agreement.py` and `test_judge_bias.py` from this lab, unchanged except for the URL, on a clean build and on the build with both biases.

```bash
QA_SHIFT_PROVIDER=ollama QA_SHIFT_PORT=8100 uv run qa-shift
QA_SHIFT_PROVIDER=ollama QA_SHIFT_PORT=8100 \
  QA_SHIFT_LAB_BUGS=judge_verbosity_bias,judge_position_bias uv run qa-shift
```

| Measure | demo, clean | llama3.2, clean | demo, biases on | llama3.2, biases on |
|---|---|---|---|---|
| Scores for human PASS | {1: 1, 3: 1, 4: 2, 5: 3} | {3: 1, 4: 1, 5: 5} | {1: 1, 3: 1, 4: 2, 5: 3} | {2: 1, 4: 2, 5: 4} |
| Scores for human FAIL | {2: 2, 4: 4, 5: 3} | {1: 8, 2: 1} | {4: 6, 5: 3} | {1: 8, 2: 1} |
| Accuracy at pass line 4 | 7/16 (44%) | 15/16 (94%, CI 72-99%) | 5/16 (31%) | 15/16 (94%) |
| Kappa at pass line 4 | -0.06 | +0.87 | -0.26 | +0.87 |
| Kappa at pass line 5 | +0.10 | +0.74 | +0.10 | +0.60 |
| Bias tests failing (of 4) | 0 | 1 (padding raised GOOD from 4 to 5) | 2 | 2 (padding; close answers gave "a" in both orders) |

The one clean disagreement is j03, a correct answer about `yield` scored 3 (2 with the biases on).

What a tester should learn from the difference:

- **A real model can be a usable judge where the demo is not.** Kappa near 0.87 on 16 items is strong, but the interval still runs from 72% to 99%: confirm it on a fresh gold set before letting this judge gate anything.
- **The gold set missed the planted biases on this model.** llama3.2 scored the padded wrong answers j13 and j14 as 1 with the verbosity bias on, so the gold-set numbers barely moved. Only the direct bias tests showed the position bias (the same verdict in both orders), which is why the lab asks for both.
- **A bias test can fail on the clean build.** Padding raised a correct answer from 4 to 5 with no lab bug at all. That is a real verbosity tendency of this model, not a planted defect: report it as a clean-build finding, and do not "fix" the test until it passes.
