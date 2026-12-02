<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Test the pipeline, not only the model. Leakage, an overlapping split or an unseeded fit can make every metric look better than the model really is.
- A feature that is only known after the label is set (here `sla_hours`) is target leakage. The model looks perfect in testing and fails on live data.
- Treat the model card as a test oracle. Row counts must add up, the declared inputs must match the weights, and the same seed must give the same `sha256`.
- Compare the training pipeline's metrics with the serving path's metrics on the same rows (a back-to-back test). If they differ, there is training-serving skew.
- Know the normal spread before you call a change a regression. Ten seeds moved test accuracy only between 0.7923 and 0.8077.

**Do this now:** Call `GET /api/ml/model` and `POST /api/ml/evaluate` with `{"dataset": "test"}`. Check that the card's `test_metrics.accuracy` equals the served `overall.accuracy`. Then check that `n_train + n_test` equals `n_rows`.
</div>

The earlier lessons in this module tested the data that goes into the triage model and the predictions that come out. This lesson tests the machinery in between: the pipeline that loads, validates, splits, featurises, fits, evaluates and packages the model, and the separate code that serves it. Pipeline bugs are hard to see because they rarely crash. They change numbers, and they usually make the numbers look better.

By the end of this lesson you can:

- Detect target leakage from a data profile and from the model card
- Check that a train/test split is disjoint, complete and grouped so near-duplicates cannot cross it
- Prove that training is reproducible and measure the normal seed-to-seed spread
- Find training-serving skew with a back-to-back test between the model card and the serving path
- Review a model card as a test artefact and turn its fields into automated checks

**Time:** about 18 minutes reading, 90 minutes of practice (20 Core, 40 Applied, 30 Stretch).

## 1. Why this matters: three illustrative incidents

These are composites of common failures, not real company cases.

**The model that knew the answer.** A support team trained a ticket-priority model on their ticket export. Offline accuracy was 99%. In production it marked almost every ticket urgent. The export had a "response deadline" column that the support lead fills in after deciding the priority. The model had learnt to read the deadline, and live tickets have no deadline yet.

**The test set that was also the training set.** A fraud team refactored its data loader and accidentally fitted the model on the full dataset before evaluating on the "test" part. The release report showed a 6-point jump in recall, which was celebrated. A month later the live recall was back where it had been. Nobody had checked that the test ids were absent from the training ids.

**The retrain that nobody could reproduce.** An auditor asked a bank to rebuild the credit model that had been approved in March. The team ran the same script on the same data and got different weights and slightly different metrics. The random seed was read from a config key that had been renamed, so every run used a fresh seed. The approved model could not be explained or rebuilt.

None of these was a model problem. Each was a pipeline defect that a tester could have caught with a few cheap checks.

## 2. How the QA Shift pipeline works inside

The triage model is built by a fixed sequence of steps. The model card (`GET /api/ml/model`) lists every step with its row counts, so you can follow the data through the pipeline. On the clean app with seed 42 the card reports:

| Step | What it does | Measured on the clean app |
|---|---|---|
| `load` | Reads `defects.jsonl` | 600 rows out |
| `validate` | Applies the row schema; labels required | 600 in, 600 out, 0 rejected |
| `split` | Grouped split, 20% test | 470 train, 130 test |
| `featurize` | Vocabulary, one-hot categories, scalers, imputation values | 470 rows in, vocabulary 357 |
| `fit` | Logistic regression, mini-batch SGD, 40 epochs | 470 rows, 372 features, seed 42, final loss 0.183392 |
| `evaluate` | Metrics on the test split at threshold 0.4 | 130 rows, accuracy 0.8, F1 0.7547 |
| `package` | Hashes the artefact | `sha256` starting `c4e73da0` |

Three design decisions here prevent the bugs in the incidents above, and each is testable.

### 2.1 Labels and leakage

