<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- A model is only as correct as the rows it receives. Write the data contract down as rules for each field: required, type, range, allowed values.
- Reject bad rows loudly. A 422 that names the field is a pass; a 200 for `"crash": "false"` is a defect, because the row was silently coerced.
- Test single values (missing, type, range) and whole datasets (counts, duplicates, outliers, label balance, leakage). A row can be valid while the dataset is not.
- Boundary value analysis works on ML inputs exactly as it does on forms: 0, 50 and 51 for `steps_count`.
- Check that the data looks like production (representativeness). Valid but unrepresentative data still trains a bad model.

**Do this now:** Send `POST /api/ml/predict` with a valid row, then the same row with `"crash": "false"`. Write down both status codes and the error text. You have just run your first data-contract test.
</div>

Most bugs in classic machine learning systems are not in the maths. They are in the data: a column that changed type, a category nobody expected, a number formatted for humans, a field that should never have been an input. This lesson teaches you to test the data contract of an ML service, the rules every row must follow, and to test whole datasets, using the QA Shift defect triage model.

By the end of this lesson you can:

- Write a data contract for an ML input as testable rules, and tell single-value constraints from multi-value constraints
- Read the QA Shift validation report (`POST /api/ml/validate`) and explain every number in it
- Design equivalence partitions and boundary values for model inputs and automate them in pytest
- Explain silent coercion, why it is worse than a crash, and how to catch it
- Check whether a batch of data represents the population the model will see

**Time:** about 20 minutes reading, 90 minutes of practice.

## 1. Why this matters: three illustrative incidents

These are composites of common failures, not real company cases.

**The string that was true.** An upstream service started sending `"crash": "false"` as a string after a library upgrade. The scoring service used a language where any non-empty string is truthy, so every report became a crash report. Nothing failed. The model's predicted-high rate climbed, triage leads complained about noise, and it took two weeks to trace it to one serializer setting.

**The thousands separator.** A CSV export from a support tool wrote affected users as `"1,200"`. The pipeline's parser returned 0 for anything it could not read. Large outages entered the model as zero-user incidents and were ranked low. The model was fine; its input was lying.

**The field from the future.** A dataset had a column `sla_hours`, filled in by the triage lead after the severity decision. A data scientist included it as a feature, offline accuracy was perfect, and in production, where the column did not exist yet, the model was useless. The validation report had warned about it. Nobody read the warnings.

All three are data-contract failures. A tester who checks the contract finds them before the model ever trains.

## 2. How it works inside: the contract and the report

### 2.1 The row schema

The QA Shift triage model predicts whether a defect report is high severity. Every endpoint that takes rows applies the same schema (from `docs/API.md`):

| Field | Rule |
|---|---|
| `title` | Required string, not blank, at most 300 characters |
| `component` | Required, one of `checkout`, `login`, `search`, `reports`, `mobile-app` |
| `language` | Required, one of `en`, `es`, `de` (exact, lower case) |
| `reporter_type` | Required, one of `customer`, `internal_qa`, `monitoring` |
| `crash` | Required JSON boolean |
| `steps_count` | Required integer 0-50 |
| `affected_users` | Integer 0-100,000,000, or null or absent (unknown, imputed) |
| `severity` | `"high"` or `"low"`, required where labels are needed |
| `sla_hours` | Optional, set after triage, must never be a model input |

Other fields are ignored and listed in `ignored_fields`. A row that breaks a rule is **rejected, never coerced**. That last sentence is the heart of the contract, and the thing you test hardest.

### 2.2 A worked example: probing the contract

Run this against your local app (`uv run qa-shift`). It sends one valid row and then changes one field at a time.

```python
import httpx

BASE = "http://127.0.0.1:8000"
GOOD = {"title": "Payment fails with error 500 at checkout", "component": "checkout",
        "language": "en", "reporter_type": "customer", "crash": True,
        "steps_count": 3, "affected_users": 1200}

with httpx.Client(base_url=BASE, timeout=30) as c:
    for change in ({}, {"crash": "false"}, {"affected_users": "1,200"},
                   {"component": "payments"}, {"language": "EN"}, {"steps_count": 3.5},
                   {"affected_users": None}, {"priority": "P1"}):
        r = c.post("/api/ml/predict", json={**GOOD, **change})
        body = r.json()
        print(change, r.status_code,
              body.get("label"), body.get("probability_high"), body.get("imputed"),
              body.get("ignored_fields"), body.get("detail"))
```

