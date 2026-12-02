<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Compute the confusion matrix and the metrics yourself first, then check them against pandas.
- Test your metric code against cases with known answers, and gate the release with pytest.
- Sweep the threshold and choose one by expected cost. Do not pick it by F1 or accuracy alone.
- Compute per-slice metrics with confidence intervals, and do not trust a slice that is too small to support a claim.
- Write a release recommendation that states the evidence behind it.

**Do this now:** Write a short function that computes precision and recall from lists of predictions and labels. Check it against two small cases where you already know the answer.
</div>

In this lab you act as the QA engineer who signs off a spam classifier. You build the confusion matrix and the metrics in plain Python, repeat and extend the analysis with pandas, sweep the decision threshold, choose a threshold from the cost of each kind of mistake, break the results down by segment with confidence intervals, and write a release recommendation. The data is small, made up (Illustrative) and provided inline, so you can check every number by hand and with code.

By the end of this lab you can:

- Compute a confusion matrix, precision, recall, specificity, F1 and accuracy from scores and labels without a metrics library
- Test your own metric code with known answers, and gate a release with pytest
- Sweep thresholds and choose one by expected cost, and explain why F1 and accuracy pick differently
- Compute per-slice metrics with confidence intervals, and say what a small slice can and cannot support
- Write a short, honest recommendation that states its limits

**Time:** about 15 minutes reading, 120 minutes of practice.

## The scenario

SpamGuard is a spam classifier in an email product. For every incoming email it outputs a **score** from 0.0 to 1.0, the model's belief that the email is spam. The product marks an email as spam when `score >= threshold`. The product owner gives you two facts:

- Hiding a real email (a false positive) is much worse than letting spam through. Put numbers on it: a false positive costs **10 units**, a false negative costs **1 unit**.
- The product is used in English and in mixed-language messages. Support has reported that the filter "seems worse" for mixed-language mail.

"Positive" means spam. `ham` is the usual name for "not spam".

## The data

Save this as `spam_results.csv` in a new lab folder. It has 56 emails: 20 spam and 36 ham. The columns are an id, the true `label`, the language group `lang` (`en` or `mixed`), the `kind` of email (`personal`, `newsletter` or `promo`), and the model `score`. The data was generated with a fixed random seed so every learner has the same file.

```text
id,label,lang,kind,score
m01,ham,en,newsletter,0.36
m02,ham,en,personal,0.33
m03,spam,en,promo,0.75
m04,ham,mixed,newsletter,0.33
m05,spam,mixed,promo,0.44
m06,ham,mixed,personal,0.11
m07,ham,mixed,personal,0.46
m08,ham,en,personal,0.05
m09,spam,en,promo,0.76
m10,spam,mixed,promo,0.26
m11,spam,mixed,promo,0.35
m12,ham,en,personal,0.03
m13,spam,en,promo,0.91
m14,ham,mixed,personal,0.2
m15,ham,en,newsletter,0.55
m16,spam,mixed,promo,0.49
m17,ham,mixed,newsletter,0.57
m18,ham,mixed,newsletter,0.33
m19,ham,en,personal,0.18
m20,ham,en,personal,0.21
m21,spam,en,promo,0.82
m22,ham,en,personal,0.18
m23,ham,en,personal,0.04
m24,ham,en,personal,0.08
m25,ham,en,personal,0.1
m26,spam,mixed,promo,0.84
m27,spam,mixed,promo,0.23
m28,spam,en,promo,0.69
m29,ham,en,personal,0.05
m30,ham,en,personal,0.07
m31,ham,en,personal,0.14
m32,spam,en,promo,0.73
m33,ham,mixed,personal,0.12
m34,ham,en,newsletter,0.52
m35,ham,mixed,personal,0.14
m36,ham,en,newsletter,0.42
m37,ham,en,personal,0.05
m38,spam,en,promo,0.61
m39,ham,mixed,personal,0.37
m40,ham,en,newsletter,0.72
m41,ham,en,personal,0.16
m42,spam,mixed,promo,0.68
m43,ham,mixed,personal,0.34
m44,spam,en,promo,0.68
m45,ham,mixed,personal,0.24
m46,spam,en,promo,0.62
m47,ham,en,newsletter,0.67
m48,spam,en,promo,0.58
m49,ham,en,newsletter,0.23
m50,ham,en,newsletter,0.74
m51,spam,en,promo,0.81
m52,ham,mixed,newsletter,0.4
m53,spam,mixed,promo,0.66
m54,ham,en,personal,0.22
m55,spam,en,promo,0.87
m56,ham,en,personal,0.27
```

