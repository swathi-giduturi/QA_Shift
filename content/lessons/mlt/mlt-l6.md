<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- A model is tested once and then meets new data every day. Drift testing checks whether that new data, or the meaning of the labels, has moved away from what the model learned.
- Data drift is a change in the inputs. Concept drift is a change in the right answer for the same inputs. Input statistics cannot see concept drift; only fresh labels can.
- The Population Stability Index (PSI) compares bucket shares between a reference and a batch. Below 0.1 is usually read as stable, 0.1 to 0.25 as moderate, 0.25 and above as major.
- Do not trust a drift report because it says "stable". Recompute one PSI from the shares it shows, and check it on a batch you know has drifted.
- Small batches produce large PSI values by chance. Decide a minimum batch size before you alert.

**Do this now:** Call `POST /api/ml/drift` with `{"dataset": "batch_drift"}` on your local app. Find the feature marked major, then recompute its PSI by hand from the `reference` and `current` shares in the response.
</div>

Every test you have run on the triage model so far used data from the same months as its training data. Production does not stay still. Customers in new countries arrive, a new release changes how people write reports, and the triage team changes its rules. This lesson shows how to detect those changes, how to test the drift detector itself, and why a calm prediction rate can hide a large shift underneath.

**By the end you can:**

- Tell data drift from concept drift and name the test that can see each one.
- Compute PSI by hand and check a drift report against your own calculation.
- Use the QA Shift drift endpoint on a stable and a drifted batch and read every number.
- Explain why prediction drift alone missed a major language shift in the bundled data.
- Write pytest checks that would catch a drift detector that silently skips a feature.

**Time:** about 20 minutes of reading and 90 minutes of practice (Core 20, Applied 40, Stretch 30).

## 1. Why this matters: three illustrative incidents

These are composites of common failures, not real company cases.

**The launch nobody told the model about.** A company launched in two new countries. Support tickets in two new languages arrived, the triage model had seen few of them, and severe reports in those languages started landing in the slow queue. The model's overall accuracy on the old dashboard looked fine for weeks, because the dashboard only refreshed when labels arrived, and those came a month late.

**The flat line.** A drift dashboard showed every feature green for six months. A tester recomputed one value by hand from the shares on the same screen and got a number thirty times larger. The detector had been comparing one feature with itself after a refactor. Nobody had ever fed it a batch that was known to have drifted.

**The policy change.** A finance team decided that every defect in the reporting module was now high severity, because reports feed invoicing. The inputs did not change at all. Every input drift check stayed green. Accuracy against the new labels fell by ten points, and only the team that compared predictions with fresh labels noticed.

## 2. How it works inside

### 2.1 Two kinds of drift

| Kind | What changed | Example in the triage model | Who can see it |
|---|---|---|---|
| Data drift (covariate shift) | The distribution of inputs | More German and Spanish reports after a launch | Input statistics, no labels needed |
| Prediction drift | The distribution of outputs | The share predicted `high` moves | Output statistics, no labels needed |
| Concept drift | The relationship between inputs and the correct label | Reporting defects are now `high` by policy | Only fresh labels compared with predictions |
| Label shift | The share of each label in reality | More real severe defects than before | Fresh labels |

The CT-AI syllabus frames the testing side as two approaches. **Static** drift testing compares statistics of the input data and the predicted outputs between a reference and the current data, for example with a Kolmogorov-Smirnov test, and needs no ground truth. **Dynamic** drift testing compares the model's predictions with current ground truth from user feedback, direct or indirect, against a threshold. The QA Shift drift endpoint is static; the evaluate endpoint on newly labelled batches is dynamic.

### 2.2 The Population Stability Index

PSI takes one feature, puts the reference values and the current values into the same buckets, and compares the shares:

`PSI = sum over buckets of (current - reference) x ln(current / reference)`