`defects` rows carry `sla_hours`, the response time the triage lead sets after deciding the severity. It is in the training file because the export included it, but it must never be a model input. You can see why with one query. This script counts rows by `sla_hours` and severity:

```python
from collections import Counter

import httpx

BASE = "http://127.0.0.1:8000"

rows = []
with httpx.Client(base_url=BASE, timeout=60) as c:
    for offset in (0, 500):
        page = c.get("/api/ml/datasets/defects", params={"offset": offset, "limit": 500}).json()
        rows += page["rows"]

table = Counter((r["sla_hours"], r["severity"]) for r in rows)
for (sla, sev), n in sorted(table.items()):
    print(f"sla_hours={sla:<3} severity={sev:<5} rows={n}")
```

Output:

```text
sla_hours=4   severity=high  rows=126
sla_hours=8   severity=high  rows=130
sla_hours=48  severity=low   rows=119
sla_hours=72  severity=low   rows=106
sla_hours=120 severity=low   rows=119
```

Every value of `sla_hours` maps to exactly one severity. A model allowed to see it needs nothing else. The validation report finds this automatically: `POST /api/ml/validate` with `{"dataset": "defects"}` passes but warns `target_leakage_risk`, with `single_field_accuracy` 1.0 and 5 distinct values for `sla_hours`. That warning is a question for a human ("is this field known at prediction time?"), not a verdict. A field can predict the label perfectly and still be legitimate, for example a sensor reading that physically causes the outcome. The test is about timing: is the value available at the moment the model has to decide?

### 2.2 A grouped split

Bundled titles come from templates, so many reports share a title. If one copy of "Login crashes on Chrome" sits in train and an identical copy sits in test, the test is partly a memory test. The pipeline therefore splits by group: the SHA-256 of `qa-shift-ml:` plus the normalised title and the component decides the side. Normalising means lower-casing and keeping only letter tokens of two or more characters, the same tokenizer the model uses. This script rebuilds the groups and checks that none crosses the split:

```python
import re
from collections import Counter

import httpx

BASE = "http://127.0.0.1:8000"


def norm(title: str) -> str:
    return " ".join(re.findall(r"[^\W\d_]{2,}", title.lower()))


rows = []
with httpx.Client(base_url=BASE, timeout=60) as c:
    for offset in (0, 500):
        rows += c.get("/api/ml/datasets/defects", params={"offset": offset, "limit": 500}).json()["rows"]
    split = c.get("/api/ml/split").json()

side = {i: "train" for i in split["train_ids"]} | {i: "test" for i in split["test_ids"]}
groups = Counter((norm(r["title"]), r["component"]) for r in rows)
repeated = {k for k, n in groups.items() if n > 1}
print("repeated title groups:", len(repeated))
straddle = set()
for key in repeated:
    sides = {side[r["id"]] for r in rows if (norm(r["title"]), r["component"]) == key}
    if len(sides) > 1:
        straddle.add(key)
print("groups on both sides of the split:", len(straddle))
```

Output on the clean app:

```text
repeated title groups: 133
groups on both sides of the split: 0
```

The 133 matches the `repeated_title_groups` count in the validation report for `defects`. Your check must use the same definition of "same title" as the system; Exercise 2.11 shows what happens when it does not.

### 2.3 Seeds and hashes

The fit starts from small random weights and shuffles the rows each epoch. The seed drives both. Same data, same seed and same code must give the same weights, and the `package` step hashes the canonical JSON of the artefact, so "same weights" becomes "same `sha256`". That gives you a one-line reproducibility oracle.

## 3. In depth: pipeline defects and what each one breaks

