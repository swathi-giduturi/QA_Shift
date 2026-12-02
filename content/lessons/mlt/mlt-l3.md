<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- One overall number hides where the model fails. Always ask for the confusion matrix and the metric that matches the cost: recall when a missed high-severity defect is the expensive mistake.
- Slice the evaluation by every field that defines a user group or a data condition (language, component, missing values). Slice bugs are invisible in the overall score.
- A slice of 12 rows cannot tell 0.83 from 0.95. Report each slice with its `n` and a confidence interval, and only fail a build when the interval rules out the floor.
- An overall drop inside the noise band can hide a collapsed slice. Gate on slices, not only on the average.

**Do this now:** Send `POST /api/ml/evaluate` with `{"dataset": "holdout", "slices": ["language"]}` to your local app. Write down `n`, accuracy and recall for each language, then decide which differences you would believe.
</div>

Accuracy is the number everyone asks for and the one that tells a tester the least. This lesson takes the QA Shift defect triage model and evaluates it the way a careful tester does: confusion matrix first, then the metric that matches the cost of each mistake, then the same metrics per slice of the data, with honest error bars on small slices. You will see two planted bugs that leave the overall score almost unchanged and destroy one slice.

**By the end you can:**

- Compute precision, recall, F1, ROC AUC and the Brier score from a confusion matrix and probabilities, and say what each one hides
- Request and read a sliced evaluation from `/api/ml/evaluate`, including `accuracy_delta` and the `small` flag
- Put a 95% confidence interval on a slice metric and decide whether a slice gap is real
- Write pytest checks that fail on real slice regressions and stay quiet on small-sample noise

**Time:** about 25 minutes reading, 90 minutes of practice.

<div class="callout tip" markdown="1">
**CT-AI v2.0 link.** This lesson supports AI-3.3.1 (calculate ML functional performance metrics from a confusion matrix, K3), HO-3.3.2 (evaluate a model with selected metrics), AI-6.1.3 (functional performance testing of probabilistic ML systems, with statistical acceptance criteria), part of AI-6.1.8 (detecting overfitting by comparing performance on different datasets) and part of AI-5.1.2 (dynamic testing for bias: comparing outcomes across groups). Codes and wording checked against the v2.0 syllabus PDF, dated 2026/04/17.
</div>

## 1. Why this matters: three illustrative incidents

These are composites of common failures, not real company cases.

**The 92% model that ignored the customers who paid most.** A fraud model scored 92% accuracy. Enterprise accounts were 4% of traffic and the model was close to useless on them: they looked like fraud to it, so most of their payments were held. The overall number barely moved because 96% of rows were consumer accounts. Nobody had sliced by account type.

**The release gate that passed a broken imputation.** A new feature pipeline filled a missing field with 0 instead of the median. Overall accuracy fell from 0.86 to 0.82, which the team read as noise, and the gate (overall accuracy at least 0.80) passed. For the rows with the missing field, recall fell from 0.88 to 0.29. The incident was found by a support lead, three weeks later.

**The slice alarm that cried wolf.** A team added a per-language gate with a hard floor of 0.80. A language with 12 test rows scored 0.75 one week and 0.92 the next with no model change, because the test set was resampled. The gate flapped, people learned to rerun it until green, and when a real regression arrived it was rerun too.

The first two are failures to slice. The third is a failure to respect sample size. This lesson covers both.

## 2. How it works inside: from predictions to metrics

The triage model outputs `probability_high` for each defect report. A threshold (0.4 for this model, lesson 2.8) turns that into a label, `high` or `low`. Compare the labels with the true `severity` and every row falls in one of four cells. `high` is the positive class.

| | Actually high | Actually low |
|---|---|---|
| **Predicted high** | TP: true positive | FP: false alarm |
| **Predicted low** | FN: missed high-severity defect | TN: true negative |