Each term is never negative: if the current share is bigger, both factors are positive; if it is smaller, both are negative. An empty bucket would make the logarithm undefined, so the app floors every share at 0.0001. Categorical features use one bucket per category plus `other`; numbers are binned (for example `affected_users` in decades plus `missing`, `title_words` in 1-4, 5-6, 7-8 and 9+).

The QA Shift reference is the training split of `defects` (470 rows), stored in the model artefact as `reference_profile`. The common reading of PSI, which the app uses, is below 0.1 stable, 0.1 to 0.25 moderate, 0.25 or more major. These cut-offs are an industry rule of thumb, not a statistical test, so treat them as defaults you may tune.

### 2.3 A worked example you can check

The `batch_drift` dataset holds 200 October reports from after the Spain and Germany launch. Its language shares, as the drift report shows them, against the training reference:

```python
import math

reference = {"en": 0.631915, "es": 0.191489, "de": 0.176596}
current = {"en": 0.32, "es": 0.265, "de": 0.415}

total = 0.0
for k in reference:
    r, c = reference[k], current[k]
    part = (c - r) * math.log(c / r)
    total += part
    print(f"{k}: ({c:.4f} - {r:.4f}) x ln({c:.4f}/{r:.4f}) = {part:.4f}")
print(f"PSI = {total:.4f}")
```

```text
en: (0.3200 - 0.6319) x ln(0.3200/0.6319) = 0.2122
es: (0.2650 - 0.1915) x ln(0.2650/0.1915) = 0.0239
de: (0.4150 - 0.1766) x ln(0.4150/0.1766) = 0.2037
PSI = 0.4398
```

English halved and German more than doubled. Each of those two buckets alone contributes about 0.2, and together they are well over the 0.25 line. The `other` bucket is 0 in both, so its term is 0.

### 2.4 The full report, stable and drifted

```python
import httpx

BASE = "http://127.0.0.1:8000"

for dataset in ("batch_stable", "batch_drift"):
    r = httpx.post(f"{BASE}/api/ml/drift", json={"dataset": dataset}, timeout=60).json()
    print(f"{dataset}: drift_detected={r['drift_detected']} major={r['major']} "
          f"moderate={r['moderate']}")
    for f in r["features"]:
        print(f"   {f['feature']:<15}{f['psi']:>8.4f}  {f['status']}")
    p = r["prediction"]
    print(f"   {'prediction':<15}{p['psi']:>8.4f}  {p['status']} "
          f"({p['reference_high_rate']} -> {p['current_high_rate']})")
```

```text
batch_stable: drift_detected=False major=[] moderate=[]
   component        0.0477  stable
   language         0.0285  stable
   reporter_type    0.0224  stable
   crash            0.0011  stable
   affected_users   0.0297  stable
   steps_count      0.0029  stable
   title_words      0.0289  stable
   prediction       0.0045  stable (0.4383 -> 0.405)
batch_drift: drift_detected=True major=['language'] moderate=['title_words']
   component        0.0426  stable
   language         0.4398  major
   reporter_type    0.0023  stable
   crash            0.0041  stable
   affected_users   0.0623  stable
   steps_count      0.0309  stable
   title_words      0.1235  moderate
   prediction       0.0045  stable (0.4383 -> 0.405)
```

Three things to notice:

- **The stable batch is quiet.** Every PSI is below 0.1; the largest is `component` at 0.0477. A detector that alarms here would be useless.
- **`title_words` moved too.** German titles in the training split average 4.72 words against 5.63 for English, because German packs meaning into compound words. More German reports means more short titles: the 1-4 word bucket grew from 0.2106 to 0.355, which gives the moderate 0.1235. A feature can drift as a side effect of another.
- **Prediction drift saw nothing.** The predicted-high rate went from 0.4383 on training rows to 0.405, PSI 0.0045, identical for both batches. If your only monitor were "share of severe predictions", you would have missed the launch completely.

### 2.5 Is the drift hurting? Ask the labels