Output on the normal app:

```text
{} 200 high 0.981 {} [] None
{'crash': 'false'} 422 None None None None crash: crash must be true or false, got 'false'
{'affected_users': '1,200'} 422 None None None None affected_users: affected_users must be an integer or null, got '1,200'
{'component': 'payments'} 422 None None None None component: component must be one of ['checkout', 'login', 'search', 'reports', 'mobile-app'], got 'payments'
{'language': 'EN'} 422 None None None None language: language must be one of ['en', 'es', 'de'], got 'EN'
{'steps_count': 3.5} 422 None None None None steps_count: steps_count must be an integer, got 3.5
{'affected_users': None} 200 high 0.9518 {'affected_users': 133.5} [] None
{'priority': 'P1'} 200 high 0.981 {} ['priority'] None
```

Read it like a contract test report:

- Every invalid value gets 422 and the error names the field and the bad value. That is a good error: a developer can fix the caller without guessing.
- A null `affected_users` is allowed. The response says what was filled in: 133.5, the median of the training rows. Imputation is visible, so you can test it.
- An unknown field (`priority`) does not break the call; it is listed in `ignored_fields`. Silently ignoring it would hide a caller who thinks they are sending a feature.

### 2.3 The same probe with silent coercion

Now restart your local app with the lab bug that coerces instead of rejecting:

```bash
QA_SHIFT_LAB_BUGS=ml_silent_coercion uv run qa-shift
```

The same script prints (only the changed lines shown; the `affected_users: None` line is unchanged):

```text
{'crash': 'false'} 200 high 0.981 {} [] None
{'affected_users': '1,200'} 200 high 0.5214 {} [] None
{'component': 'payments'} 200 high 0.9739 {} [] None
{'language': 'EN'} 200 high 0.9802 {} [] None
{'steps_count': 3.5} 200 high 0.981 {} [] None
```

Look at what the model now believes. `"false"` produced exactly the same probability as `true` (0.981): the string was read as a crash. `"1,200"` dropped the probability from 0.981 to 0.5214, because the value became 0 users. An unknown component and an upper-case language were accepted and simply contributed nothing. Every response is a 200 with a plausible label. A test that only checks "status is 200 and label is high or low" passes all of them.

<div class="callout warn" markdown="1">
**Silent coercion is worse than a crash.** A crash is visible, gets a ticket and is fixed. A coerced value produces a confident, wrong prediction that looks exactly like a right one. In ML systems the absence of an error is not evidence of correct input.
</div>

### 2.4 The validation report

Single requests test the serving path. Datasets are tested with `POST /api/ml/validate`, which applies the same rules to every row and adds dataset-level checks. The `batch_dirty` dataset has 40 rows with planted problems:

```python
import httpx

BASE = "http://127.0.0.1:8000"
with httpx.Client(base_url=BASE, timeout=30) as c:
    rep = c.post("/api/ml/validate", json={"dataset": "batch_dirty"}).json()

print("rows", rep["n_rows"], "valid", rep["valid_rows"], "invalid", rep["invalid_rows"],
      "passed", rep["passed"])
for chk in rep["checks"]:
    print(f"  {chk['name']:<22} {chk['level']:<8} passed={chk['passed']}")
bad = {f: v for f, v in rep["columns"].items() if any(v.values())}
for field, counts in bad.items():
    print(f"  {field:<15} {counts}")
print("duplicate ids", rep["duplicates"]["ids"], "exact rows", rep["duplicates"]["exact_rows"])
print("labels", rep["labels"])
```

Output:

```text
rows 40 valid 24 invalid 16 passed False
  schema                 error    passed=False
  unique_ids             error    passed=False
  no_exact_duplicates    error    passed=False
  target_leakage_risk    warning  passed=True
  label_balance          warning  passed=True
  title           {'missing': 1, 'type': 0, 'range': 2, 'unknown': 0}
  component       {'missing': 0, 'type': 0, 'range': 0, 'unknown': 1}
  language        {'missing': 0, 'type': 0, 'range': 0, 'unknown': 2}
  reporter_type   {'missing': 1, 'type': 0, 'range': 0, 'unknown': 0}
  crash           {'missing': 0, 'type': 2, 'range': 0, 'unknown': 0}
  steps_count     {'missing': 0, 'type': 1, 'range': 0, 'unknown': 0}
  affected_users  {'missing': 11, 'type': 2, 'range': 2, 'unknown': 0}
  severity        {'missing': 1, 'type': 0, 'range': 0, 'unknown': 1}
duplicate ids ['DQ-0004', 'DQ-0006'] exact rows [[3, 37]]
labels {'counts': {'high': 20, 'low': 18, 'critical': 1}, 'high_share': 0.5128}
```

16 of 40 rows are invalid, 2 ids are used twice and rows 3 and 37 are identical. The 11 missing `affected_users` values are allowed (null means unknown) and do not make a row invalid; the 2 type errors (`"1,200"`, `"about 300"`) and 2 range errors (-5 and 1,500,000,000) do. `passed` is false because three error-level checks failed. Warnings never fail the report on their own.

Under `ml_silent_coercion` the same call reports `valid 38 invalid 2`: only the two label problems remain, and the `crash`, `steps_count`, `component` and `language` rows of the column table disappear. The report is not only wrong about the data; it is wrong about itself. Your oracle here is the planted count: you know `batch_dirty` contains at least 16 invalid rows, so any report below that is a defect in the validator.

## 3. In depth: kinds of constraints

The ISTQB CT-AI syllabus calls this **dataset constraint testing** and groups constraints by how many values they look at. The table maps each kind to the triage data.

| Constraint | Looks at | Triage example | What it catches | What it misses |
|---|---|---|---|---|
| Missing | One value | `title` required, `affected_users` may be null | Dropped columns, empty exports | Values that are present but wrong |
| Type | One value | `crash` is a JSON boolean | Serializer changes, strings for numbers | A correct type with a wrong meaning |
| Range | One value | `steps_count` 0-50, title up to 300 characters | Unit changes, sentinel values like -1 | Values in range but implausible together |
| Domain (allowed values) | One value | `language` in `en`, `es`, `de` | New categories, case changes | A valid category used for the wrong thing |
| Count | Many values | 600 rows, 487 with `affected_users` | Truncated loads, a missing-rate jump | Which rows are bad |
| Duplicate | Many values | `id` unique, no identical rows | Double ingestion, retries | Near-duplicates with new ids |
| Useful | Many values | `created_at` has 92 distinct values in 600 rows | Columns that are unique ids in disguise | Whether the column is legal to use |
| Outlier | Many values | `affected_users` p99 4,000, max 7,388 | Corrupt values, unit errors | Genuine rare events (do not auto-delete) |
| Comparison | Two attributes | High severity rows have `sla_hours` 4 or 8 | Inconsistent rows | Rules nobody wrote down |
| Correlate | Two attributes | Crash rows are more often high | Broken joins, shuffled columns | Causation |

### 3.1 Worked example: multi-value constraints in Python

The validation report covers missing, type, range, domain and duplicates. You often have to add the rest. This script loads all 600 training rows page by page and checks several multi-value constraints:

```python
import statistics
from collections import Counter

import httpx

BASE = "http://127.0.0.1:8000"


def load(c, name):
    rows, offset = [], 0
    while True:
        page = c.get(f"/api/ml/datasets/{name}", params={"offset": offset, "limit": 500}).json()
        rows += page["rows"]
        offset += len(page["rows"])
        if offset >= page["total"]:
            return rows


with httpx.Client(base_url=BASE, timeout=30) as c:
    rows = load(c, "defects")

n = len(rows)
users = [r["affected_users"] for r in rows if r.get("affected_users") is not None]
print("rows", n, "non-null affected_users", len(users))                      # count
print("distinct ids", len({r["id"] for r in rows}))                            # duplicate
print("distinct created_at share", round(len({r["created_at"] for r in rows}) / n, 3))  # useful
q = statistics.quantiles(users, n=100)
print("affected_users p50", statistics.median(users), "p99", round(q[98]), "max", max(users))  # outlier
high = Counter(r["crash"] for r in rows if r["severity"] == "high")
total = Counter(r["crash"] for r in rows)
print("high share | crash", round(high[True] / total[True], 3),
      "| no crash", round(high[False] / total[False], 3))                       # correlate
bad = [r["id"] for r in rows if r["severity"] == "high" and r["sla_hours"] > 24]
print("high rows with sla_hours over 24:", len(bad))                           # comparison
print("sla_hours by severity", sorted({(r["severity"], r["sla_hours"]) for r in rows}))
```