On the `holdout` dataset (200 September reports never used in training) the clean model gives TP 64, FP 17, FN 12, TN 107. Work the metrics out by hand before you trust any tool:

| Metric | Formula | Holdout value | The question it answers |
|---|---|---|---|
| Accuracy | (TP + TN) / all | 171 / 200 = 0.855 | How often is the label right? |
| Precision | TP / (TP + FP) | 64 / 81 = 0.790 | When it says high, how often is it high? |
| Recall | TP / (TP + FN) | 64 / 76 = 0.842 | Of the real high-severity defects, how many did it catch? |
| F1 | 2PR / (P + R) | 0.815 | One number balancing precision and recall |
| ROC AUC | Share of (high, low) pairs where the high row gets the higher probability | 0.934 | How well does the probability rank rows, at any threshold? |
| Brier score | Mean of (probability - outcome) squared | 0.092 | How close are the probabilities to what happened? Lower is better |

Two of these do not depend on the threshold at all. ROC AUC only looks at the ordering of probabilities, and Brier looks at the probabilities themselves. That matters for bug hunting: a bug in the threshold step cannot move them (lesson 2.8 shows this), while a bug in the features usually does.

### A worked example against the app

Run this against your local app (`uv run qa-shift`). It asks for the holdout evaluation with five slice fields and prints the slices from worst to best.

```python
import httpx

BASE = "http://127.0.0.1:8000"
SLICES = ["component", "language", "reporter_type", "crash", "affected_users"]

with httpx.Client(base_url=BASE, timeout=30) as c:
    report = c.post("/api/ml/evaluate", json={"dataset": "holdout", "slices": SLICES}).json()

o = report["overall"]
print(f"overall n={o['n']} acc={o['accuracy']} prec={o['precision']} rec={o['recall']} "
      f"f1={o['f1']} auc={o['roc_auc']} brier={o['brier']}")
print(f"{'slice':28} {'n':>4} {'acc':>6} {'prec':>6} {'rec':>6} {'delta':>7} small")
for s in sorted(report["slices"], key=lambda s: s["accuracy_delta"]):
    print(f"{s['slice']:28} {s['n']:>4} {s['accuracy']:>6} {s['precision']:>6} "
          f"{s['recall']:>6} {s['accuracy_delta']:>7} {s['small']}")
```

Output on the clean app (model `triage-lr-c4e73da0`):

```text
overall n=200 acc=0.855 prec=0.7901 rec=0.8421 f1=0.8153 auc=0.9344 brier=0.092
slice                           n    acc   prec    rec   delta small
language=es                    38 0.7632 0.8125 0.6842 -0.0918 False
component=login                38 0.8158 0.7895 0.8333 -0.0392 False
component=reports              40  0.825    0.8   0.75   -0.03 False
crash=true                     35 0.8286  0.875  0.875 -0.0264 False
reporter_type=customer         92  0.837 0.7317 0.8824  -0.018 False
component=checkout             44 0.8409 0.6875 0.8462 -0.0141 False
affected_users=present        164 0.8537 0.7778 0.8305 -0.0013 False
language=de                    50   0.86   0.75 0.8824   0.005 False
crash=false                   165 0.8606 0.7544 0.8269  0.0056 False
affected_users=missing         36 0.8611 0.8333 0.8824  0.0061 False
reporter_type=monitoring       29 0.8621 0.8333 0.8333  0.0071 False
component=mobile-app           38 0.8684 0.8462 0.7857  0.0134 False
reporter_type=internal_qa      79 0.8734 0.8571    0.8  0.0184 False
language=en                   112 0.8839    0.8    0.9  0.0289 False
component=search               40  0.925 0.8333    1.0    0.07 False
```

Spanish reports are the weakest slice: accuracy 0.763 and recall 0.684, so roughly one Spanish high-severity defect in three is missed. Whether that is a real weakness or sampling noise is the question section 3 answers.

## 3. In depth: what the evaluation report gives you

### The fields