Drift is a warning, not a defect. Whether it hurts is a dynamic question. The bundled batches were labelled later by triage, so you can evaluate them:

```python
import httpx

BASE = "http://127.0.0.1:8000"
for dataset in ("holdout", "batch_stable", "batch_drift"):
    r = httpx.post(f"{BASE}/api/ml/evaluate", json={"dataset": dataset, "slices": ["language"]},
                   timeout=60).json()
    langs = {s["slice"].split("=")[1]: (s["n"], s["accuracy"]) for s in r["slices"]}
    print(f"{dataset:<13} accuracy {r['overall']['accuracy']:.3f}  recall "
          f"{r['overall']['recall']:.3f}  " +
          "  ".join(f"{k} {acc:.3f} (n={n})" for k, (n, acc) in sorted(langs.items())))
```

```text
holdout       accuracy 0.855  recall 0.842  de 0.860 (n=50)  en 0.884 (n=112)  es 0.763 (n=38)
batch_stable  accuracy 0.855  recall 0.861  de 0.816 (n=49)  en 0.904 (n=115)  es 0.750 (n=36)
batch_drift   accuracy 0.845  recall 0.805  de 0.819 (n=83)  en 0.875 (n=64)  es 0.849 (n=53)
```

On this batch the model copes: accuracy 0.845 against 0.855, German at 0.819. Recall dropped from 0.861 to 0.805, which matters for a triage model whose job is to catch severe defects, and German, now the largest group, is below English. That is the realistic outcome of a drift investigation: no outage, but a specific slice to watch and a reason to collect more German training data. Lesson 2.7 explains why a slice of 50 rows has a wide confidence interval, so do not read a 0.04 gap as proven.

## 3. In depth: choices that change what a drift test can see

| Choice | Options | What it breaks if wrong |
|---|---|---|
| Reference data | Training split, a recent "good" window, last month | A training reference flags every seasonal change; a rolling reference slowly accepts a bad drift as normal |
| Statistic | PSI, Kolmogorov-Smirnov, chi-squared, Jensen-Shannon | PSI depends on bins; KS only works on ordered numbers; chi-squared depends on sample size |
| Binning | Fixed bins, quantile bins, categories plus `other` | Too few bins hide shifts inside a bin; too many make small batches noisy |
| Floor for empty buckets | 0.0001 here | Without a floor one new category gives infinity; with a large floor real new categories look small |
| Batch size | Per day, per 200 rows, per release | Small batches raise false alarms (measured below) |
| Thresholds | 0.1 and 0.25 by convention | Tighter thresholds mean alert fatigue; looser ones miss slow drift |
| Which features | All model inputs, plus derived ones such as title length | A skipped feature is a blind spot that still reports green |
| Prediction drift | Share predicted `high`, mean probability | Useful early signal, but can stay flat while inputs move (section 2.4) |
| Labels | Delay, sample size, who labels | Concept drift is invisible until labels arrive |

### 3.1 Small batches are noisy

The same stable population, cut into smaller batches:

```python
import httpx

BASE = "http://127.0.0.1:8000"
ml = httpx.Client(base_url=f"{BASE}/api/ml", timeout=60)
rows = ml.get("/datasets/batch_stable", params={"limit": 200}).json()["rows"]
for n in (20, 50, 100, 200):
    r = ml.post("/drift", json={"rows": rows[:n]}).json()
    top = max(r["features"], key=lambda f: f["psi"])
    print(f"first {n:>3} rows: drift_detected={r['drift_detected']!s:<5} "
          f"largest PSI {top['feature']} {top['psi']:.4f}")
```

```text
first  20 rows: drift_detected=True  largest PSI steps_count 0.6894
first  50 rows: drift_detected=False largest PSI steps_count 0.1440
first 100 rows: drift_detected=False largest PSI affected_users 0.0909
first 200 rows: drift_detected=False largest PSI component 0.0477
```

