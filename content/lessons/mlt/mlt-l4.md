<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- A classifier outputs a probability. The threshold turns it into a decision, and the threshold encodes a business trade-off between missed defects and false alarms. Treat it as a requirement, not a tuning detail.
- Sweep the threshold and read precision, recall and cost at each value before you accept the one in production.
- Calibration asks whether "0.7" really means "high about 70% of the time". Check it with reliability bins, ECE and the Brier score, on enough rows.
- Test the contract every response must honour: the label equals "probability at or above the reported threshold". A threshold bug leaves ROC AUC, Brier and ECE unchanged.

**Do this now:** Call `POST /api/ml/predict/batch` with `{"dataset": "holdout"}` on your local app and count the rows whose `label` disagrees with `probability_high >= threshold`. On a correct app the count is 0.
</div>

Every binary classifier hides a single number that decides who gets help first: the threshold. The QA Shift triage model labels a defect report `high` when its probability is at least 0.4, not 0.5, because a missed high-severity defect costs more than a false alarm. This lesson shows how to test that choice, how to test whether the probabilities themselves can be trusted, and how to catch a bug where the response says one threshold and the code uses another.

**By the end you can:**

- Run a threshold sweep and choose a threshold from an explicit cost of each mistake
- Explain the cost ratio a threshold implies and spot a threshold that contradicts the stated priority
- Read reliability bins, recompute ECE and the Brier score, and say when they are too noisy to trust
- Write contract tests that catch a threshold mismatch that every threshold-free metric misses

**Time:** about 20 minutes reading, 90 minutes of practice.

<div class="callout tip" markdown="1">
**CT-AI v2.0 link.** Thresholds appear in the syllabus in three places: acceptance criteria for AI-based systems (AI-2.2.1), the model documentation checklist that lists thresholds under usage and functional performance (AI-6.1.2), and the example of algorithmic bias from a decision threshold in section 5.1.2. The metrics come from AI-3.3.1 and AI-6.1.3. **Calibration, ECE and the Brier score are not syllabus terms.** They are standard practice for probabilistic classifiers and are included here because the QA Shift API reports them, not because the exam asks about them. Checked against the v2.0 syllabus PDF dated 2026/04/17.
</div>

## 1. Why this matters: three illustrative incidents

These are composites of common failures, not real company cases.

**The release that improved accuracy and missed more outages.** A platform team moved its alert classifier's cut-off from 0.4 to 0.6 in a config refactor. Accuracy went up and the weekly report was green. Recall on critical alerts fell by ten points, and the next outage sat unescalated for forty minutes. The dashboard tracked accuracy only.

**The confidence score that meant nothing.** A loan pre-screen showed applicants "87% likely to be approved". Of the applicants shown 80-90%, about half were approved. The model ranked people well, so its AUC was excellent, but its probabilities were not calibrated. Customer complaints, not tests, found it.

**The threshold in two places.** The model card said 0.35. The service config said 0.5. The product spec said "flag anything the model is unsure about". Three teams each believed their number was the real one, and no test compared them.

All three are testable before release: a threshold sweep, a calibration check and a contract test that ties the label to the probability and the documented threshold.

## 2. How it works inside: from probability to decision

`POST /api/ml/predict` returns `probability_high` and `label`. The rule is simple: `label` is `high` when `probability_high >= threshold`, and `threshold` is 0.4 for this model. Lower the threshold and more rows become `high`: recall rises, precision falls. Raise it and the opposite happens.

### A threshold sweep

The script reads the labelled holdout rows, gets each row's probability from the batch endpoint, and recomputes the confusion matrix at eight thresholds. The cost column weights a missed high-severity defect (FN) at five times a false alarm (FP). **That 5:1 weighting is Illustrative**: it is an example a product owner might agree, not a QA Shift requirement.