Output:

```text
rows 600 non-null affected_users 487
distinct ids 600
distinct created_at share 0.153
affected_users p50 124 p99 4000 max 7388
high share | crash 0.656 | no crash 0.364
high rows with sla_hours over 24: 0
sla_hours by severity [('high', 4), ('high', 8), ('low', 48), ('low', 72), ('low', 120)]
```

Two things deserve a tester's attention.

First, the median here is 124, but the model imputes 133.5. Both are correct: the model's median comes from the 470 training rows only, not from all 600. If you wrote a test that expects the imputed value to equal the median of the whole file, it would fail for a good reason. Always ask "the median of which rows?"

Second, the last line is a perfect separation: every high row has `sla_hours` 4 or 8, every low row 48 or more. A field that predicts the label on its own is either a superb feature or a leak. Here it is a leak, because the triage lead sets it after the severity is known. The validator flags this:

```python
import httpx

BASE = "http://127.0.0.1:8000"
with httpx.Client(base_url=BASE, timeout=30) as c:
    for name in ("defects", "holdout", "batch_stable"):
        rep = c.post("/api/ml/validate", json={"dataset": name}).json()
        print(name, "passed", rep["passed"], "warnings", rep["warnings"])
        for leak in rep["leakage"]:
            print("   ", leak["field"], leak["single_field_accuracy"], leak["distinct_values"])
        print("    missing_rate affected_users", rep["missing_rate"]["affected_users"],
              "repeated title groups", rep["duplicates"]["repeated_title_groups"])
```

```text
defects passed True warnings ['target_leakage_risk']
    sla_hours 1.0 5
    missing_rate affected_users 0.1883 repeated title groups 133
holdout passed True warnings ['target_leakage_risk']
    sla_hours 1.0 5
    missing_rate affected_users 0.18 repeated title groups 47
batch_stable passed True warnings []
    missing_rate affected_users 0.215 repeated title groups 48
```

The report passes with a warning. Whether the warning becomes a bug is a question for a human: "is `sla_hours` known at prediction time?" Lesson 2.11 shows what happens when a pipeline uses it anyway.

The 133 repeated-title groups are also a finding. Bundled titles come from templates, so the same title appears many times. If one copy lands in the training split and another in the test split, the test score is inflated. That is why the QA Shift split is grouped by title (lesson 2.11).

### 3.2 Batch endpoints: reject the row, keep the batch

For batch prediction the contract is different from single prediction: bad rows are listed and the rest are scored.

```python
import httpx

BASE = "http://127.0.0.1:8000"
GOOD = {"title": "Payment fails with error 500 at checkout", "component": "checkout",
        "language": "en", "reporter_type": "customer", "crash": True,
        "steps_count": 3, "affected_users": 1200}
rows = [GOOD, {**GOOD, "crash": "yes"}, {**GOOD, "title": "   "}, {**GOOD, "affected_users": -5}]

with httpx.Client(base_url=BASE, timeout=30) as c:
    out = c.post("/api/ml/predict/batch", json={"rows": rows}).json()

print("predicted", out["n_predicted"], "rejected", out["n_rejected"])
for r in out["rejected"]:
    print(r)
```

```text
predicted 1 rejected 3
{'index': 1, 'id': None, 'errors': ["crash: crash must be true or false, got 'yes'"]}
{'index': 2, 'id': None, 'errors': ['title: title must not be blank']}
{'index': 3, 'id': None, 'errors': ['affected_users: affected_users must be 0-100,000,000']}
```