Twenty rows from a population that has not changed produced a "major" alarm. That is sampling noise, not drift. A minimum batch size is part of the drift requirement, the same way a minimum number of runs is part of a flaky-test policy.

### 3.2 A formal test the syllabus names

PSI is a rule of thumb. The two-sample Kolmogorov-Smirnov (KS) test is a statistical test for numeric features: it measures the largest gap D between the two cumulative distributions and compares it with a critical value. Here it is on title word counts, written without a statistics library so you can see the mechanics:

```python
import bisect
import math

import httpx

BASE = "http://127.0.0.1:8000"


def word_counts(name):
    rows = httpx.get(f"{BASE}/api/ml/datasets/{name}", params={"limit": 500}).json()["rows"]
    return sorted(len(r["title"].split()) for r in rows)


def ks(a, b):
    """Two-sample Kolmogorov-Smirnov statistic: the largest gap between the two CDFs."""
    return max(abs(bisect.bisect_right(a, v) / len(a) - bisect.bisect_right(b, v) / len(b))
               for v in set(a) | set(b))


train = word_counts("train")
for name in ("batch_stable", "batch_drift"):
    cur = word_counts(name)
    critical = 1.36 * math.sqrt((len(train) + len(cur)) / (len(train) * len(cur)))
    d = ks(train, cur)
    print(f"{name:<13} D={d:.4f}  critical(5%)={critical:.4f}  differs={d > critical}")
```

```text
batch_stable  D=0.0553  critical(5%)=0.1148  differs=False
batch_drift   D=0.1603  critical(5%)=0.1148  differs=True
```

Both methods agree: the stable batch is within noise and the drifted batch's title lengths differ. The 1.36 factor is the standard large-sample approximation for a 5% significance level; word counts have many ties, so treat the result as approximate. In real work you would use a library such as SciPy and check its current documentation.

## 4. Misconception deep-dive: "if the inputs have not drifted, the model is still fine"

Teams that install an input drift monitor often stop there. The monitor watches every feature, it is cheap and needs no labels, and green feels like safety. But the most damaging kind of drift does not touch the inputs at all.

Simulate the policy change from section 1. Take `batch_stable`, keep every input exactly as it is, and relabel every `reports` defect as high (an Illustrative rule change):

```python
import httpx

BASE = "http://127.0.0.1:8000"
FIELDS = ("title", "component", "language", "reporter_type", "crash", "steps_count",
          "affected_users", "severity")
ml = httpx.Client(base_url=f"{BASE}/api/ml", timeout=60)

rows = [{k: r[k] for k in FIELDS if k in r}
        for r in ml.get("/datasets/batch_stable", params={"limit": 200}).json()["rows"]]
# Illustrative policy change: every reports defect is now high severity.
relabelled = [{**r, "severity": "high"} if r["component"] == "reports" else r for r in rows]
changed = sum(a["severity"] != b["severity"] for a, b in zip(rows, relabelled))

for name, batch in (("old labels", rows), ("new policy", relabelled)):
    o = ml.post("/evaluate", json={"rows": batch}).json()["overall"]
    print(f"{name:<11} accuracy {o['accuracy']:.3f}  recall {o['recall']:.3f}  "
          f"actual high {o['actual_high_rate']:.3f}  predicted high {o['predicted_high_rate']:.3f}")
print("labels changed:", changed)

inputs = [{k: v for k, v in r.items() if k != "severity"} for r in relabelled]
d = ml.post("/drift", json={"rows": inputs}).json()
print("input drift detected:", d["drift_detected"],
      "largest PSI:", max(f["psi"] for f in d["features"]),
      "prediction PSI:", d["prediction"]["psi"])
```

```text
old labels  accuracy 0.855  recall 0.861  actual high 0.360  predicted high 0.405
new policy  accuracy 0.755  recall 0.670  actual high 0.470  predicted high 0.405
labels changed: 22
input drift detected: False largest PSI: 0.0477 prediction PSI: 0.0045
```