| Defect | What it looks like from outside | What it breaks | Cheapest check |
|---|---|---|---|
| Target leakage | Near-perfect offline metrics; a post-decision field among the top weights | Live performance collapses because the field is missing or unknown | Single-field accuracy per column; inputs declared vs weights used |
| Train/test overlap | Test ids also in train; row counts do not add up | Offline metrics inflated; overfitting hidden | Set intersection of `train_ids` and `test_ids` |
| Ungrouped split | Near-duplicate titles on both sides | Test measures memory, not generalisation | Rebuild groups, count groups that straddle |
| Dropped rows in a step | `rows_out` smaller than `rows_in` with 0 rejected | Silent loss of a slice (a language, a component) | Row counts per step; slice counts per step |
| Unseeded training | Same seed, different `sha256` | Results not reproducible, audits fail, regressions untraceable | Train twice with one seed, compare hashes |
| Training-serving skew | Card metrics differ from served metrics on the same rows | Live behaviour differs from what was tested and approved | Back-to-back: card `test_metrics` vs `POST /api/ml/evaluate` on `test` |

### 3.1 What the planted pipeline bugs look like

The app has four lab bugs in this area. These are the measured symptoms with seed 42. You will hunt them blind in Lab 3B, so treat this as the reference, not a spoiler.

**`ml_label_leakage`.** The model card's top weight becomes `sla_hours` (weight -5.323), while its `inputs` list still names only the seven real inputs. The card is wrong about its own model. Test and holdout accuracy are both 1.0, because both files carry `sla_hours`. On `batch_stable`, which like live traffic has no `sla_hours`, every row is predicted high (rate 1.0 against 0.405 clean) and accuracy falls to 0.36. A cosmetic typo report comes back `high` with `imputed` showing `sla_hours: 0`: the serving path fills the missing leaked field with 0, which the model reads as "4 hours or less, urgent".

**`ml_train_test_overlap`.** `GET /api/ml/split` returns test ids that are also train ids, and the card claims more train plus test rows than the 600 it loaded. With only this flag on, all 130 test ids are also train ids, the card says 600 train plus 130 test from 600 rows, and test accuracy rises from 0.80 to 0.90. The model did not improve; the exam leaked.

**`ml_unseeded_training`.** Two `POST /api/ml/train` calls with `{"seed": 42}` both report seed 42 but return different `sha256` values. In one of our runs the two calls gave `triage-lr-c92c7495` (test accuracy 0.8077) and `triage-lr-45d018b2` (0.8). Your values will differ, which is the point.

**Skew (`ml_missing_default`, from lesson 2.7).** The serving path fills a missing `affected_users` with 0 instead of the training median 133.5. The card is unchanged because the pipeline still imputes the median, so only a back-to-back test shows it (section 5.3).

### 3.2 Overfitting and underfitting are pipeline questions too

On the clean app, `POST /api/ml/evaluate` gives accuracy 0.9468 on `train`, 0.8000 on `test` and 0.8550 on `holdout`. A gap of about 15 points between train and test is a sign of some overfitting, which is normal for a model with 372 features and 470 rows. Underfitting would show as low and similar numbers on train and test. The test only means something if the split is clean: with overlap, the test set partly is the training set, the gap shrinks, and overfitting disappears from the report. That is why overlap checks come before any overfitting claim.

## 4. Misconception deep-dive: "better metrics mean a better model"

In ML pipelines a sudden improvement deserves more suspicion than a small regression, for three reasons.

First, the common pipeline defects all inflate metrics. Leakage gives the model the answer. Overlap gives it the exam paper. A loader that drops hard rows (for example everything not in English) makes the test easier. None of them reduces the offline numbers, so a "metrics must not go down" gate passes all of them.

Second, real improvements are small and explainable. The seed sweep in section 5.4 shows the clean model's test accuracy moving between 0.7923 and 0.8077 across ten seeds. A jump from 0.80 to 1.00, as with `ml_label_leakage`, is far outside anything a retrain or a small feature change should produce. Ask what changed before you celebrate.

Third, offline metrics are measured on data that looks like the training data. The real test is data the pipeline did not touch. With leakage on, holdout also scores 1.0, because holdout carries `sla_hours` too. Only `batch_stable`, which has no post-triage fields, exposes the defect. A good test plan always includes data shaped like live traffic, not just a held-out slice of the training export.