Test both halves: rejected rows carry their index and errors, and `n_predicted + n_rejected` equals the rows sent. A batch endpoint that drops bad rows without listing them is the silent-coercion bug in another form.

### 3.3 Representativeness: valid is not the same as typical

A dataset can pass every constraint and still be the wrong data. Representativeness testing asks whether the training, test and live data come from the same population. Compare category shares, and use a formal test when you need one. A chi-square goodness-of-fit test compares observed counts with the counts you would expect if the batch had the training shares:

```python
from collections import Counter

import httpx

BASE = "http://127.0.0.1:8000"
LANGS = ("en", "es", "de")


def language_counts(c, name):
    counts, offset = Counter(), 0
    while True:
        page = c.get(f"/api/ml/datasets/{name}", params={"offset": offset, "limit": 500}).json()
        counts.update(r["language"] for r in page["rows"])
        offset += len(page["rows"])
        if offset >= page["total"]:
            return counts, offset


def chi_square(observed, n, expected_share):
    return sum((observed[k] - n * expected_share[k]) ** 2 / (n * expected_share[k]) for k in LANGS)


with httpx.Client(base_url=BASE, timeout=30) as c:
    ref_counts, ref_n = language_counts(c, "defects")
    ref = {k: ref_counts[k] / ref_n for k in LANGS}
    print("defects", {k: round(v, 3) for k, v in ref.items()}, "n", ref_n)
    for name in ("holdout", "batch_stable", "batch_drift"):
        counts, n = language_counts(c, name)
        print(name, {k: round(counts[k] / n, 3) for k in LANGS}, "n", n,
              "chi-square", round(chi_square(counts, n, ref), 1))
```

```text
defects {'en': 0.628, 'es': 0.213, 'de': 0.158} n 600
holdout {'en': 0.56, 'es': 0.19, 'de': 0.25} n 200 chi-square 12.6
batch_stable {'en': 0.575, 'es': 0.18, 'de': 0.245} n 200 chi-square 11.4
batch_drift {'en': 0.32, 'es': 0.265, 'de': 0.415} n 200 chi-square 116.0
```

With three categories the test has 2 degrees of freedom, and the 5% critical value is 5.99. All three batches exceed it. For 2 degrees of freedom the p-value is exactly e^(-x/2): 0.0018 for the holdout, 0.0033 for `batch_stable`, and about 6e-26 for `batch_drift`.

So is the holdout "unrepresentative"? Statistically, its German share (25% against 16%) is unlikely to be chance. Practically, the drift check in lesson 2.10 calls `batch_stable` stable (language PSI 0.0285) and `batch_drift` major (0.44). Both views are useful. A significance test answers "is there a difference?"; it does not answer "is the difference big enough to matter?" With enough rows, every tiny difference becomes significant. Agree with your team which measure gates a release and at what value, and write it down before you look at the numbers.

## 4. Misconception deep-dive: "a 200 means the input was fine"

Testers with API experience have a strong habit: 4xx means the client was wrong, 2xx means the request was handled. In ML serving the habit is dangerous, for three reasons.

1. **Models accept anything numeric.** A logistic regression multiplies numbers by weights. Give it 0 instead of 1,200 and it computes happily. There is no type system inside the model to complain.
2. **Unknown categories vanish.** One-hot encoding turns `component=payments` into a column that does not exist, so it contributes nothing. The prediction is the prediction for "no component", which is not a real case.
3. **Outputs always look plausible.** A probability between 0 and 1 and a label from the allowed set come back whatever went in. Your usual output assertions cannot see input damage.

The fix is to move the oracle to the input side. For every invalid partition, assert the rejection (status code, field named, nothing scored). For every allowed-but-special value, such as null `affected_users`, assert the documented handling (the `imputed` field shows 133.5). And for batches, reconcile counts: rows in equals rows predicted plus rows rejected.

## 5. From Selenium and Cucumber

You already test data contracts. You call them form validation.