Twenty-two labels changed. Accuracy fell from 0.855 to 0.755 and recall from 0.861 to 0.670. Every static check stayed green, because the inputs and the predictions are byte-for-byte the same. Only the comparison with new labels saw it. The lesson for your test strategy: a static drift monitor is necessary and cheap, but you also need a labelled sample on a schedule (for example 100 triaged reports a week), evaluated against the model, with an agreed threshold on the metric that matters (recall here). Also ask the business to tell you about rule changes; a calendar of policy changes is a test oracle.

## 5. How to test it

You test drift in two directions: test the **data** for drift, and test the **detector** so its "stable" means something.

### 5.1 Hard and soft properties

| Property | Hard or soft | Check |
|---|---|---|
| Reported PSI equals PSI recomputed from the reported shares | Hard | Tolerance 0.001 |
| Status matches the thresholds | Hard | `stable` below 0.1, `moderate` below 0.25, else `major` |
| Every model input has a drift entry | Hard | Feature list equals the expected list |
| A known stable batch raises no alarm | Hard | `drift_detected` false on `batch_stable` |
| A known drifted batch raises the right alarm | Hard | `language` in `major` on `batch_drift` |
| Shares in each distribution sum to 1 | Hard | Within rounding |
| Recall on a newly labelled batch | Soft | Above an agreed floor, slice by language |
| No alarm on small batches below the minimum size | Policy | Batch size checked before alerting |

### 5.2 Test design technique

Use **known-answer batches**: a stable batch from the same population and a batch with a planted shift whose size you know. They work like the boundary values of a validation rule. Then add a **recomputation oracle**: the report shows its own reference and current shares, so you can recompute every PSI independently. That oracle catches detectors that are wrong for any reason, including the one this lesson's lab bug plants.

### 5.3 Configuration checks

- The drift report's `reference` should name the training split and `n_reference` should be 470 for the seed 42 model. A detector compared against the wrong reference measures the wrong thing.
- The thresholds in the report (`thresholds`: moderate 0.1, major 0.25) must match your monitoring documentation.
- `n_rejected` must be 0; rejected rows are not in the shares.
- The report's `model_version` must match the model card, since the reference profile is stored in the model artefact.

### 5.4 A pytest suite for the detector

Save as `tests/test_triage_drift.py`:

```python
import math
import os

import httpx
import pytest

BASE = os.environ.get("QA_SHIFT_URL", "http://127.0.0.1:8000")
EPS = 0.0001


def psi(reference: dict, current: dict) -> float:
    total = 0.0
    for bucket in reference:
        r, c = max(reference[bucket], EPS), max(current.get(bucket, 0.0), EPS)
        total += (c - r) * math.log(c / r)
    return total


def status(value: float) -> str:
    return "stable" if value < 0.1 else "moderate" if value < 0.25 else "major"


@pytest.fixture(scope="module")
def ml():
    with httpx.Client(base_url=f"{BASE}/api/ml", timeout=60) as c:
        yield c


@pytest.mark.parametrize("dataset", ["holdout", "batch_stable", "batch_drift"])
def test_reported_psi_matches_the_reported_shares(ml, dataset):
    report = ml.post("/drift", json={"dataset": dataset}).json()
    for f in report["features"]:
        expected = psi(f["reference"], f["current"])
        assert f["psi"] == pytest.approx(expected, abs=0.001), f["feature"]
        assert f["status"] == status(f["psi"]), f["feature"]


def test_stable_batch_raises_no_alarm(ml):
    report = ml.post("/drift", json={"dataset": "batch_stable"}).json()
    assert report["drift_detected"] is False
    assert max(f["psi"] for f in report["features"]) < 0.1


def test_language_shift_is_detected(ml):
    report = ml.post("/drift", json={"dataset": "batch_drift"}).json()
    assert report["drift_detected"] is True
    assert "language" in report["major"]
```

On the clean app: 5 passed.