| Field | Where | What it tells you | What it cannot tell you |
|---|---|---|---|
| `confusion` | `overall` only | The four counts every metric is built from | Which rows; use `/api/ml/predict/batch` for that |
| `accuracy` | overall and slices | Share of correct labels | Which kind of mistake; useless when one class dominates |
| `precision`, `recall`, `f1` | overall and slices | Mistakes on the `high` class | Anything about the `low` class, or the threshold choice |
| `roc_auc` | `overall` only | Ranking quality, threshold-free | Whether the chosen threshold is sensible |
| `brier`, `ece`, `calibration` | `overall` only | Quality of the probabilities (lesson 2.8) | Ranking quality on its own |
| `actual_high_rate`, `predicted_high_rate` | overall and slices | Base rate against prediction rate | Whether the predicted highs are the right ones |
| `slice`, `feature`, `value`, `n` | slices | Which group and how many rows | Anything about rows outside the group |
| `accuracy_delta` | slices | Slice accuracy minus overall accuracy | Whether the difference is bigger than noise |
| `small` | slices | `true` when `n` is below 10 | That a slice of 12 or 38 is reliable: it is not a significance test |

Slices carry accuracy, precision, recall and F1 but no confusion matrix, AUC or Brier. You can rebuild a slice's correct count as `round(accuracy * n)` and its positive count as `round(actual_high_rate * n)`, which is what the code below does.

### Variants of slicing

| Slice type | QA Shift example | What it finds | What it breaks or misses |
|---|---|---|---|
| Group attribute | `language`, `reporter_type` | Users the model serves worse (the bias question in AI-5.1.2) | Groups you did not record |
| Product area | `component` | A component whose wording the model never learnt | Cross-cutting issues such as language within one component |
| Data condition | `affected_users=missing` | Imputation and missing-value bugs | Wrong values that are present but wrong |
| Binary flag | `crash` | Rules the model should obey (crashes are usually high) | Interactions between flags |
| Intersection | language x component (not in the API; compute from batch predictions) | Problems only in one combination | Every intersection is smaller, so noise grows fast |

### Small slices: why a slice number wobbles

A slice metric is an estimate from a sample. The Wilson score interval (taught in full in lesson 5.6) gives a 95% range for the true rate from k successes out of n. Run it on the language slices of two datasets.

```python
import math
import httpx

BASE = "http://127.0.0.1:8000"


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for k successes out of n."""
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return round(centre - half, 3), round(centre + half, 3)


with httpx.Client(base_url=BASE, timeout=30) as c:
    for ds in ("test", "holdout"):
        rep = c.post("/api/ml/evaluate", json={"dataset": ds, "slices": ["language"]}).json()
        for s in [rep["overall"] | {"slice": "overall"}] + rep["slices"]:
            k = round(s["accuracy"] * s["n"])  # slices report accuracy, not a confusion matrix
            lo, hi = wilson(k, s["n"])
            print(f"{ds:8} {s['slice']:12} {k:>3}/{s['n']:<3} acc={k / s['n']:.3f}  95% CI {lo}-{hi}")
```

```text
test     overall      104/130 acc=0.800  95% CI 0.723-0.86
test     language=de   10/12  acc=0.833  95% CI 0.552-0.953
test     language=en   60/80  acc=0.750  95% CI 0.645-0.832
test     language=es   34/38  acc=0.895  95% CI 0.759-0.958
holdout  overall      171/200 acc=0.855  95% CI 0.8-0.897
holdout  language=de   43/50  acc=0.860  95% CI 0.738-0.93
holdout  language=en   99/112 acc=0.884  95% CI 0.811-0.931
holdout  language=es   29/38  acc=0.763  95% CI 0.608-0.87
```

Read it as a tester:

- **The German slice of the test split is 12 rows.** Its interval runs from 0.55 to 0.95. Any statement about German performance from the test split alone is a guess.
- **The test split says Spanish is the best language (0.895); the holdout says it is the worst (0.763).** Both intervals overlap. Neither ranking is reliable on its own.
- **The test split scores lower overall than the holdout (0.800 against 0.855).** That is not underfitting or a broken split: 130 rows give an interval of 0.72-0.86, which contains the holdout figure. A model looking worse on the test split than on fresh data is a sample-size effect here. The opposite pattern, much better on training data than on held-out data, is the overfitting signal of AI-6.1.8.

### What the `small` flag does and does not protect

The API marks a slice `small` below 10 rows. Evaluate only the first 40 holdout rows to see it:

```python
import httpx

BASE = "http://127.0.0.1:8000"

with httpx.Client(base_url=BASE, timeout=30) as c:
    rows = c.get("/api/ml/datasets/holdout", params={"limit": 40}).json()["rows"]
    rep = c.post("/api/ml/evaluate", json={"rows": rows, "slices": ["language", "crash"]}).json()

print("overall", rep["overall"]["n"], rep["overall"]["accuracy"])
for s in rep["slices"]:
    print(s["slice"], s["n"], s["accuracy"], s["small"], s["accuracy_delta"])
```

```text
overall 40 0.85
language=de 9 0.7778 True -0.0722
language=en 25 0.92 False 0.07
language=es 6 0.6667 True -0.1833
crash=false 34 0.8529 False 0.0029
crash=true 6 0.8333 True -0.0167
```

The flag correctly warns you about 6 and 9 rows. It says nothing about the 12-row German slice in the test split, which is barely better. Treat `small` as a minimum, not as permission to trust everything above it.

### Is the Spanish gap real?

On holdout, Spanish accuracy is 0.763 against 0.877 for the other 162 rows. A permutation test asks: if language had nothing to do with being right, how often would a random group of 38 rows look this bad? Shuffle the language labels many times and count.

```python
import random
import httpx

BASE = "http://127.0.0.1:8000"


def correct_by_row(c: httpx.Client, dataset: str) -> list[tuple[str, bool]]:
    rows = c.get(f"/api/ml/datasets/{dataset}", params={"limit": 500}).json()["rows"]
    preds = c.post("/api/ml/predict/batch", json={"dataset": dataset}).json()["predictions"]
    assert [r["id"] for r in rows] == [p["id"] for p in preds]
    return [(r["language"], p["label"] == r["severity"]) for r, p in zip(rows, preds)]


def permutation_p(data: list[tuple[str, bool]], group: str, n_iter: int = 10_000, seed: int = 7) -> tuple[float, float]:
    """Share of random relabellings with a gap at least as large as the observed one."""
    flags = [ok for _, ok in data]
    in_group = [lang == group for lang, _ in data]
    k = sum(in_group)

    def gap(mask):
        a = [f for f, m in zip(flags, mask) if m]
        b = [f for f, m in zip(flags, mask) if not m]
        return sum(b) / len(b) - sum(a) / len(a)

    observed = gap(in_group)
    rng = random.Random(seed)
    hits = 0
    for _ in range(n_iter):
        mask = [False] * len(flags)
        for i in rng.sample(range(len(flags)), k):
            mask[i] = True
        hits += gap(mask) >= observed
    return round(observed, 4), hits / n_iter


with httpx.Client(base_url=BASE, timeout=60) as c:
    for ds in ("holdout", "batch_stable"):
        data = correct_by_row(c, ds)
        es = [ok for lang, ok in data if lang == "es"]
        print(ds, f"es {sum(es)}/{len(es)}", "gap and p:", permutation_p(data, "es"))
    both = correct_by_row(c, "holdout") + correct_by_row(c, "batch_stable")
    es = [ok for lang, ok in both if lang == "es"]
    print("pooled", f"es {sum(es)}/{len(es)}", "gap and p:", permutation_p(both, "es"))
```

