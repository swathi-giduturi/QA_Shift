In this lab you score a spam classifier the way an AI QA engineer would: build the confusion matrix, compute the metrics in plain Python, repeat with pandas, then compare thresholds and write a recommendation. The data is small and made up (Illustrative), so you can check every number by hand.

## The data

Save this as `spam_results.csv` in your Phase 0 project. Each row is one email: its true label and the model's spam score (0.0 to 1.0).

```text
id,label,score
e01,spam,0.97
e02,spam,0.91
e03,ham,0.12
e04,ham,0.55
e05,spam,0.62
e06,ham,0.08
e07,ham,0.33
e08,spam,0.45
e09,ham,0.71
e10,ham,0.05
e11,spam,0.88
e12,ham,0.18
e13,ham,0.27
e14,spam,0.38
e15,ham,0.02
e16,ham,0.49
e17,spam,0.79
e18,ham,0.14
e19,ham,0.61
e20,ham,0.09
```

"ham" is the usual name for "not spam". Positive means spam.

<div class="exercise lab" markdown="1">
### Lab 3 · 90 min

**Part 1: plain Python (40 min)**

1. Create `metrics.py`. Write `load(path)` that reads the CSV with the `csv` module and returns a list of `(label, score)` tuples.
2. Write `confusion(rows, threshold)` returning a dict with `tp`, `fp`, `fn`, `tn`. An email is predicted spam when `score >= threshold`.
3. Write `scores(cm)` returning accuracy, precision, recall and F1. Guard against division by zero.
4. Print the four counts and four metrics at threshold 0.5.

**Part 2: tests (15 min)**

5. In `test_metrics.py`, add parametrized pytest cases for `scores()` using the guardrail numbers from exercise 2.3 (TP 30, FP 20, FN 10, TN 140) and an edge case where nothing is flagged.

**Part 3: pandas (15 min)**

6. Load the CSV with pandas. Add a `predicted` column at threshold 0.5 and use `pd.crosstab` to show the confusion matrix.

**Part 4: thresholds (20 min)**

7. Loop over thresholds 0.3, 0.4, 0.5, 0.6, 0.7 and 0.8. Print a table with precision, recall, F1 and accuracy for each.
8. Look at the accuracy column. Write two sentences on why accuracy alone would not help you choose.
9. The product owner says: "Hiding a real email is much worse than letting some spam through." Pick a threshold and justify it in three sentences, including what users will experience.

**Done when**

- `uv run pytest` passes.
- Your script prints the threshold table.
- You have a short written recommendation (a `README.md` in the lab folder is fine).
</div>

## Check your numbers

At threshold 0.5 you should get TP 5, FP 3, FN 2, TN 10, which gives accuracy 0.75, precision 0.62, recall 0.71 and F1 0.67 (rounded).

<details markdown="1">
<summary>Show a solution</summary>

```python
# metrics.py
import csv


def load(path: str) -> list[tuple[str, float]]:
    with open(path, newline="") as f:
        return [(row["label"], float(row["score"])) for row in csv.DictReader(f)]


def confusion(rows: list[tuple[str, float]], threshold: float) -> dict[str, int]:
    cm = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
    for label, score in rows:
        predicted_spam = score >= threshold
        actual_spam = label == "spam"
        if predicted_spam and actual_spam:
            cm["tp"] += 1
        elif predicted_spam:
            cm["fp"] += 1
        elif actual_spam:
            cm["fn"] += 1
        else:
            cm["tn"] += 1
    return cm


def scores(cm: dict[str, int]) -> dict[str, float]:
    tp, fp, fn, tn = cm["tp"], cm["fp"], cm["fn"], cm["tn"]
    total = tp + fp + fn + tn
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "accuracy": (tp + tn) / total if total else 0.0,
        "precision": precision,
        "recall": recall,
        "f1": f1,
    }


if __name__ == "__main__":
    rows = load("spam_results.csv")
    print(f"{'thr':>4} {'prec':>5} {'rec':>5} {'f1':>5} {'acc':>5}")
    for thr in (0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
        s = scores(confusion(rows, thr))
        print(f"{thr:>4} {s['precision']:>5.2f} {s['recall']:>5.2f} {s['f1']:>5.2f} {s['accuracy']:>5.2f}")
```

```python
# test_metrics.py
import pytest
from metrics import scores


@pytest.mark.parametrize("cm, expected", [
    ({"tp": 30, "fp": 20, "fn": 10, "tn": 140},
     {"accuracy": 0.85, "precision": 0.60, "recall": 0.75, "f1": 0.667}),
    ({"tp": 0, "fp": 0, "fn": 5, "tn": 15},
     {"accuracy": 0.75, "precision": 0.0, "recall": 0.0, "f1": 0.0}),
])
def test_scores(cm, expected):
    result = scores(cm)
    for key, value in expected.items():
        assert result[key] == pytest.approx(value, abs=0.001)
```

```python
# pandas version
import pandas as pd

df = pd.read_csv("spam_results.csv")
df["predicted"] = (df["score"] >= 0.5).map({True: "spam", False: "ham"})
print(pd.crosstab(df["label"], df["predicted"], rownames=["actual"], colnames=["predicted"]))
```

Accuracy is 0.75 at 0.3 to 0.5 and 0.80 at 0.6 to 0.8, so it barely moves while precision goes from 0.58 to 1.00 and recall from 1.00 to 0.43. If hiding real email is the worst outcome, 0.8 gives no false positives in this sample but lets 4 of 7 spam emails through; 0.7 is a reasonable compromise with one false positive. Twenty rows is far too few to decide in real life, so the recommendation should also ask for a bigger labelled sample.

</details>