Now restart your local app with `QA_SHIFT_LAB_BUGS=ml_drift_skips_feature` and run it again. Measured: 4 failed, 1 passed. The language entry shows PSI 0.0 and `stable` for every batch, while its `reference` and `current` shares still differ (en 0.631915 against 0.32 on `batch_drift`, which recomputes to 0.4398). `drift_detected` becomes false on `batch_drift`, and only `title_words` stays moderate. The one test that still passes is the stable-batch test: a detector that never fires always passes "no false alarm". That is why you need both known-answer directions.

Two more observations worth writing into a bug report. First, a moderate `title_words` alone does not set `drift_detected`, so the launch would go unflagged. Second, the recomputation test fails on `holdout` and `batch_stable` too (recomputed language PSI 0.0342 and 0.0285 respectively), which proves the detector is not computing the feature at all, rather than misjudging one batch.

### 5.5 From Selenium and Cucumber

A drift detector is a monitoring feature, and you test it the way you test any alerting rule: with inputs that must not fire it, inputs that must fire it, and a check that the number it shows is right. If you have tested a fraud alert or a low-stock alert with REST Assured, the pattern is the same; only the calculation is new.

```gherkin
Feature: Input drift monitoring for defect triage

  Scenario: A batch from the training population raises no alarm
    Given the drift reference is the training split of the current model
    When I check drift for the "batch_stable" dataset
    Then no feature has a PSI of 0.1 or more
    And drift is not detected

  Scenario: A language launch is detected
    When I check drift for the "batch_drift" dataset
    Then "language" is reported as major drift
    And each reported PSI matches the PSI recomputed from its shares
```

The second "Then" step is the one most teams leave out. In Selenium terms, it is the difference between asserting that a total is displayed and asserting that the displayed total equals the sum of the line items.

### 5.6 CT-AI v2.0 link

This lesson supports AI-6.1.7 (explain how drift testing is used on operational ML systems: data drift, concept drift, static and dynamic drift testing) and part of AI-5.1.4 (testing data representativeness, including monitoring operational data after deployment and comparing distributions with tests such as Kolmogorov-Smirnov). Codes were checked against the v2.0 syllabus PDF (release 2026/04/17). Lesson 15.3 applies the same ideas to drift in LLM applications.

## 6. Common misconceptions

| Belief | Reality |
|---|---|
| "Drift means the model is broken." | Drift is a change in data. Whether it hurts is answered by labelled evaluation. Here accuracy held at 0.845 under a major shift. |
| "Watching the prediction rate is enough." | The predicted-high rate stayed at 0.405 while language PSI was 0.4398. |
| "Green input drift means no problem." | Concept drift changes labels, not inputs. The policy simulation cut recall from 0.861 to 0.670 with every check green. |
| "PSI of 0.25 is a proven significant change." | It is a rule of thumb. Its meaning depends on bins and batch size; 20 stable rows scored 0.6894. |
| "A detector that never alarms is working." | It might skip a feature. Test it with a batch you know has drifted and recompute its numbers. |
| "Retraining fixes drift." | Retraining on drifted data without checking labels can bake a bad shift or a policy mistake into the next model. |

## 7. Interview questions

<details markdown="1">
<summary>What is the difference between data drift and concept drift, and how do you detect each?</summary>

Data drift is a change in the input distribution; you detect it statically by comparing input statistics with a reference (PSI, KS), no labels needed. Concept drift is a change in the correct output for the same input; you detect it dynamically by comparing predictions with fresh ground truth from labels or user feedback. Static checks cannot see concept drift.
</details>

<details markdown="1">
<summary>Your drift dashboard has been green for months. How do you test that it works?</summary>

Feed it a known stable batch and a batch with a planted shift of known size. Check that the first stays below the threshold, the second crosses it on the right feature, and that every displayed PSI equals the value recomputed from the displayed bucket shares. Also check that every model input appears in the report.
</details>