```text
holdout es 29/38 gap and p: (0.1134, 0.0705)
batch_stable es 27/36 gap and p: (0.128, 0.0467)
pooled es 56/74 gap and p: (0.1205, 0.0087)
```

One dataset alone is borderline: a gap this large appears by chance in about 7% of shuffles. A second, independent month shows the same direction, and pooled the chance falls below 1%. The honest report is "Spanish accuracy is about 12 points lower than other languages in two independent months (74 Spanish rows, permutation p below 0.01); the test split disagrees but has only 38 Spanish rows". That is a finding to raise, with a request for more Spanish labelled data, not a release blocker by itself.

### Statistical acceptance criteria

The CT-AI v2.0 syllabus (section 6.1.3) says acceptance criteria for a probabilistic model should be stated statistically: a metric, a margin of error and a confidence level, and the result reported the same way ("accuracy 94% plus or minus 4% at 95% confidence"). Its worked example needs 601 test cases for a margin of plus or minus 4% at 95% confidence under the worst-case assumption. You can check that figure: 1.96 squared times 0.25, divided by 0.04 squared, is 600.25, rounded up to 601.

Apply the same arithmetic to QA Shift: the holdout's 200 rows give an accuracy interval of 0.80-0.897, a margin of about plus or minus 5 points. A 38-row slice gives about plus or minus 13. Any acceptance criterion tighter than that cannot be tested with this data, whatever the dashboard shows.

## 4. Two bugs only slices reveal

QA Shift has two lab bugs that hit one slice hard. To see them, restart your local app with `QA_SHIFT_LAB_BUGS=ml_missing_default` (then `QA_SHIFT_LAB_BUGS=ml_slice_gap`) and rerun the slice script. Measured numbers, seed 42, holdout:

| | Clean | `ml_missing_default` | `ml_slice_gap` |
|---|---|---|---|
| Model card training rows (`n_train`) | 470 | 470 | 297 |
| Model card test accuracy | 0.800 | 0.800 (unchanged) | 0.692 |
| Holdout accuracy | 0.855 | 0.820 | 0.775 |
| Holdout recall | 0.842 | 0.711 | 0.908 |
| Holdout ROC AUC | 0.934 | 0.887 | 0.910 |
| `affected_users=missing` recall (n 36) | 0.882 | 0.294 | 0.941 |
| `language=es` accuracy (n 38) | 0.763 | 0.684 | 0.658 |
| `language=de` accuracy (n 50) | 0.860 | 0.800 | 0.620 |
| `language=en` accuracy (n 112) | 0.884 | 0.875 | 0.884 |

**`ml_missing_default`** fills a missing `affected_users` with 0 in the prediction path instead of the training median (133.5). Zero affected users looks like a cosmetic defect, so reports with an unknown count slide to `low`. Overall accuracy drops 3.5 points, which lies inside the clean model's interval of 0.80-0.897: an overall-only gate passes it. The model card does not change at all, because the training pipeline still imputes correctly; only serving is broken. The slice `affected_users=missing` shows it at once: recall 0.294, 5 of 17 high-severity reports caught. A single prediction also shows it: send a row without `affected_users` and `imputed` reads `{"affected_users": 0}` instead of 133.5.

**`ml_slice_gap`** trains on English rows only. English accuracy is unchanged (0.884), German falls to 0.620 and Spanish to 0.658. Overall recall goes up to 0.908 because the model now predicts `high` for 53.5% of rows, so a recall-only gate would call this release better. The model card gives a clue if you read it: 297 training rows from 600.

## 5. Misconception deep-dive: "if the overall metric is fine, the model is fine"

This belief survives because it works most of the time. Most changes move every slice a little, so the average tracks them. The failures it misses are the ones that matter most:

- **Defects that hit a minority of rows.** The missing-value slice is 18% of holdout. A total collapse there costs the overall score only a few points.
- **Defects that trade one error for another.** `ml_slice_gap` raises recall while it destroys precision on two languages. A single headline metric can improve while users get worse service.
- **Averages across unequal groups.** Overall accuracy weights every row equally, so the biggest group dominates. When the business cares equally about each market, the slice is the unit of quality, not the row.