<div class="callout warn" markdown="1">
**Key idea.** Write an upper alarm as well as a lower gate. A release check that fails when accuracy rises by more than, say, five points over the last approved model, until someone explains why, catches leakage and overlap that a "must not drop" gate lets through. The five points is a team decision, not a law: set it from your own seed spread.
</div>

## 5. How to test it

### 5.1 Hard and soft properties

| Property | Hard or soft | Oracle |
|---|---|---|
| `train_ids` and `test_ids` are disjoint | Hard | Set intersection is empty |
| `n_train + n_test == n_rows`; each step's `rows_in` equals the previous `rows_out` | Hard | Arithmetic on the card |
| Weights only on declared inputs | Hard | Feature names in `top_weights` against `inputs` |
| Same seed gives same `sha256` | Hard | Hash equality |
| Card `test_metrics` equal served metrics on `test` | Hard (within rounding) | Back-to-back comparison |
| No single field predicts the label alone | Soft | Warning reviewed by a human |
| Train-test gap within the usual range | Soft | Compare with previous models |
| Metrics within the seed spread of the last approved model | Soft | Seed sweep baseline |

### 5.2 Review the model card like a requirements document

The CT-AI syllabus treats ML documentation review as a test activity, and lists what good documentation contains: identifiers and version, intended use and thresholds, dataset details, test dataset details and independence, measured performance. The QA Shift card has most of these as fields, which means you can review it by machine as well as by eye. For each field ask: is it present, is it consistent with the other fields, and is it consistent with the system's behaviour? The `inputs` list under `ml_label_leakage` is a good example: present, plausible, and false.

### 5.3 A back-to-back test between training and serving

The pipeline evaluates the model on the test split as it trains. The serving path (`POST /api/ml/evaluate`) runs the same rows through the prediction code users hit. They are separate code that share a schema, so they can disagree. Comparing them is a back-to-back test: one implementation acts as the pseudo-oracle for the other.

```python
import sys

import httpx

BASE = "http://127.0.0.1:8000"
if len(sys.argv) > 1:
    BASE = sys.argv[1]
KEYS = ("accuracy", "precision", "recall", "f1")

with httpx.Client(base_url=BASE, timeout=60) as c:
    card = c.get("/api/ml/model").json()
    served = c.post("/api/ml/evaluate", json={"dataset": "test"}).json()["overall"]
    train = c.post("/api/ml/evaluate", json={"dataset": "train"}).json()["overall"]
    holdout = c.post("/api/ml/evaluate", json={"dataset": "holdout"}).json()["overall"]

print("model", card["model_version"])
print(f"{'metric':<10}{'card':>8}{'served':>8}{'diff':>8}")
for k in KEYS:
    a, b = card["test_metrics"][k], served[k]
    print(f"{k:<10}{a:>8.4f}{b:>8.4f}{b - a:>+8.4f}")
print(f"train acc {train['accuracy']:.4f}  test acc {served['accuracy']:.4f}  holdout acc {holdout['accuracy']:.4f}")
```

On the clean app every difference is zero:

```text
model triage-lr-c4e73da0
metric        card  served    diff
accuracy    0.8000  0.8000 +0.0000
precision   0.7547  0.7547 +0.0000
recall      0.7547  0.7547 +0.0000
f1          0.7547  0.7547 +0.0000
train acc 0.9468  test acc 0.8000  holdout acc 0.8550
```

With `ml_missing_default` on (restart with `QA_SHIFT_LAB_BUGS=ml_missing_default` and other bugs off), the same script shows the skew. Measured with only that flag on:

```text
metric        card  served    diff
accuracy    0.8000  0.7923 -0.0077
precision   0.7547  0.7600 +0.0053
recall      0.7547  0.7170 -0.0377
f1          0.7547  0.7379 -0.0168
```