| You know | In ML data testing |
|---|---|
| Field validation on a sign-up form | Row schema on `/api/ml/predict` |
| Equivalence partitions and boundary values for an age field | `steps_count` partitions: below 0, 0-50, above 50, non-integer |
| REST Assured: `statusCode(400)` plus a body check on the message | `422` plus `detail` naming the field |
| JSON schema validation on responses | Type and domain constraints on inputs |
| A Cucumber Scenario Outline with an Examples table | A pytest `parametrize` list of bad values |
| Database constraints (NOT NULL, UNIQUE, CHECK) | Missing, duplicate and range constraints on datasets |
| Test data that looks like production | Representativeness checks |

The Cucumber version of the contract reads naturally:

```gherkin
Feature: Defect triage input contract

  Scenario Outline: Invalid values are rejected, never coerced
    Given a valid defect report
    When I set "<field>" to <value> and request a prediction
    Then the response status is 422
    And the error names "<field>"

    Examples:
      | field          | value      |
      | crash          | "false"    |
      | affected_users | "1,200"    |
      | steps_count    | 51         |
      | language       | "EN"       |

  Scenario: Unknown affected users are imputed visibly
    Given a valid defect report without affected_users
    When I request a prediction
    Then the response shows affected_users imputed as 133.5
```

The one genuinely new idea is the dataset level. A form validates one submission; an ML pipeline must also validate the collection: counts, duplicates, distributions and leakage. There is no Selenium equivalent for "this column predicts the answer too well".

## 6. How to test it

### 6.1 Hard and soft properties

| Property | Kind | Check |
|---|---|---|
| Invalid value returns 422 naming the field | Hard | Exact assertion, every partition |
| Boundary values 0, 50, 0 and 100,000,000 accepted | Hard | Exact assertion |
| Null `affected_users` imputed with the training median, visibly | Hard | `imputed == {"affected_users": 133.5}` |
| Batch counts reconcile | Hard | `n_predicted + n_rejected == len(rows)` |
| `batch_dirty` reports at least the 16 planted invalid rows | Hard | Known-defect oracle |
| No field predicts the label alone | Soft | Warning reviewed by a human |
| Missing rate of `affected_users` near its usual level (0.18-0.22 in the bundled data) | Soft | Threshold agreed with the team |
| Language mix close to training | Soft | PSI or chi-square with an agreed limit |

### 6.2 Test design

Use the techniques you already know. For each field list the valid partitions, the invalid partitions and the boundaries. `steps_count` gives: valid 0-50; invalid below 0, above 50, non-integer, string, missing; boundaries -1, 0, 50, 51. Add one ML-specific partition per categorical field: **valid spelling, wrong case** (`EN`), because case handling is a classic coercion point.

### 6.3 Configuration checks

- The schema used for training and for serving must be the same. In QA Shift they share code; in many companies they do not. Compare them.
- The imputation value must come from training data, and be recorded in the model artefact (`GET /api/ml/model/artefact` holds the numeric scalers and imputation values).
- Warnings must go somewhere a person reads. A leakage warning in a log file nobody opens is the third incident in section 1.

### 6.4 A pytest contract suite

```python
import httpx
import pytest

BASE = "http://127.0.0.1:8000"
GOOD = {"title": "Payment fails with error 500 at checkout", "component": "checkout",
        "language": "en", "reporter_type": "customer", "crash": True,
        "steps_count": 3, "affected_users": 1200}


@pytest.fixture(scope="module")
def api():
    with httpx.Client(base_url=BASE, timeout=30) as c:
        yield c


def test_valid_row_is_accepted(api):
    r = api.post("/api/ml/predict", json=GOOD)
    assert r.status_code == 200
    assert r.json()["label"] in ("low", "high")


@pytest.mark.parametrize("field,value", [
    ("crash", "false"),            # type: string is not a boolean
    ("crash", 1),                  # type: 1 is not a JSON boolean
    ("affected_users", "1,200"),   # type: formatted number
    ("affected_users", -5),        # range: below 0
    ("affected_users", 100_000_001),  # range: one above the maximum
    ("steps_count", 51),           # range: one above the maximum
    ("steps_count", 3.5),          # type: not an integer
    ("component", "payments"),     # domain: unknown category
    ("language", "EN"),            # domain: case matters
    ("title", "   "),              # missing: blank
    ("title", "x" * 301),          # range: one over 300 characters
])
def test_invalid_value_is_rejected_with_the_field_named(api, field, value):
    r = api.post("/api/ml/predict", json={**GOOD, field: value})
    assert r.status_code == 422, f"{field}={value!r} was accepted: {r.text[:120]}"
    assert field in r.json()["detail"]


@pytest.mark.parametrize("field,value", [
    ("affected_users", 0), ("affected_users", 100_000_000),
    ("steps_count", 0), ("steps_count", 50), ("title", "x" * 300),
])
def test_boundary_values_are_accepted(api, field, value):
    assert api.post("/api/ml/predict", json={**GOOD, field: value}).status_code == 200


def test_missing_optional_value_is_imputed_with_the_training_median(api):
    row = {k: v for k, v in GOOD.items() if k != "affected_users"}
    body = api.post("/api/ml/predict", json=row).json()
    assert body["imputed"] == {"affected_users": 133.5}


def test_dirty_batch_fails_validation_with_type_errors_counted(api):
    rep = api.post("/api/ml/validate", json={"dataset": "batch_dirty"}).json()
    assert rep["passed"] is False
    assert rep["invalid_rows"] == 16
    assert rep["columns"]["crash"]["type"] == 2
```