The opposite mistake is just as common: treating every slice difference as a defect. The test split's 12 German rows would fail a floor of 0.90 half the time on a good model. The skill is to slice everything and then apply statistics before you file anything.

## 6. How to test it

### Hard and soft properties

| Property | Hard or soft | Check |
|---|---|---|
| Slice counts add up to `overall.n` for each feature | Hard | Exact equality |
| Every expected slice value appears (`language=es`, `affected_users=missing`) | Hard | Set membership |
| Overall accuracy and recall meet the agreed floor | Soft | Floor on the interval, not the point estimate |
| No large slice is clearly below the floor | Soft | Fail when the Wilson upper bound is below the floor |
| No large slice falls far below overall | Soft | `accuracy_delta` above a tolerance, slices with `small` false |
| Slice gaps that persist across datasets | Soft, investigated | Permutation test on pooled data |

### Test design

Slicing is equivalence partitioning applied to evaluation data: each slice is a partition you expect the model to handle equally well. Boundary thinking applies too: `affected_users` missing, 0, and very large are different partitions for this model. Pick slices from three sources: fields that describe users (language, reporter type), fields the spec treats specially (missing values, crashes), and areas where the training data is thin.

### A pytest suite that respects sample size

```python
"""Slice checks for the defect triage model. Run: uv run pytest -q test_slices.py"""
import math

import httpx
import pytest

BASE = "http://127.0.0.1:8000"
SLICES = ["component", "language", "reporter_type", "crash", "affected_users"]
FLOOR = 0.70          # agreed minimum accuracy for any slice
RECALL_FLOOR = 0.70   # agreed minimum recall for high-severity reports in any slice
MAX_GAP = 0.15        # largest tolerated accuracy gap below overall


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return centre - half, centre + half


@pytest.fixture(scope="module")
def report():
    with httpx.Client(base_url=BASE, timeout=30) as c:
        r = c.post("/api/ml/evaluate", json={"dataset": "holdout", "slices": SLICES})
    assert r.status_code == 200
    return r.json()


def big_slices(report):
    return [s for s in report["slices"] if not s["small"]]


def test_every_slice_value_is_reported(report):
    names = {s["slice"] for s in report["slices"]}
    assert {"language=en", "language=es", "language=de",
            "affected_users=missing", "affected_users=present"} <= names


def test_slice_counts_add_up(report):
    for feature in SLICES:
        total = sum(s["n"] for s in report["slices"] if s["feature"] == feature)
        assert total == report["overall"]["n"], feature


def test_no_slice_is_clearly_below_the_floor(report):
    # Fail only when even the optimistic end of the 95% interval is below the floor.
    bad = []
    for s in big_slices(report):
        lo, hi = wilson(round(s["accuracy"] * s["n"]), s["n"])
        if hi < FLOOR:
            bad.append((s["slice"], s["n"], s["accuracy"], round(hi, 3)))
    assert bad == []


def test_no_slice_has_a_large_gap(report):
    gaps = [(s["slice"], s["accuracy_delta"]) for s in big_slices(report)
            if s["accuracy_delta"] < -MAX_GAP]
    assert gaps == []


def test_high_severity_recall_per_slice(report):
    # Recall is measured on the slice's actual high rows only, so its sample is smaller still.
    low = []
    for s in big_slices(report):
        positives = round(s["actual_high_rate"] * s["n"])
        if positives == 0:
            continue
        lo, hi = wilson(round(s["recall"] * positives), positives)
        if hi < RECALL_FLOOR:
            low.append((s["slice"], positives, s["recall"], round(hi, 3)))
    assert low == []
```