Two cautions before you start. Fifty-six rows is far too few to make a real decision, so part of your job is to state that clearly. And the threshold you will choose is tuned on this same data, so any score you compute at it is optimistic. Lesson 2.2 explains why.

## Setup

The QA Shift project does not include pandas. Either run your scripts with `uv run --with pandas python analysis.py`, or add it to a scratch project with `uv add pandas`. Plain-Python parts need nothing extra. Use `uv run --with pytest pytest -q` (or the project's own pytest) for tests. Pandas behaviour can vary between versions; the code here uses only long-standing features, but check the current docs if something differs.

<div class="exercise lab" markdown="1">
### Lab 3 · 120 min

**Part 1: plain Python (30 min)**

Create `scoring.py` with no third-party imports.

1. `load(path)` reads the CSV with the `csv` module and returns a list of dicts with `score` converted to `float`.
2. `confusion(rows, threshold)` returns a dict with keys `tp`, `fp`, `fn`, `tn`. An email is predicted spam when `score >= threshold`; it is actually spam when `label == "spam"`.
3. `metrics(cm)` returns accuracy, precision, recall, specificity and F1, with a guard so that a zero denominator gives `0.0` rather than an exception.
4. `wilson(k, n)` returns the 95% Wilson interval for a proportion `k / n` (formula in lesson 2.3, section 3.9), and `(0.0, 1.0)` when `n` is 0.
5. In a `__main__` block, print the confusion matrix and the metrics at threshold 0.5.

**Part 2: test your metric code (15 min)**

6. In `test_scoring.py`, add parametrized pytest cases for `metrics()` using the counts (TP 30, FP 20, FN 10, TN 140) from the guardrail example in lesson 2.3, an all-negative-prediction case (nothing flagged) and a perfect classifier.
7. Add a test that `confusion()` counts always sum to the number of rows, for thresholds 0.0, 0.5 and 1.0 on the real data. Add one test that a threshold of exactly a score value counts that row as predicted spam (the `>=` boundary).

**Part 3: pandas and the threshold sweep (25 min)**

Create `analysis.py`.

8. Load the CSV with pandas. Add a boolean `is_spam` column and print the number of rows by `label` and by `lang`.
9. Use `pd.crosstab` to display the confusion matrix at threshold 0.5. Check it against Part 1.
10. Sweep thresholds from 0.10 to 0.90 in steps of 0.10. Build a DataFrame with `tp`, `fp`, `fn`, `tn`, precision, recall, F1 and accuracy per threshold. Print it.
11. Which threshold maximises accuracy, and which maximises F1? Write one sentence on whether they agree.

**Part 4: choose a threshold by cost (15 min)**

12. Add a `cost` column: `10 * fp + 1 * fn`. Which threshold on your 0.1-step grid has the lowest cost?
13. Repeat the sweep on a finer grid (steps of 0.05). Does the answer change? What does that tell you about how the threshold depends on the grid?
14. Find the best threshold for each cost ratio (cost of a false positive divided by cost of a false negative) of 1, 2, 5, 10 and 20. At which ratio does the best threshold change from the F1-like region to the very strict region?

**Part 5: slices and uncertainty (20 min)**

15. For your chosen threshold, compute a confusion matrix, precision, recall and the false positive rate separately for `en` and `mixed`. Add the Wilson interval for recall.
16. Among the ham emails, count false positives by `kind` at threshold 0.6. What do you notice?
17. Compute the ranking quality of the scores, ROC-AUC and average precision, overall and per `lang`, without a library: ROC-AUC is the share of (spam, ham) pairs where the spam has the higher score, counting ties as half.

**Part 6: report and release gate (15 min)**

18. Write `REPORT.md` (at most 250 words): the chosen threshold and why, the key numbers at that threshold, the slice finding, three limits of this evidence, and a recommendation (ship, ship with conditions, or do not ship).
19. Add a pytest `test_release_gate.py` that loads the data and asserts requirements taken from the product owner's statement, not from the numbers you saw: at your chosen threshold, false positives must be at most 2 of the ham emails, and recall on `en` must be at least 0.30. Make sure it passes, then explain in one sentence why the thresholds must come from requirements.

**Done when**

- `uv run pytest` passes, including the unit tests and the gate.
- `analysis.py` prints the threshold table, the cost column, the per-slice table and the AUC figures.
- `REPORT.md` states a threshold, the cost reasoning, the slice gap with its interval, three limits and a recommendation.
- You can explain why accuracy, F1 and cost chose different thresholds.
</div>

## Check your numbers

Use these to confirm your code before you read the solutions. At each threshold the counts are TP, FP, FN, TN:

| Threshold | TP | FP | FN | TN | Precision | Recall | F1 | Accuracy | Cost (10 FP + FN) |
|---|---|---|---|---|---|---|---|---|---|
| 0.5 | 15 | 6 | 5 | 30 | 0.714 | 0.750 | 0.732 | 0.804 | 65 |
| 0.6 | 14 | 3 | 6 | 33 | 0.824 | 0.700 | 0.757 | 0.839 | 36 |
| 0.8 | 5 | 0 | 15 | 36 | 1.000 | 0.250 | 0.400 | 0.732 | 15 |

The full 0.1-step table is in the solutions. ROC-AUC overall should be about 0.894 and average precision about 0.840.

## Solutions

<details markdown="1">
<summary>Show the solution for Parts 1 and 2</summary>

```python
# scoring.py
import csv
import math


def load(path: str) -> list[dict]:
    with open(path, newline="") as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        row["score"] = float(row["score"])
    return rows


def confusion(rows: list[dict], threshold: float) -> dict[str, int]:
    cm = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
    for row in rows:
        predicted_spam = row["score"] >= threshold
        actual_spam = row["label"] == "spam"
        if predicted_spam and actual_spam:
            cm["tp"] += 1
        elif predicted_spam:
            cm["fp"] += 1
        elif actual_spam:
            cm["fn"] += 1
        else:
            cm["tn"] += 1
    return cm


def metrics(cm: dict[str, int]) -> dict[str, float]:
    tp, fp, fn, tn = cm["tp"], cm["fp"], cm["fn"], cm["tn"]
    total = tp + fp + fn + tn
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {
        "accuracy": (tp + tn) / total if total else 0.0,
        "precision": precision,
        "recall": recall,
        "specificity": tn / (tn + fp) if tn + fp else 0.0,
        "f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
    }


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return 0.0, 1.0
    p = k / n
    denom = 1 + z * z / n
    centre = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (centre - half) / denom), min(1.0, (centre + half) / denom)


if __name__ == "__main__":
    rows = load("spam_results.csv")
    cm = confusion(rows, 0.5)
    print(cm)
    print({k: round(v, 3) for k, v in metrics(cm).items()})
```

```python
# test_scoring.py
import pytest

from scoring import confusion, load, metrics


@pytest.mark.parametrize("cm, expected", [
    ({"tp": 30, "fp": 20, "fn": 10, "tn": 140},
     {"accuracy": 0.85, "precision": 0.60, "recall": 0.75, "specificity": 0.875, "f1": 0.667}),
    ({"tp": 0, "fp": 0, "fn": 5, "tn": 15},
     {"accuracy": 0.75, "precision": 0.0, "recall": 0.0, "specificity": 1.0, "f1": 0.0}),
    ({"tp": 10, "fp": 0, "fn": 0, "tn": 90},
     {"accuracy": 1.0, "precision": 1.0, "recall": 1.0, "specificity": 1.0, "f1": 1.0}),
])
def test_metrics_known_answers(cm, expected):
    got = metrics(cm)
    for key, value in expected.items():
        assert got[key] == pytest.approx(value, abs=0.001)


@pytest.fixture(scope="module")
def rows():
    return load("spam_results.csv")


@pytest.mark.parametrize("threshold", [0.0, 0.5, 1.0])
def test_counts_sum_to_rows(rows, threshold):
    assert sum(confusion(rows, threshold).values()) == len(rows)


def test_threshold_boundary_is_inclusive():
    rows = [{"label": "spam", "score": 0.5}]
    assert confusion(rows, 0.5) == {"tp": 1, "fp": 0, "fn": 0, "tn": 0}


def test_known_counts_at_half(rows):
    assert confusion(rows, 0.5) == {"tp": 15, "fp": 6, "fn": 5, "tn": 30}
```

Running `python scoring.py` prints `{'tp': 15, 'fp': 6, 'fn': 5, 'tn': 30}` and accuracy 0.804, precision 0.714, recall 0.75, specificity 0.833, F1 0.732. The pytest file expects `spam_results.csv` in the folder you run it from.

</details>

<details markdown="1">
<summary>Show the solution for Parts 3, 4 and 5</summary>

```python
# analysis.py   (run with: uv run --with pandas python analysis.py)
import math

import pandas as pd

from scoring import wilson

df = pd.read_csv("spam_results.csv")
df["is_spam"] = df["label"] == "spam"
print(df["label"].value_counts().to_dict(), df["lang"].value_counts().to_dict())

df["predicted"] = (df["score"] >= 0.5).map({True: "spam", False: "ham"})
print(pd.crosstab(df["label"], df["predicted"], rownames=["actual"], colnames=["predicted"]))


def counts(data, threshold):
    pred = data["score"] >= threshold
    return {
        "tp": int((pred & data["is_spam"]).sum()),
        "fp": int((pred & ~data["is_spam"]).sum()),
        "fn": int((~pred & data["is_spam"]).sum()),
        "tn": int((~pred & ~data["is_spam"]).sum()),
    }


def sweep(data, thresholds, cost_fp=10, cost_fn=1):
    out = []
    for t in thresholds:
        c = counts(data, t)
        p = c["tp"] / (c["tp"] + c["fp"]) if c["tp"] + c["fp"] else 0.0
        r = c["tp"] / (c["tp"] + c["fn"]) if c["tp"] + c["fn"] else 0.0
        out.append({
            "threshold": t, **c,
            "precision": round(p, 3), "recall": round(r, 3),
            "f1": round(2 * p * r / (p + r), 3) if p + r else 0.0,
            "accuracy": round((c["tp"] + c["tn"]) / len(data), 3),
            "cost": cost_fp * c["fp"] + cost_fn * c["fn"],
        })
    return pd.DataFrame(out)


coarse = sweep(df, [round(0.1 * i, 1) for i in range(1, 10)])
print(coarse.to_string(index=False))
print("best accuracy:", coarse.loc[coarse["accuracy"].idxmax(), "threshold"])
print("best F1:      ", coarse.loc[coarse["f1"].idxmax(), "threshold"])
print("lowest cost:  ", coarse.loc[coarse["cost"].idxmin(), "threshold"])

fine = sweep(df, [round(0.05 * i, 2) for i in range(1, 20)])
print("lowest cost on 0.05 grid:", fine.loc[fine["cost"].idxmin(), "threshold"],
      "cost", fine["cost"].min())

for ratio in (1, 2, 5, 10, 20):
    table = sweep(df, [round(0.05 * i, 2) for i in range(1, 20)], cost_fp=ratio)
    best = table.sort_values(["cost", "threshold"], ascending=[True, False]).iloc[0]
    print("ratio", ratio, "best threshold", best["threshold"], "cost", best["cost"])

# slices at the chosen threshold
CHOSEN = 0.75
for lang, group in df.groupby("lang"):
    c = counts(group, CHOSEN)
    positives, negatives = c["tp"] + c["fn"], c["fp"] + c["tn"]
    lo, hi = wilson(c["tp"], positives)
    print(lang, c, "recall", round(c["tp"] / positives, 3), f"[{lo:.3f}, {hi:.3f}]",
          "FPR", round(c["fp"] / negatives, 3))

ham = df[~df["is_spam"]]
print("ham flagged at 0.6 by kind:", ham[ham["score"] >= 0.6].groupby("kind").size().to_dict(),
      "of", ham.groupby("kind").size().to_dict())


def ranking(data):
    pos = data.loc[data["is_spam"], "score"].tolist()
    neg = data.loc[~data["is_spam"], "score"].tolist()
    auc = sum((p > n) + 0.5 * (p == n) for p in pos for n in neg) / (len(pos) * len(neg))
    seen = hits = 0
    ap = 0.0
    for score, spam in sorted(zip(data["score"], data["is_spam"]), reverse=True):
        seen += 1
        if spam:
            hits += 1
            ap += hits / seen
    return round(auc, 3), round(ap / len(pos), 3)


print("overall AUC, AP:", ranking(df))
for lang, group in df.groupby("lang"):
    print(lang, "AUC, AP:", ranking(group))
```

Notes on the choices and on what you should see:

- Accuracy and F1 are both highest at 0.6 (accuracy 0.839, F1 0.757), while cost is lowest at **0.8** on the coarse grid (cost 15). The threshold the metrics call "best" depends on which mistake you charge for.
- The coarse 0.1-step table is:

| Threshold | TP | FP | FN | TN | Precision | Recall | F1 | Accuracy | Cost |
|---|---|---|---|---|---|---|---|---|---|
| 0.1 | 20 | 29 | 0 | 7 | 0.408 | 1.000 | 0.580 | 0.482 | 290 |
| 0.2 | 20 | 21 | 0 | 15 | 0.488 | 1.000 | 0.656 | 0.625 | 210 |
| 0.3 | 18 | 15 | 2 | 21 | 0.545 | 0.900 | 0.679 | 0.696 | 152 |
| 0.4 | 17 | 9 | 3 | 27 | 0.654 | 0.850 | 0.739 | 0.786 | 93 |
| 0.5 | 15 | 6 | 5 | 30 | 0.714 | 0.750 | 0.732 | 0.804 | 65 |
| 0.6 | 14 | 3 | 6 | 33 | 0.824 | 0.700 | 0.757 | 0.839 | 36 |
| 0.7 | 8 | 2 | 12 | 34 | 0.800 | 0.400 | 0.533 | 0.750 | 32 |
| 0.8 | 5 | 0 | 15 | 36 | 1.000 | 0.250 | 0.400 | 0.732 | 15 |
| 0.9 | 1 | 0 | 19 | 36 | 1.000 | 0.050 | 0.095 | 0.661 | 19 |

- On the finer 0.05 grid, **0.75** is cheapest (7 TP, 0 FP, 13 FN, cost 13), slightly better than 0.8 (cost 15). A coarse grid can miss the optimum. The cost curve is also flat near the bottom: 0.75 and 0.8 differ by 2 units on 56 emails, which is within what a different sample would change. Do not read precision into the exact value.
- Best threshold by cost ratio on the 0.05 grid (ties broken towards the higher threshold): ratio 1 gives 0.60 (cost 9), ratio 2 gives 0.60 (cost 12), ratios 5, 10 and 20 all give 0.75 (cost 13). The switch from the middle region to the strict region happens between ratio 2 and ratio 5. For ratio 1, a false positive and a false negative cost the same, so the cheapest threshold sits in the F1-like region.
- At 0.75 the slice results are: `en` TP 6 of 12 spam (recall 0.500, interval 0.254 to 0.746) and `mixed` TP 1 of 8 (recall 0.125, interval 0.022 to 0.471), with no false positives in either. The point estimates differ four-fold, but with 12 and 8 spam emails the intervals still overlap, so the gap is suggestive, not proven. At threshold 0.6 the gap is clearer: `en` recall 0.917 (11 of 12) versus `mixed` 0.375 (3 of 8), intervals 0.646 to 0.985 and 0.137 to 0.694, which barely overlap.
- At threshold 0.6, all 3 false positives are `newsletter` emails: 3 of 12 newsletters were hidden against 0 of 24 personal emails. That is a more actionable finding for the model team than any average.
- Ranking: overall ROC-AUC 0.894 and average precision 0.840. By language, `en` has ROC-AUC 0.951 (average precision 0.904) and `mixed` 0.771 (0.764): the model ranks mixed-language mail noticeably worse, which no threshold can fix.

</details>

<details markdown="1">
<summary>Show the solution for Part 6 and a sample report</summary>

```python
# test_release_gate.py
import pytest

from scoring import confusion, load

CHOSEN = 0.75
MAX_HAM_HIDDEN = 2          # from the product owner: hiding real email is the worst outcome
MIN_RECALL_EN = 0.30        # a floor, agreed with the product owner, not read off the results


@pytest.fixture(scope="module")
def rows():
    return load("spam_results.csv")


def test_few_real_emails_are_hidden(rows):
    assert confusion(rows, CHOSEN)["fp"] <= MAX_HAM_HIDDEN


def test_english_spam_recall_floor(rows):
    en = [r for r in rows if r["lang"] == "en"]
    cm = confusion(en, CHOSEN)
    recall = cm["tp"] / (cm["tp"] + cm["fn"])
    assert recall >= MIN_RECALL_EN, f"recall on English spam {recall:.2f}"
```

The gate passes at 0.75 (0 false positives; English recall 0.500 against a floor of 0.30). The thresholds come from requirements because a gate derived from the candidate's own numbers can never fail, so it cannot protect anyone. Note that 12 English spam emails make that recall number coarse (each email moves it by 0.083), which is a signal to ask for more data.

Sample `REPORT.md` (about 230 words):

> **Recommendation: do not ship on this evidence; ship with conditions if the conditions below are met.**
>
> **Threshold.** With a false positive costing 10 and a false negative 1, the lowest cost on a 0.05 grid is threshold 0.75: 0 real emails hidden, 7 of 20 spam caught, cost 13. Accuracy and F1 both prefer 0.60 (F1 0.757, accuracy 0.839, cost 36) because they treat the two mistakes as equal.
>
> **At 0.75.** Precision 1.00, recall 0.35, specificity 1.00. Thirteen of 20 spam emails still reach the inbox.
>
> **Slice finding.** Mixed-language mail is ranked worse (ROC-AUC 0.771 against 0.951 for English). At 0.6, spam recall is 0.375 for mixed-language and 0.917 for English; the intervals (0.14 to 0.69 and 0.65 to 0.99) barely overlap. At 0.75 it is 0.125 against 0.500. Newsletters are the main false-positive source at 0.6: 3 of 12 were hidden.
>
> **Limits.** (1) 56 emails and only 8 mixed-language spam: intervals are wide. (2) The threshold was tuned on this same data, so these numbers are optimistic. (3) The data is synthetic; real distributions and costs may differ.
>
> **Conditions.** Confirm on a sealed, larger sample with at least 100 spam per language group; review newsletter false positives; agree whether recall of 0.35 is acceptable to the business.

</details>