Save it as `test_ml_data_contract.py` and run `uv run pytest -q test_ml_data_contract.py`. On the normal app: **19 passed**. With `QA_SHIFT_LAB_BUGS=ml_silent_coercion`: **12 failed, 7 passed**. Every invalid-value case fails, as does the `batch_dirty` check; the valid-row, boundary and imputation tests still pass. That pattern, all negative tests red and all positive tests green, is the fingerprint of coercion.

Note on `("crash", 1)`: in Python, `True == 1`, and some JSON libraries treat them alike. The contract says JSON boolean, so 1 must be rejected. Java testers know the same trap from autoboxing and from loose JSON mappers.

## 7. Common misconceptions

| Belief | Reality |
|---|---|
| "The model will cope with messy data." | It computes on whatever it gets. Messy input gives confident, wrong output. |
| "Status 200 with a valid label means the call worked." | Under coercion every call returns 200 with a valid label. Test the rejections. |
| "Validation passed, so the data is good." | Passed means no error-level rule failed. Warnings (like leakage) and representativeness are separate questions. |
| "Missing values are always errors." | Some are allowed and imputed. Test that the imputation is the documented value and that it is visible. |
| "Remove all outliers before training." | Some outliers are real, rare, important events. Flag them, investigate, then decide. |
| "A significant chi-square means the data is unusable." | With many rows, small differences are significant. Agree a practical threshold too. |

## 8. Interview questions

<details markdown="1">
<summary>What is silent coercion and why is it hard to detect with output checks?</summary>

The service converts an invalid input into a valid-looking value instead of rejecting it, for example `"false"` read as true or `"1,200"` read as 0. The model then returns a normal probability and label, so output assertions pass. You detect it with negative input tests that expect a rejection, with count reconciliation on batches, and by comparing the validator's error counts with a dataset whose defects you planted.
</details>

<details markdown="1">
<summary>Give two single-value and two multi-value constraints for a defect triage dataset.</summary>

Single-value: `steps_count` is an integer from 0 to 50; `language` is one of `en`, `es`, `de`. Multi-value: ids are unique across the dataset; the share of missing `affected_users` stays within an agreed band. A comparison constraint is another good answer: high-severity rows have `sla_hours` of 8 or less.
</details>

<details markdown="1">
<summary>A field predicts the label with 100% accuracy on its own. Is that good news?</summary>

Usually not. Ask when the field is known. If it is set after the label (like `sla_hours`, set after triage), it is target leakage: offline metrics look perfect and production predictions are useless because the field does not exist yet at prediction time. If it is truly known at prediction time, check how the labels were produced; they may have been derived from that field.
</details>

<details markdown="1">
<summary>How do you test whether test data is representative?</summary>

Define the population the model will serve, then compare the distributions of key features (category shares, numeric bins) between the dataset and real or expected production data, with a statistic such as chi-square, Kolmogorov-Smirnov or PSI and an agreed limit. Also check coverage of important sub-groups and edge cases, not just the averages.
</details>