Measured results: on the clean app, 5 passed. With `ml_missing_default`, two tests fail: the gap test (`affected_users=missing` at -0.153) and the recall test (recall 0.294 on 17 positives, upper bound 0.531). With `ml_slice_gap` the gap test fails on `language=de` (-0.155).

An early version of the recall test used a plain point-estimate floor of 0.70. It failed on the clean app, because Spanish recall is 13 of 19 (0.684). The interval for 13 of 19 reaches 0.86, so that failure was noise. This is the "alarm that cried wolf" incident in miniature, and the reason the suite compares the interval, not the point, with the floor.

### From Selenium and Cucumber

| You already know | The ML equivalent |
|---|---|
| A cross-browser matrix: the same test on Chrome, Firefox, Safari | The same metric per slice: language, component, reporter type |
| One browser failing while the suite is 95% green | One slice collapsing while overall accuracy is 0.82 |
| A flaky test you rerun until green | A small-slice gate that flaps; fix it with intervals, not reruns |
| TestNG data providers | `pytest.mark.parametrize` over slice names or datasets |
| A REST Assured status and body check | Exact checks on slice counts and required slice values |

A Cucumber scenario outline states the slice contract in words a product owner can review:

```gherkin
Feature: Defect triage quality per language

  Scenario Outline: High-severity recall holds for every language
    Given the holdout dataset with labels
    When I evaluate the triage model sliced by "language"
    Then the "<slice>" slice has at least <min_rows> rows
    And its high-severity recall is not clearly below 0.70 at 95% confidence

    Examples:
      | slice       | min_rows |
      | language=en | 30       |
      | language=es | 30       |
      | language=de | 30       |
```

The phrase "not clearly below at 95% confidence" is the step that most Gherkin suites get wrong: written as "recall is at least 0.70" it becomes the flapping gate from section 1.

## 7. Common misconceptions

| Belief | Reality |
|---|---|
| "Accuracy is the main metric." | It hides which mistakes are made. For triage, recall on `high` matches the cost. |
| "ROC AUC is high, so the labels are good." | AUC ignores the threshold. A threshold bug leaves AUC unchanged. |
| "If no slice is flagged `small`, all slices are reliable." | `small` means below 10 rows. A 12-row slice has an interval 40 points wide. |
| "A slice below the floor is a defect." | Only when its interval is below the floor, or the gap repeats across datasets. |
| "The test split is the truth." | It is one sample of 130 rows. Here it ranks Spanish best while two later months rank it worst. |
| "A higher recall release is better." | `ml_slice_gap` raised recall to 0.908 while German accuracy fell to 0.620. |

## 8. Interview questions

<details markdown="1">
<summary>Overall accuracy dropped from 0.855 to 0.82 after a release. Is that a regression?</summary>

Not provably from that number alone: 200 rows give an interval of about 0.80 to 0.90, so 0.82 is inside the old model's noise. I would look at the slices and at the confusion matrix. In the QA Shift example the same drop hides a slice whose recall fell from 0.88 to 0.29, which is a clear regression. The overall number is the wrong place to look.
</details>

<details markdown="1">
<summary>How do you decide which slices to evaluate?</summary>

Fields that describe user groups (language, region, customer type), fields the specification treats specially (missing values, flags that should force a decision), areas where training data is thin, and anything a stakeholder has complained about. Then check each slice has enough rows to say anything; if not, collect more labelled data for it.
</details>

<details markdown="1">
<summary>A slice of 12 rows scores 0.83. The floor is 0.90. What do you report?</summary>

That the slice is too small to judge: the 95% interval is about 0.55 to 0.95, which contains the floor. I would report the slice with its n and interval, mark it "insufficient data", and ask for more labelled rows, rather than failing or passing the release on it.
</details>

<details markdown="1">
<summary>When is precision more important than recall?</summary>

When a false alarm is the expensive mistake: for example, an auto-escalation that pages an engineer at night, or a fraud block that stops a legitimate payment. For defect triage, a missed high-severity defect usually costs more, so recall is the primary metric and precision a guard against flooding the team.
</details>