```python
import httpx

BASE = "http://127.0.0.1:8000"
COST_FN, COST_FP = 5, 1  # Illustrative: a missed high-severity defect costs five false alarms

with httpx.Client(base_url=BASE, timeout=30) as c:
    rows = c.get("/api/ml/datasets/holdout", params={"limit": 500}).json()["rows"]
    preds = c.post("/api/ml/predict/batch", json={"dataset": "holdout"}).json()["predictions"]

assert [r["id"] for r in rows] == [p["id"] for p in preds]
y = [r["severity"] == "high" for r in rows]
p = [x["probability_high"] for x in preds]

print(" t    tp  fp  fn   tn  precision recall  cost")
for t in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8):
    tp = sum(a and b >= t for a, b in zip(y, p))
    fp = sum((not a) and b >= t for a, b in zip(y, p))
    fn = sum(a and b < t for a, b in zip(y, p))
    tn = len(y) - tp - fp - fn
    prec = tp / (tp + fp) if tp + fp else float("nan")
    print(f"{t:.1f} {tp:4} {fp:3} {fn:3} {tn:4}  {prec:9.3f} {tp / (tp + fn):6.3f} {COST_FN * fn + COST_FP * fp:5}")
```

Output on the clean app:

```text
 t    tp  fp  fn   tn  precision recall  cost
0.1   73  62   3   62      0.541  0.961    77
0.2   70  37   6   87      0.654  0.921    67
0.3   67  22   9  102      0.753  0.882    67
0.4   64  17  12  107      0.790  0.842    77
0.5   62   9  14  115      0.873  0.816    79
0.6   56   5  20  119      0.918  0.737   105
0.7   51   1  25  123      0.981  0.671   126
0.8   43   0  33  124      1.000  0.566   165
```

What the table tells a tester:

- **The production threshold, 0.4, is not the cheapest under a 5:1 weighting.** 0.2 and 0.3 both cost 67 against 77. That is not automatically a defect: it means the 5:1 weighting is not what the team agreed. It is a question to ask.
- **Moving from 0.4 to 0.6 trades 8 missed defects for 12 fewer false alarms.** Whether that is good depends entirely on the cost ratio.
- **Every row of the table comes from the same probabilities.** ROC AUC (0.934) is identical for all eight thresholds. It cannot tell you which threshold is right.

### The cost ratio a threshold implies

For a well-calibrated model, labelling a row `high` is the cheaper choice when the expected cost of missing it is larger than the expected cost of a false alarm: `p x C_FN > (1 - p) x C_FP`. Rearranged, the best threshold is `t = C_FP / (C_FP + C_FN)`.

| Agreed cost ratio C_FN : C_FP | Best threshold for a calibrated model |
|---|---|
| 1 : 1 | 0.50 |
| 1.5 : 1 | 0.40 |
| 3 : 1 | 0.25 |
| 5 : 1 | 0.167 |

So the production threshold of 0.4 says, in effect, "a missed high-severity defect costs one and a half false alarms". If the product owner believes the ratio is nearer 5:1, the threshold contradicts the stated priority. That is a requirements finding a tester can make with arithmetic, and it only holds if the probabilities are calibrated, which is the next section.

### Tune on one dataset, confirm on another

Choosing a threshold on the same rows you report on is optimistic. On the 130-row test split the cheapest 5:1 threshold is 0.2 (cost 29). Applied to holdout, 0.2 costs 67, while holdout's own best (0.25) costs 61. The gap is small here, but the habit matters: pick the threshold on one labelled set and report its cost on another, exactly as you would never tune a test and report its pass rate on the same run.

## 3. Calibration: can you read the probability as a probability?

A model is **calibrated** when, among all rows it scores about 0.7, about 70% are actually `high`. Ranking and calibration are different properties: a model can put every high row above every low row (perfect AUC) and still say 0.99 for rows that are high only 60% of the time.

`POST /api/ml/evaluate` returns `calibration`: ten equal-width bins, each with `n`, `mean_predicted` and `fraction_high`. The expected calibration error (ECE) is the row-weighted average of `|mean_predicted - fraction_high|`. The Brier score is the mean squared difference between the probability and the outcome (1 for high, 0 for low). Recompute both from the API so you know exactly what they mean:

```python
import httpx

BASE = "http://127.0.0.1:8000"

with httpx.Client(base_url=BASE, timeout=30) as c:
    overall = c.post("/api/ml/evaluate", json={"dataset": "holdout"}).json()["overall"]
    rows = c.get("/api/ml/datasets/holdout", params={"limit": 500}).json()["rows"]
    preds = c.post("/api/ml/predict/batch", json={"dataset": "holdout"}).json()["predictions"]

n = overall["n"]
print(f"{'bin':8} {'n':>3} {'mean_pred':>9} {'frac_high':>9} {'gap':>6}")
ece = 0.0
for b in overall["calibration"]:
    if b["n"] == 0:
        continue
    gap = abs(b["mean_predicted"] - b["fraction_high"])
    ece += b["n"] / n * gap
    print(f"{b['bin']:8} {b['n']:>3} {b['mean_predicted']:>9} {b['fraction_high']:>9} {gap:6.3f}")
print("ECE recomputed from bins:", round(ece, 4), " reported:", overall["ece"])

y = [1.0 if r["severity"] == "high" else 0.0 for r in rows]
brier = sum((x["probability_high"] - t) ** 2 for x, t in zip(preds, y)) / len(y)
base = sum(y) / len(y)
brier_base = sum((base - t) ** 2 for t in y) / len(y)
print("Brier recomputed:", round(brier, 4), " reported:", overall["brier"],
      " always-predict-the-base-rate:", round(brier_base, 4))
```

```text
bin        n mean_pred frac_high    gap
0.0-0.1   65    0.0475    0.0462  0.001
0.1-0.2   28    0.1451    0.1071  0.038
0.2-0.3   18    0.2353    0.1667  0.069
0.3-0.4    8    0.3412     0.375  0.034
0.4-0.5   10    0.4495       0.2  0.249
0.5-0.6   10    0.5604       0.6  0.040
0.6-0.7    9    0.6517    0.5556  0.096
0.7-0.8    9    0.7664    0.8889  0.123
0.8-0.9   12    0.8629       1.0  0.137
0.9-1.0   31    0.9484       1.0  0.052
ECE recomputed from bins: 0.0538  reported: 0.0538
Brier recomputed: 0.092  reported: 0.092  always-predict-the-base-rate: 0.2356
```

How to read it:

- **The extremes are trustworthy.** 65 rows scored below 0.1 and 4.6% of them were high; 31 rows scored above 0.9 and all were high.
- **The middle is where the decisions happen, and where the data is thinnest.** The 0.4-0.5 bin has 10 rows and only 2 were high, against a mean prediction of 0.45. That is the largest gap, and it sits right on the threshold. With 10 rows, though, the 95% interval for 2 of 10 runs from about 0.06 to 0.51, so this bin alone cannot prove miscalibration.
- **Brier needs a baseline.** 0.092 means nothing alone. A "model" that always predicts the base rate (38% high) scores 0.2356, so the triage model removes about 60% of that error.

### Why the test split looks worse calibrated

The model card's `test_metrics` report ECE 0.1131 on the 130-row test split, twice the holdout's 0.0538. The test split's bins hold 36, 12, 16, 13, 7, 10, 7, 6, 14 and 9 rows. With 6 or 7 rows in a bin, `fraction_high` can only take values in steps of about 0.15, so random gaps are large and ECE, which adds absolute gaps, is pushed upwards. ECE on small samples is biased high. Compare ECE values only on datasets of similar size, and prefer the Brier score (0.128 on test, 0.092 on holdout), which needs no bins.

## 4. In depth: threshold strategies and calibration measures