The differences are small because only 15 test rows have no `affected_users`. Recall on that slice drops from 0.4 to 0.0. A threshold of "differences above 0.005 fail" catches it; a dashboard that rounds to one decimal would not. Note also what this test cannot see: under `ml_label_leakage` both columns read 1.0 and the test passes, because the leaked field is present in the test rows for both code paths. Back-to-back testing finds disagreement, not shared mistakes. That is why you need the declared-inputs check as well.

### 5.4 Measure the seed spread

Before you can call a metric change a regression, you need the noise floor. We retrained the clean model with seeds 1 to 10 and evaluated each one:

| Measure | Min | Max | Mean | Std dev |
|---|---|---|---|---|
| Test accuracy (130 rows) | 0.7923 | 0.8077 | 0.8000 | 0.0073 |
| Holdout accuracy (200 rows) | 0.8500 | 0.8550 | 0.8540 | 0.0021 |
| Holdout recall | 0.8421 | 0.8553 | 0.8434 | 0.0042 |

On 130 test rows one row is 0.0077 of accuracy, so the whole seed spread is two rows either side. That is the scale at which this model's training noise operates. A change of 0.10 is not noise. A change of 0.008 might be.

Reproducibility itself is checked with two identical calls. On the clean app:

```bash
curl -s -X POST http://127.0.0.1:8000/api/ml/train -H "Content-Type: application/json" -d '{"seed": 42}'
curl -s -X POST http://127.0.0.1:8000/api/ml/train -H "Content-Type: application/json" -d '{"seed": 42}'
```

Both responses report `"model_version": "triage-lr-c4e73da0"` and seed 42. Training replaces the active model of your app instance, so finish with seed 42 or restart the app.

### 5.5 Automate it in pytest

```python
"""Pipeline contract tests for the QA Shift triage model (lesson 2.11)."""
import httpx
import pytest

BASE = "http://127.0.0.1:8000"
KEYS = ("accuracy", "precision", "recall", "f1")


@pytest.fixture(scope="module")
def api():
    with httpx.Client(base_url=BASE, timeout=60) as client:
        yield client


@pytest.fixture(scope="module")
def card(api):
    return api.get("/api/ml/model").json()


def test_split_has_no_overlap(api):
    split = api.get("/api/ml/split").json()
    overlap = set(split["train_ids"]) & set(split["test_ids"])
    assert not overlap, f"{len(overlap)} ids are in both train and test"


def test_row_counts_add_up(card):
    data = card["training_data"]
    assert data["n_train"] + data["n_test"] == data["n_rows"]
    steps = {s["step"]: s for s in card["pipeline"]}
    assert steps["validate"]["rows_out"] == steps["load"]["rows_out"]
    assert steps["featurize"]["rows_in"] == steps["split"]["train"]


def test_model_uses_only_declared_inputs(card):
    declared = set(card["inputs"])
    for w in card["top_weights"]:
        base = w["feature"].split(":")[0].split("=")[0]
        known = base in declared or base in {"tok", "log_affected_users", "affected_users_missing"}
        assert known, f"weight on undeclared input {w['feature']}"


def test_card_matches_serving_path(api, card):
    served = api.post("/api/ml/evaluate", json={"dataset": "test"}).json()["overall"]
    for k in KEYS:
        assert served[k] == pytest.approx(card["test_metrics"][k], abs=0.005), k


def test_prediction_does_not_need_post_triage_fields(api):
    row = {"title": "Typo in checkout button label", "component": "checkout", "language": "en",
           "reporter_type": "internal_qa", "crash": False, "steps_count": 2, "affected_users": 3}
    pred = api.post("/api/ml/predict", json=row).json()
    assert "sla_hours" not in pred["imputed"]
    assert pred["label"] == "low"


@pytest.mark.retrain
def test_same_seed_same_model(api):
    first = api.post("/api/ml/train", json={"seed": 42}).json()
    second = api.post("/api/ml/train", json={"seed": 42}).json()
    assert first["seed"] == second["seed"] == 42
    assert first["sha256"] == second["sha256"]
```