## 9. Key takeaways

- Start from the confusion matrix and choose the metric that matches the cost of each mistake.
- Slice by user groups, product areas and data conditions. Bugs such as a wrong default for missing values show only in a slice.
- Every slice metric is an estimate. Report `n` and a confidence interval, and fail builds on the interval, not the point estimate.
- Check whether a gap repeats across independent datasets before calling it a defect.
- The model card's training-time metrics can stay perfect while serving is broken. Evaluate through the serving path.

Further reading: the ISTQB CT-AI v2.0 syllabus, sections 3.3 and 6.1.3; lesson 5.6 (statistics for evals) for intervals and sample sizes; lesson 12.1 for bias and fairness testing.

## 10. Practice

<div class="exercise" markdown="1">
### Exercise 2.7 · Core · 20 min

1. Run the first script in section 2 against your local app. From `overall.confusion`, compute accuracy, precision, recall and F1 by hand and check them against the report.
2. Run the Wilson script. For each language slice of the test split, say whether its 95% interval lies above, contains or lies below a floor of 0.70, and then a target of 0.95.

<details markdown="1">
<summary>Show the answers</summary>

1. TP 64, FP 17, FN 12, TN 107: accuracy 171/200 = 0.855, precision 64/81 = 0.790, recall 64/76 = 0.842, F1 0.815.
2. German (12 rows, 0.552 to 0.953) contains both 0.70 and 0.95: the data cannot tell a weak slice from an excellent one. Spanish (0.759 to 0.958) lies above 0.70 and contains 0.95. English (0.645 to 0.832) contains 0.70 and lies below 0.95. Only English rules out 0.95, and no slice is clearly below 0.70.
</details>

### Exercise 2.7 · Applied · 40 min

1. Restart your local app with `QA_SHIFT_LAB_BUGS=ml_missing_default`. Run the slice script and the pytest suite from section 6. Record which tests fail and why.
2. Write one more test that would catch this bug without slicing at all, using `POST /api/ml/predict` on a single row.
3. Restart with no lab bugs and confirm the whole suite passes.

<details markdown="1">
<summary>Show a solution</summary>

1. Two tests fail: `test_no_slice_has_a_large_gap` (`affected_users=missing`, delta -0.153) and `test_high_severity_recall_per_slice` (recall 0.294 on 17 positives, upper bound 0.531). Holdout overall accuracy is 0.820 and the model card is unchanged.
2. A contract test on imputation:

```python
import httpx

BASE = "http://127.0.0.1:8000"


def test_missing_affected_users_is_imputed_with_training_median():
    row = {"title": "Payment fails with error 500 at checkout", "component": "checkout",
           "language": "en", "reporter_type": "customer", "crash": True, "steps_count": 3}
    body = httpx.post(f"{BASE}/api/ml/predict", json=row, timeout=30).json()
    assert body["imputed"] == {"affected_users": 133.5}
```

On the clean app it passes; with the bug, `imputed` is `{"affected_users": 0}` and probability falls from 0.9518 to 0.5214.
</details>

### Exercise 2.7 · Stretch · 30 min

Intersection slices are not in the API. Using `POST /api/ml/predict/batch` and `GET /api/ml/datasets/holdout?limit=500`, compute accuracy for every language x component cell. How many of the 15 cells have fewer than 10 rows? Write one paragraph on what you can and cannot conclude from the intersections, and a rule for when you would request more labelled data.

<details markdown="1">
<summary>Show what to look for</summary>

Join rows and predictions by `id`, group by `(language, component)` and count. All 15 cells are present, with 5 to 29 rows each; 6 cells have fewer than 10 rows. Intervals on cells that small span most of the range. A sound conclusion names only cells whose interval excludes the floor, and treats the rest as "not tested yet". A reasonable rule: request more labelled data for any cell that matters to the business and has fewer than 30 rows.
</details>
</div>