## 9. CT-AI v2.0 link

This lesson supports the ISTQB CT-AI v2.0 objectives AI-5.1.5 (apply dataset constraint testing, the chapter's K3 objective), AI-5.1.1 (input data risks and mitigations), AI-5.1.4 (data representativeness) and part of AI-5.1.3 (data pipeline testing: validation rules and error handling in pipeline components). The hands-on objective HO-5.1.7 (perform input data testing) is what Lab 3B and the practice below do. The constraint names in section 3 follow the syllabus categories; read section 5.1.5 of the free syllabus for its own examples.

## 10. Key takeaways

- Write the data contract as rules per field and test each rule with partitions and boundaries.
- Rejection is the passing behaviour for bad input. A 200 on bad input is the defect.
- Validate datasets as well as rows: counts, duplicates, outliers, label balance, leakage.
- Imputed values must be documented, computed from training data and visible in responses.
- Representativeness is a separate question from validity, and statistical significance is a separate question from practical importance.

Further reading: the ISTQB CT-AI v2.0 syllabus, sections 5.1.1 to 5.1.5 (free from the ISTQB website), and the "Classic ML service" section of `docs/API.md`.

## 11. Practice

<div class="exercise" markdown="1">
### Exercise 2.5 · Core · 20 min

1. Run the probe script from section 2.2 against your local app.
2. Add four more cases of your own: `steps_count` -1, `reporter_type` missing, `title` of exactly 300 characters, and `crash` as `null`. Predict each status code before you run it.
3. Record which were accepted and which were rejected, with the error text.

<details markdown="1">
<summary>Show the answer</summary>

`steps_count` -1 returns 422 (range). A missing `reporter_type` returns 422 (required). A 300-character title returns 200: 300 is the boundary and is allowed; 301 is rejected. `crash: null` returns 422 with "crash is required": a null counts as missing, and only `affected_users` may be null. If you predicted any of these wrongly, reread the schema table: the spec, not your intuition, is the oracle.
</details>

### Exercise 2.5 · Applied · 40 min

1. Save the pytest suite from section 6.4 and run it: confirm 19 passed.
2. Restart your local app with `QA_SHIFT_LAB_BUGS=ml_silent_coercion` and run it again. Confirm 12 failed.
3. Add a batch test: send four rows (one valid, three invalid) to `/api/ml/predict/batch` and assert that `n_predicted + n_rejected == 4`, that each rejected entry has its `index`, and that the three invalid indices are exactly 1, 2 and 3.
4. Run the batch test against both app modes and write one sentence on what it adds to the single-row tests.
5. Restart your app without lab bugs when you finish.

<details markdown="1">
<summary>Show the answer</summary>

On the normal app the batch test passes. Under `ml_silent_coercion` the three invalid rows are scored, so `n_rejected` is 0 and the index assertion fails. The sentence: the batch test checks the reconciliation contract (nothing silently dropped or silently accepted), which a single-row test cannot see, and it is closer to how a nightly scoring job actually calls the model.
</details>

### Exercise 2.5 · Stretch · 30 min

1. Using the loader from section 3.1, write three multi-value constraints for `batch_stable`: the share of null `affected_users` must be at most 0.25, ids must be unique, and every `component` value must appear at least 20 times.
2. Run them. Then write the same three checks for `batch_drift` and compare.
3. Compute the language chi-square of `batch_stable` against `holdout` (instead of against `defects`). Is it above 5.99? What does that tell you about choosing the reference dataset?

<details markdown="1">
<summary>Show the answer</summary>

`batch_stable` has a null share of 0.215 (section 3.1 reports `missing_rate` 0.215), unique ids, and every component appears at least 35 times, so all three pass. `batch_drift` passes too (null share 0.125, smallest component 37). For step 3 the observed shares are very close (holdout en 0.56, es 0.19, de 0.25; batch_stable 0.575, 0.18, 0.245), so the statistic is 0.21, far below 5.99. The reference you choose decides the answer: against the June-August training data both later batches differ; against September data, October looks the same. A drift or representativeness test is only meaningful once you have written down which reference it uses and why.
</details>
</div>