The `retrain` marker lets you skip the test that replaces the active model with `-m "not retrain"`. pytest warns about an unregistered marker; the `conftest.py` in Lab 3B registers it with a `pytest_configure` hook.

Measured results: on the clean app, 6 passed. With `ml_unseeded_training` only the last test fails. With `ml_label_leakage`, `test_model_uses_only_declared_inputs` fails on `sla_hours` and the typo report comes back with `imputed` `{'sla_hours': 0}`. With `ml_missing_default`, `test_card_matches_serving_path` fails. With overlap the first two tests fail. Each test points at one kind of defect, which is what makes a red result useful.

### 5.6 From Selenium and Cucumber

You already know these ideas under other names.

| Pipeline check | What you already do |
|---|---|
| Disjoint split | Keeping test data out of the fixtures the code under test was tuned on |
| Row counts per step | Reconciliation tests in ETL and batch jobs: records in equals records out plus rejects |
| Back-to-back card vs serving | Comparing a legacy system's output with its replacement on the same input file |
| Upper alarm on metrics | Treating a suddenly green flaky suite as suspicious until you know why |

A Cucumber scenario for the reproducibility rule reads naturally:

```gherkin
Feature: Reproducible triage model training
  Scenario: The same seed rebuilds the same model
    Given the defects dataset has not changed
    When I train the triage model with seed 42
    And I train the triage model with seed 42 again
    Then both models report seed 42
    And both models have the same sha256
```

One habit from UI automation to drop: retries. A flaky Selenium step is often retried until it passes. A model hash that differs between two runs must never be retried away. The difference is the finding.

### 5.7 CT-AI v2.0 link

This lesson supports AI-5.1.3 (data pipeline testing, including back-to-back testing of operational against training pipelines and configuration management reviews), AI-6.1.2 (reviewing ML model documentation), AI-6.1.8 (detecting overfitting and underfitting), AI-6.1.10 (back-to-back testing), AI-7.1.1 (ML development risks such as defective allocation of data to training and test sets and misreading stochastic training results) and AI-7.1.2 (deployment testing). Target leakage and seeds are not syllabus terms; they are the practical form of the "data allocation" and "stochastic nature of learning" risks in Chapter 7.

## 6. Common misconceptions

| Belief | Reality |
|---|---|
| "If the test set is separate, leakage is impossible." | Leakage is about features, not rows. `sla_hours` leaks through every split. |
| "Higher offline accuracy after a refactor is good news." | Leakage, overlap and dropped hard rows all raise offline metrics. Find the cause first. |
| "Random splits are fine for any dataset." | With repeated or templated items a random split puts copies on both sides. Group them. |
| "Setting a seed makes training reproducible." | Only if the code really uses it. Prove it: same seed, same hash. |
| "The model card is documentation, not something to test." | Every card field is a claim, and claims can be checked. |
| "Back-to-back agreement proves both paths are right." | It proves they agree. Shared defects, such as leakage present in both, agree perfectly. |

## 7. Interview questions

<details markdown="1">
<summary>Your model's offline accuracy jumped from 80% to 100% after a data refresh. What do you check first?</summary>

Leakage and overlap, before anything else. I would profile each column's single-field accuracy against the label and ask which fields are set after the label, check that the declared inputs match the weights the model uses, and intersect train and test ids. Then I would evaluate on data shaped like live traffic, without post-decision fields. A jump of that size is far outside normal seed variance, so I treat it as a defect until explained.
</details>

<details markdown="1">
<summary>What is training-serving skew and how do you test for it?</summary>

It is a difference between how features are computed or models applied at training time and at prediction time, usually because they are separate code. I test it back to back: send the same rows through the serving path and compare with the pipeline's own evaluation, metric by metric and ideally prediction by prediction, with a tight tolerance. I also check imputation values, scalers and the model version in both paths.
</details>