<details markdown="1">
<summary>A 20-row daily batch shows major drift on steps_count. What do you do before raising an incident?</summary>

Check the batch size against a minimum. Measured on this model, 20 rows from an unchanged population gave a PSI of 0.6894 on steps_count. Combine batches or use a statistical test that accounts for sample size, and only alert when the shift persists across a larger window.
</details>

<details markdown="1">
<summary>Why can the share of positive predictions stay flat while inputs drift heavily?</summary>

The shifted feature may carry little weight in the model, or changes in several features may cancel out. In the triage model the language mix moved a lot while the predicted-high rate stayed at 0.405. Monitor inputs and outputs separately, and slice outcomes by the drifted feature.
</details>

## 8. Practice

<div class="exercise" markdown="1">
### Exercise 2.10 · Core · 20 min

1. Run the report script from section 2.4. Confirm `language` 0.4398 and `title_words` 0.1235 on `batch_drift`.
2. Recompute the `title_words` PSI by hand from the four bucket shares in the response.
3. In one sentence, explain why `title_words` moved when the language mix changed.

### Exercise 2.10 · Applied · 40 min

1. Add the pytest suite from section 5.4 to your project. Run it on the clean app (expect 5 passed).
2. Restart your local app with `QA_SHIFT_LAB_BUGS=ml_drift_skips_feature`, run it again and write a bug report: title, steps, expected, actual (with the recomputed number), impact.
3. Add a test that every model input listed in the model card (except `title`, which appears as `title_words`) has an entry in the drift report.

### Exercise 2.10 · Stretch · 30 min

1. Pick a minimum batch size for alerting. Using the small-batch script from section 3.1, measure the largest PSI for batches of 20, 50, 100 and 200 rows taken from different offsets of `batch_stable` (not only the first rows), and justify your choice.
2. Design a concept drift test for the triage model: what labelled sample, how often, which metric, which threshold. Use the policy simulation in section 4 to show your test would catch a change like that.

<details markdown="1">
<summary>Show answers</summary>

Core 2: reference shares 0.210638, 0.542553, 0.231915, 0.014894; current 0.355, 0.465, 0.155, 0.025. The four terms sum to 0.1235.

Core 3: German titles are shorter on average (4.72 words in the training split against 5.63 for English), so a larger German share moves more titles into the 1-4 word bucket.

Applied 2: with the flag on, 4 of the 5 tests fail. The language PSI reads 0.0 and `stable` on every batch while its shares differ; recomputed it is 0.4398 on `batch_drift`, 0.0342 on `holdout` and 0.0285 on `batch_stable`. `drift_detected` is false on `batch_drift`. Impact: a major language shift after a launch is never reported.

Applied 3 hint: the drift features are `component`, `language`, `reporter_type`, `crash`, `affected_users`, `steps_count` and `title_words`.

Stretch 1 has no single right answer. A defensible answer says that 20 rows produced a false major alarm (0.6894) and 50 rows a false moderate one (0.144) in the measured run, so the minimum should be at least 100 rows, or alerts should need two consecutive windows.

Stretch 2 example: every week, sample 100 triaged reports, evaluate them, and alert when recall falls below an agreed floor (Illustrative: 0.80) in two consecutive weeks, sliced by language and component. The simulated policy change took recall to 0.670, so it would fire in the first week.
</details>
</div>

## 9. Key takeaways

- Data drift is visible in the inputs; concept drift is visible only against fresh labels. Plan for both.
- PSI is simple enough to recompute by hand. Do it, and make it a test: the bundled language shift is 0.4398.
- Prediction drift alone missed a major language shift in the bundled data; monitor inputs, outputs and labelled performance.
- Test the detector with known stable and known drifted batches; a detector that never fires passes half of your tests.
- Small batches are noisy. A minimum batch size is part of the requirement.

Further reading: the CT-AI v2.0 syllabus sections 5.1.4 and 6.1.7, and lesson 15.3 on drift detection in LLM applications.