| Strategy | What it does | What it breaks or risks |
|---|---|---|
| One global threshold (QA Shift: 0.4) | Same rule for every row | Slices with different score distributions get different error rates |
| Cost-based threshold | `t = C_FP / (C_FP + C_FN)` on calibrated probabilities | Wrong if the model is miscalibrated or the costs are guesses |
| Per-slice thresholds | Separate cut-offs, for example per language | Can equalise recall but is a fairness decision in itself (the syllabus's algorithmic bias example); must be documented |
| Abstain band | Rows between, say, 0.3 and 0.6 go to a human | Needs capacity planning; the band's width is another requirement to test |
| Quota or top-k | Flag the top k% each day | Label meaning changes with volume; a quiet day still flags k% |
| Threshold in config | Changeable without retraining | The number in config, in the model card and in responses can drift apart |

| Calibration measure | What it measures | What it hides |
|---|---|---|
| Reliability bins | Gap between predicted and observed rate per bin | Noise in small bins; depends on the bin edges |
| ECE (10 equal-width bins) | Average absolute gap, weighted by rows | Biased high on small samples; can hide opposite errors at different levels |
| Brier score | Squared error of the probability, no bins | Mixes calibration with ranking quality; needs a base-rate comparison |
| ROC AUC | Ranking only | Nothing about calibration or the threshold |

## 5. The threshold that says 0.4 and cuts at 0.6

Restart your local app with `QA_SHIFT_LAB_BUGS=ml_threshold_flip`. Responses still report `threshold: 0.4`, but the code cuts at 1 minus that value, 0.6. Measured on seed 42:

| | Clean | `ml_threshold_flip` |
|---|---|---|
| Holdout accuracy | 0.855 | 0.875 |
| Holdout precision | 0.790 | 0.918 |
| Holdout recall | 0.842 | 0.737 |
| Holdout predicted-high rate | 0.405 | 0.305 |
| Holdout ROC AUC, Brier, ECE | 0.934, 0.092, 0.054 | 0.934, 0.092, 0.054 (unchanged) |
| `batch_stable` predicted-high rate | 0.405 | 0.305 |
| Model card `test_metrics.recall` | 0.755 | 0.755 (unchanged) |
| `evaluate` on `test`: recall | 0.755 | 0.585 |
| Holdout rows whose label contradicts `probability_high >= threshold` | 0 | 20 (probabilities 0.405 to 0.596) |

Read the symptoms in order of how easy they are to miss:

- **Accuracy went up.** A gate on accuracy alone would approve this release, as in the first incident.
- **Every threshold-free metric is unchanged.** AUC, Brier and ECE look only at probabilities, and the probabilities did not change.
- **The model card is unchanged.** The training pipeline uses the right threshold; only the serving path is wrong. The card says test recall 0.755 while `evaluate` on the same test split says 0.585. Two numbers for the same data that disagree are a defect in one of them.
- **Single responses contradict themselves.** Holdout row H-0001 on the clean app returns `probability_high` 0.5121 and `label` `high`. With the bug it returns:

```json
{"label": "low", "probability_high": 0.5121, "threshold": 0.4, "imputed": {}, "model_version": "triage-lr-c4e73da0"}
```

(`top_features` and `ignored_fields` omitted.) That single response is enough evidence for a bug report: the label breaks the rule the same response states.

## 6. Misconception deep-dive: "the threshold is a data science detail"

Many testers accept the threshold as an implementation choice, like a timeout value deep in a library. It is not. The threshold decides which customers are served first and which defects wait, so it is a product decision with a cost ratio behind it (section 2). The syllabus treats it that way: thresholds are on the checklist for reviewing ML model documentation, and its algorithmic bias example is a credit-score decision threshold.

Three consequences for testing:

1. **It needs a written requirement.** "Threshold 0.4 because a missed high-severity defect costs about 1.5 false alarms" can be reviewed and tested. "Threshold 0.4" cannot.
2. **It lives in several places.** The model card, the artefact, the service config and every response. Each copy is a place for drift, so compare them.
3. **It depends on calibration.** A cost-based threshold only means what it says if the probabilities are calibrated. If calibration drifts (lesson 2.10), the same threshold quietly encodes a different cost ratio.

## 7. How to test it

### Hard and soft properties

| Property | Hard or soft | Check |
|---|---|---|
| `label == "high"` exactly when `probability_high >= threshold` | Hard | Every row of every batch |
| Response `threshold` equals the model card's `threshold` | Hard | Exact equality |
| Rows just above the threshold come back `high` | Hard | Boundary rows from a batch |
| Calibration bin counts add up to `n` | Hard | Exact equality |
| ECE and Brier within agreed limits on a large dataset | Soft | Limit chosen with the dataset size in mind |
| The chosen threshold is near the cost-optimal one | Soft, reviewed | Sweep on one dataset, confirm on another |

### Test design: boundary value analysis on a probability

The threshold is a boundary like any other: test just below, at and just above it. You cannot set a row's probability directly, so harvest boundary rows from data: run a batch, keep rows with probabilities between 0.35 and 0.65, and assert the rule on each. This is how the contract test below found 20 contradicting rows on holdout under the bug.

### A pytest contract suite

```python
"""Threshold and calibration contract for the triage model. Run: uv run pytest -q test_threshold.py"""
import httpx
import pytest

BASE = "http://127.0.0.1:8000"
DATASETS = ["holdout", "batch_stable", "batch_drift"]


@pytest.fixture(scope="module")
def client():
    with httpx.Client(base_url=BASE, timeout=30) as c:
        yield c


@pytest.fixture(scope="module")
def card(client):
    return client.get("/api/ml/model").json()


@pytest.mark.parametrize("dataset", DATASETS)
def test_label_matches_probability_and_threshold(client, card, dataset):
    body = client.post("/api/ml/predict/batch", json={"dataset": dataset}).json()
    assert body["threshold"] == card["threshold"]
    wrong = [(p["id"], p["probability_high"], p["label"]) for p in body["predictions"]
             if (p["probability_high"] >= body["threshold"]) != (p["label"] == "high")]
    assert wrong == [], f"{len(wrong)} labels disagree with threshold {body['threshold']}"


def test_boundary_rows_follow_the_rule(client):
    # Rows whose probability sits between 0.4 and 0.6 are where a wrong cut-off shows.
    body = client.post("/api/ml/predict/batch", json={"dataset": "holdout"}).json()
    near = [p for p in body["predictions"] if 0.4 <= p["probability_high"] < 0.6]
    assert near, "no rows near the threshold: pick another dataset"
    assert all(p["label"] == "high" for p in near)


def test_calibration_is_acceptable_on_holdout(client):
    overall = client.post("/api/ml/evaluate", json={"dataset": "holdout"}).json()["overall"]
    assert overall["ece"] <= 0.10
    assert overall["brier"] <= 0.15
    total = sum(b["n"] for b in overall["calibration"])
    assert total == overall["n"]
```

Measured results: on the clean app, 5 passed. With `ml_threshold_flip`, 4 failed and 1 passed. The three parametrized contract tests report 20 (holdout), 20 (`batch_stable`) and 16 (`batch_drift`) contradicting labels, the boundary test fails, and the calibration test still passes, because calibration is a property of the probabilities, which the bug does not touch. That last pass is a lesson in itself: a suite of metric checks alone would have shipped this bug.

### From Selenium and Cucumber

| You already know | The ML equivalent |
|---|---|
| Boundary value analysis on a discount that starts at 100.00 | Rows just below and above probability 0.4 |
| Checking the UI shows the same price as the API returned | Checking `label` agrees with `probability_high` and `threshold` in the same response |
| A config value that differs between staging and production | The threshold in the model card, the config and the response |
| An assertion on a computed total | Recomputing ECE and Brier from bins and rows |

```gherkin
Feature: Triage decision contract

  Scenario Outline: The label follows the reported threshold
    Given the triage model card reports a threshold
    When I request batch predictions for the "<dataset>" dataset
    Then every prediction reports the same threshold as the model card
    And every prediction is "high" exactly when its probability is at or above that threshold

    Examples:
      | dataset      |
      | holdout      |
      | batch_stable |
      | batch_drift  |
```

## 8. Common misconceptions

| Belief | Reality |
|---|---|
| "The default threshold is 0.5." | Only by convention. 0.5 implies equal costs; this model uses 0.4 on purpose. |
| "Higher accuracy after a change means a better model." | The threshold bug raised accuracy from 0.855 to 0.875 while recall fell to 0.737. |
| "AUC covers the threshold." | AUC is threshold-free. It did not move under the bug. |
| "A probability of 0.9 means 90% likely." | Only if the model is calibrated. Check the reliability bins. |
| "ECE 0.11 on the test split means calibration is poor." | Small bins bias ECE upwards. Holdout, with more rows, gives 0.054. |
| "The model card's metrics describe production." | The card comes from the training pipeline. Serving bugs leave it unchanged. |

## 9. Interview questions

<details markdown="1">
<summary>How would you choose a threshold for a defect triage classifier?</summary>

Agree the relative cost of a missed high-severity defect and a false alarm with the product owner, check the model is reasonably calibrated, then sweep thresholds on one labelled dataset and pick the cheapest. Confirm the cost and the precision and recall on a second dataset, and document the threshold with its reason. Revisit it when calibration or the cost changes.
</details>

<details markdown="1">
<summary>Accuracy improved after a release but users complain more defects are missed. How is that possible?</summary>

If the release raised the effective threshold, the model predicts `high` less often: false alarms fall, so accuracy can rise when most rows are `low`, but recall on `high` falls. In the QA Shift example accuracy went from 0.855 to 0.875 while recall went from 0.842 to 0.737. I would check recall and the predicted-high rate, and whether labels agree with probabilities and the documented threshold.
</details>

<details markdown="1">
<summary>What is calibration and why should a tester care?</summary>

A calibrated model's probabilities match observed frequencies: of rows scored about 0.7, about 70% are positive. Testers care because users and downstream rules read the probability as a likelihood, and because a cost-based threshold only means what it says if the probabilities are calibrated. I check reliability bins, ECE and Brier on a large enough labelled set.
</details>

<details markdown="1">
<summary>Name a bug that every metric in a metrics dashboard misses.</summary>

A mismatch between the threshold the system reports and the one it applies, where the probabilities are unchanged. Threshold-free metrics stay identical and accuracy may even improve. Only a contract check on individual responses, label against probability and threshold, catches it directly.
</details>

## 10. Key takeaways

- The threshold is a requirement that encodes a cost ratio: `t = C_FP / (C_FP + C_FN)` for a calibrated model. 0.4 implies about 1.5:1.
- Sweep the threshold, choose it on one dataset and confirm it on another.
- Calibration and ranking are different. Check reliability bins, ECE and Brier, and remember ECE is biased high on small samples.
- Test the decision contract on every response. Threshold bugs leave AUC, Brier, ECE and even the model card unchanged.

Further reading: the ISTQB CT-AI v2.0 syllabus, sections 2.2.1 (acceptance criteria) and 6.1.2 (model documentation review); lesson 2.7 for slice metrics; lesson 16.3 for statistical gates in CI.

## 11. Practice

<div class="exercise" markdown="1">
### Exercise 2.8 · Core · 20 min

1. Run the sweep in section 2. Which threshold gives recall of at least 0.90 with the best precision?
2. What cost ratio does the production threshold of 0.4 imply for a calibrated model? Write one sentence a product owner could approve or reject.

<details markdown="1">
<summary>Show the answers</summary>

1. 0.2: recall 0.921, precision 0.654 (70 caught, 37 false alarms). At 0.3 recall is 0.882, below 0.90.
2. `0.4 = C_FP / (C_FP + C_FN)` gives `C_FN = 1.5 x C_FP`. Sentence: "Missing one high-severity defect is as bad as one and a half false alarms."
</details>

### Exercise 2.8 · Applied · 40 min

1. Restart your local app with `QA_SHIFT_LAB_BUGS=ml_threshold_flip`. Run the contract suite from section 7 and the calibration script from section 3.
2. Compare the model card's `test_metrics` with `POST /api/ml/evaluate` on `{"dataset": "test"}`.
3. Write a bug report: title, one request and response that proves it, expected and actual, impact in numbers. Then restart without lab bugs and confirm the suite passes.

<details markdown="1">
<summary>Show a solution</summary>

The suite: 4 failed, 1 passed (20, 20 and 16 contradicting labels; boundary test fails; calibration test passes). Calibration output is identical to the clean run: ECE 0.0538, Brier 0.092. The model card still shows test recall 0.7547; `evaluate` on `test` shows recall 0.5849, precision 0.8611, accuracy 0.7923.

Bug report title: "Triage labels use a different threshold from the one reported". Evidence: H-0001 returns `probability_high` 0.5121, `threshold` 0.4, `label` `low`. Expected `high`. Impact: holdout recall 0.842 to 0.737 (8 more missed high-severity defects out of 76); predicted-high rate 0.405 to 0.305. Note that accuracy rose, so accuracy-only monitoring would not alert.
</details>

### Exercise 2.8 · Stretch · 30 min

Choose a threshold on the `test` dataset (use `GET /api/ml/datasets/test?limit=500` and the batch endpoint) with the Illustrative 5:1 cost, using steps of 0.05. Then report its cost on `holdout` and compare with holdout's own cheapest threshold. Explain the difference in two sentences.

<details markdown="1">
<summary>Show what you should find</summary>

On `test` the cheapest threshold is 0.2 (cost 29). On `holdout`, 0.2 costs 67 while holdout's own best, 0.25, costs 61, and the production 0.4 costs 77. The threshold tuned on 130 rows is slightly off for new data because a sweep on a small set fits its noise; report cost on a dataset you did not tune on, and prefer larger tuning sets.
</details>
</div>