<details markdown="1">
<summary>Why group a train/test split, and how do you check the grouping?</summary>

Near-duplicate items on both sides turn the test into a memory test and inflate the metrics. I group by the same normalised key the system uses, then count groups whose members fall on both sides. The count must be zero. In QA Shift there are 133 repeated-title groups and none crosses the split.
</details>

## 8. Practice

<div class="exercise" markdown="1">
### Exercise 2.11 · Core · 20 min

1. Run the back-to-back script from section 5.3 against your clean app. Record the six numbers.
2. Run the grouping script from section 2.2. Confirm 133 groups and 0 straddling groups.
3. Change `norm` to `title.strip().lower()` and rerun. Explain in one sentence why the count changes and which definition the test should use.

### Exercise 2.11 · Applied · 40 min

1. Save the pytest file from section 5.5 and run it on the clean app; all 6 should pass.
2. Restart the app with `QA_SHIFT_LAB_BUGS=ml_label_leakage`. Run the suite with `-m "not retrain"`. Write down which tests fail and the failure messages.
3. Call `POST /api/ml/predict/batch` with `{"dataset": "batch_stable"}` and `POST /api/ml/evaluate` with `{"dataset": "holdout"}`. Explain why holdout looks perfect while the batch does not.
4. Restart without lab bugs.

### Exercise 2.11 · Stretch · 30 min

1. Write a seed-sweep script: train with seeds 1 to 5, evaluate `test` and `holdout` after each, then train seed 42 again. Report min, max and standard deviation.
2. Propose an "upper alarm" rule for the release gate based on your numbers, and say which planted bugs it would catch.

<details markdown="1">
<summary>Show answers</summary>

**Core.** Clean: card and served accuracy 0.8000, precision 0.7547, recall 0.7547, F1 0.7547, all differences 0; train 0.9468, test 0.8000, holdout 0.8550. With the simpler normalisation we measured 135 groups instead of 133, because digits and punctuation now distinguish titles that the model's tokenizer treats as the same. The test should use the system's own definition (letter tokens of 2+ characters), or it checks a different rule from the one the split applies.

**Applied.** With `ml_label_leakage`, `test_model_uses_only_declared_inputs` fails with "weight on undeclared input sla_hours" and `test_prediction_does_not_need_post_triage_fields` fails because `imputed` is `{'sla_hours': 0}`. The other three non-retrain tests pass: the split is fine and the card and serving path agree (both 1.0). `batch_stable` predicts high for all 200 rows (rate 1.0). Holdout scores 1.0 because holdout rows carry `sla_hours` like the training data; the batch, like live traffic, does not, so the model's only strong feature becomes 0, which it reads as urgent.

**Stretch.** Seeds 1 to 5 from our sweep: test accuracy 0.7923, 0.8, 0.7923, 0.8077, 0.8077; holdout 0.855 except seed 4 (0.85). Your numbers should match exactly, because training is seeded. A reasonable rule: fail when test accuracy rises more than 0.05 above the last approved model without a recorded reason. It catches `ml_label_leakage` (+0.20) and, on its own, `ml_train_test_overlap` (+0.10). It does not catch skew or unseeded training; those need their own tests.
</details>
</div>

## 9. Key takeaways

- Pipeline defects rarely crash. They change numbers, and leakage, overlap and dropped rows usually make them look better.
- Test timing for leakage: a field known only after the label is set must never be an input, however predictive it is.
- Split by group when items repeat, and check with the system's own normalisation that no group crosses the split.
- Same seed, same `sha256`. Measure the seed spread so you know what a real change looks like.
- Compare the pipeline's metrics with the serving path's on the same rows. Agreement proves consistency, not correctness.
- Review the model card as a set of testable claims.

Further reading: the CT-AI v2.0 syllabus, sections 5.1.3, 6.1.2, 6.1.8, 6.1.10 and chapter 7. In this course, lesson 16.2 covers versioning datasets and models and lesson 16.4 covers shadow and canary releases.
