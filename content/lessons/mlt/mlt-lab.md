<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Build the contract suite first, and prove it is green on the clean app. A suite that was never green cannot tell you anything about a bug.
- A red test is a symptom, not a diagnosis. One bug can fail several tests and one test can fail for several bugs, so collect evidence before you name a cause.
- Look in four places for every symptom: the model card, the split, a single prediction and a report (evaluate, validate or drift).
- Write each finding as a bug report with the request, the measured value, the expected value and the rule it breaks.
- Restart the app without lab bugs when you finish each round.

**Do this now:** Start your own copy of the app with no lab bugs, run `GET /api/ml/model` and write down `model_version`, `n_train`, `n_test` and `vocabulary_size`. These four values are your first baseline.
</div>

In this lab you are the QA engineer who signs off the defect triage model before it goes live. You first write a contract suite that encodes what lessons 2.5 to 2.11 taught: input validation, imputation, thresholds, slices, drift, the split, declared inputs and reproducibility. Then you restart your own copy of QA Shift with sets of planted bugs and work out, from evidence, which symptom belongs to which flag. You finish with bug reports a developer could act on.

By the end of this lab you can:

- Write a pytest contract suite for a classic ML service that is green on a known-good build
- Use the suite and targeted probes to separate several simultaneous ML defects
- Explain how two defects interact, and why a symptom does not always point at one cause
- Write ML bug reports with reproducible requests and measured values

**Time:** about 15 minutes reading, 150 minutes of practice.

## The scenario

The triage team wants the model to label incoming defect reports `high` or `low` severity, so the urgent ones are seen first. The model was approved with the numbers in the clean model card: test accuracy 0.80, holdout accuracy 0.855, holdout recall 0.842. A new build is ready. You do not trust it yet. Your job is to find out whether anything in the data checks, the training pipeline or the serving path is broken, and to say exactly what.

## Setup

You work against **your own local copy** of QA Shift, never a shared server, because you will restart it with lab bugs and retrain its model. Create a folder for your work inside the QA Shift project folder:

```text
mlt_lab/
  conftest.py
  test_triage_contract.py
  probe.py
  findings.md
```

Start the app with no lab bugs:

```bash
uv run qa-shift
```

To restart with a set of lab bugs, stop the app (Ctrl+C) and start it again with the variable set.

macOS and Linux:

```bash
QA_SHIFT_LAB_BUGS=ml_silent_coercion,ml_missing_default,ml_drift_skips_feature uv run qa-shift
```

Windows PowerShell:

```text
$env:QA_SHIFT_LAB_BUGS="ml_silent_coercion,ml_missing_default,ml_drift_skips_feature"
uv run qa-shift
Remove-Item Env:QA_SHIFT_LAB_BUGS
```

Run the last line after the round, before you start the app clean again. On macOS and Linux the variable set in front of the command applies to that command only; if you used `export` instead, run `unset QA_SHIFT_LAB_BUGS`.

Every restart goes back to the seed 42 model and an empty in-memory state, so the measured numbers below are the ones you should see.

<div class="exercise lab" markdown="1">
### Lab 3B · 150 min

#### Part A · Build the contract suite (40 min)

1. Write `mlt_lab/conftest.py`. It holds the base URL, a shared client and a known-good row:

```python
import httpx
import pytest

BASE = "http://127.0.0.1:8000"

GOOD = {"title": "Payment fails with error 500 at checkout", "component": "checkout",
        "language": "en", "reporter_type": "customer", "crash": True, "steps_count": 3,
        "affected_users": 1200}


def pytest_configure(config):
    config.addinivalue_line("markers", "retrain: calls POST /api/ml/train (replaces the active model)")


@pytest.fixture(scope="session")
def api():
    with httpx.Client(base_url=BASE, timeout=60) as client:
        yield client


@pytest.fixture(scope="session")
def card(api):
    return api.get("/api/ml/model").json()


@pytest.fixture
def good():
    return dict(GOOD)
```

2. Write `mlt_lab/test_triage_contract.py`. Each test encodes one rule from the module. Read each assertion and name the lesson it comes from before you run it.

```python
"""Contract suite for the QA Shift triage model. Green on the clean app."""
import math

import pytest

KEYS = ("accuracy", "precision", "recall", "f1")


# Input contract (lesson 2.5) -----------------------------------------------------------
@pytest.mark.parametrize("field, bad", [
    ("crash", "false"),
    ("affected_users", "1,200"),
    ("component", "payments"),
    ("language", "EN"),
    ("steps_count", 3.5),
])
def test_invalid_input_is_rejected(api, good, field, bad):
    good[field] = bad
    resp = api.post("/api/ml/predict", json=good)
    assert resp.status_code == 422, f"{field}={bad!r} accepted: {resp.text[:120]}"
    assert field in resp.json()["detail"]


def test_dirty_batch_fails_validation(api):
    rep = api.post("/api/ml/validate", json={"dataset": "batch_dirty"}).json()
    assert rep["passed"] is False
    assert rep["invalid_rows"] == 16
    assert rep["columns"]["crash"]["type"] == 2


# Serving path (lessons 2.8 and 2.11) -----------------------------------------------------
def test_missing_users_get_training_median(api, good):
    median = api.get("/api/ml/model/artefact").json()["numeric"]["affected_users"]["median"]
    del good["affected_users"]
    pred = api.post("/api/ml/predict", json=good).json()
    assert pred["imputed"] == {"affected_users": median}


def test_label_agrees_with_reported_threshold(api):
    out = api.post("/api/ml/predict/batch", json={"dataset": "holdout"}).json()
    t = out["threshold"]
    wrong = [p["id"] for p in out["predictions"]
             if (p["probability_high"] >= t) != (p["label"] == "high")]
    assert wrong == [], f"{len(wrong)} labels disagree with threshold {t}: {wrong[:5]}"


def test_card_matches_serving_path(api, card):
    served = api.post("/api/ml/evaluate", json={"dataset": "test"}).json()["overall"]
    for k in KEYS:
        assert served[k] == pytest.approx(card["test_metrics"][k], abs=0.005), k


# Slices (lesson 2.7) ----------------------------------------------------------------------
@pytest.mark.parametrize("dataset", ["holdout", "batch_stable"])
def test_every_language_meets_floor(api, dataset):
    rep = api.post("/api/ml/evaluate", json={"dataset": dataset, "slices": ["language"]}).json()
    low = {s["slice"]: s["accuracy"] for s in rep["slices"] if s["accuracy"] < 0.70}
    assert low == {}, f"{dataset}: slices below 0.70: {low}"


# Pipeline (lesson 2.11) -------------------------------------------------------------------
def test_split_is_disjoint_and_complete(api, card):
    split = api.get("/api/ml/split").json()
    assert not set(split["train_ids"]) & set(split["test_ids"])
    data = card["training_data"]
    assert data["n_train"] + data["n_test"] == data["n_rows"] == 600


def test_model_uses_only_declared_inputs(card):
    declared = set(card["inputs"]) | {"tok", "log_affected_users", "affected_users_missing"}
    for w in card["top_weights"]:
        base = w["feature"].split(":")[0].split("=")[0]
        assert base in declared, f"weight on undeclared input {w['feature']}"


def test_live_batch_rate_is_plausible(api):
    rate = api.post("/api/ml/predict/batch", json={"dataset": "batch_stable"}).json()["predicted_high_rate"]
    assert 0.2 <= rate <= 0.6, rate


# Drift (lesson 2.10) ----------------------------------------------------------------------
def recompute_psi(ref, cur, eps=1e-4):
    return sum((max(cur[k], eps) - max(ref[k], eps)) * math.log(max(cur[k], eps) / max(ref[k], eps))
               for k in ref)


def test_drift_psi_matches_its_own_shares(api):
    rep = api.post("/api/ml/drift", json={"dataset": "batch_drift"}).json()
    for f in rep["features"]:
        expected = recompute_psi(f["reference"], f["current"])
        assert f["psi"] == pytest.approx(expected, abs=0.01), f["feature"]
    assert rep["drift_detected"] is True


# Reproducibility (lesson 2.11) ------------------------------------------------------------
@pytest.mark.retrain
def test_same_seed_gives_same_model(api):
    a = api.post("/api/ml/train", json={"seed": 42}).json()
    b = api.post("/api/ml/train", json={"seed": 42}).json()
    assert a["seed"] == b["seed"] == 42
    assert a["sha256"] == b["sha256"]
```

3. Run it against the clean app from inside `mlt_lab`:

```bash
uv run --project .. pytest -q
```

    Measured: `16 passed` (pytest may also print warnings from packages installed in the project; they do not matter here). If anything fails on the clean app, fix your suite before you go on: a suite that is red on a good build is useless as an oracle. (`--project ..` tells uv to use the QA Shift environment one level up. If your folder is elsewhere, point `--project` at the QA Shift folder.)

4. Write `mlt_lab/probe.py`. Tests tell you that something broke; the probe prints the evidence you need to decide what:

```python
"""Evidence collector for Lab 3B. Read-only: it never retrains the model."""
import sys

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
ROW = {"title": "Payment fails with error 500 at checkout", "component": "checkout",
       "language": "en", "reporter_type": "customer", "crash": True, "steps_count": 3,
       "affected_users": 1200}

with httpx.Client(base_url=BASE + "/api/ml", timeout=60) as c:
    card = c.get("/model").json()
    td = card["training_data"]
    print("card", card["model_version"], "rows", td["n_rows"], "train", td["n_train"],
          "test", td["n_test"], "vocab", card["vocabulary_size"])
    print("top weights", [(w["feature"], w["weight"]) for w in card["top_weights"][:3]])
    split = c.get("/split").json()
    print("split overlap", len(set(split["train_ids"]) & set(split["test_ids"])))

    bad = c.post("/predict", json={**ROW, "crash": "false"})
    print("crash='false' ->", bad.status_code)
    no_users = {k: v for k, v in ROW.items() if k != "affected_users"}
    p = c.post("/predict", json=no_users).json()
    print("no affected_users -> imputed", p["imputed"], "p", p["probability_high"])

    batch = c.post("/predict/batch", json={"dataset": "holdout"}).json()
    t = batch["threshold"]
    off = [x for x in batch["predictions"] if (x["probability_high"] >= t) != (x["label"] == "high")]
    print("holdout labels inconsistent with threshold", t, ":", len(off))
    live = c.post("/predict/batch", json={"dataset": "batch_stable"}).json()
    print("batch_stable predicted_high_rate", live["predicted_high_rate"])

    ev = c.post("/evaluate", json={"dataset": "holdout", "slices": ["language", "affected_users"]}).json()
    o = ev["overall"]
    print("holdout acc", o["accuracy"], "precision", o["precision"], "recall", o["recall"])
    for s in ev["slices"]:
        print("  ", s["slice"], "n", s["n"], "acc", s["accuracy"], "recall", s["recall"])

    d = c.post("/drift", json={"dataset": "batch_drift"}).json()
    lang = next(f for f in d["features"] if f["feature"] == "language")
    print("batch_drift language psi", lang["psi"], lang["status"], "detected", d["drift_detected"])
    print("   reference", lang["reference"], "current", lang["current"])
```

5. Run `uv run --project .. python probe.py > clean.txt` on the clean app. Keep `clean.txt`: every round is compared with it. The clean run starts `card triage-lr-c4e73da0 rows 600 train 470 test 130 vocab 357` and shows `split overlap 0`, `crash='false' -> 422`, imputed `{'affected_users': 133.5}` and language PSI 0.4398 `major`.

#### Part B · Hunt the bugs (90 min)

For each round: restart the app with the round's flags, run the suite with `-m "not retrain"` (rounds 1 to 3) or with no filter (round 4), run the probe, and fill a table in `findings.md`:

| Symptom (test or probe line) | Clean value | Round value | Which flag, and why |
|---|---|---|---|

The rule of the game: for each flag in the round, name at least one symptom that **only** that flag explains, and say which other symptoms it shares with another flag. Do not open the answer key until your table is complete.

**Round 1 (25 min).** Flags: `ml_silent_coercion,ml_missing_default,ml_drift_skips_feature`. Three flags, ten red tests. Some tests fail for one flag, some for a combination.

**Round 2 (30 min).** Flags: `ml_train_test_overlap,ml_threshold_flip,ml_slice_gap`. Two of these are training-pipeline bugs and they change each other's symptoms. Compare the card's `n_train` with 470, and ask where the extra or missing rows came from. The datasets endpoint gives each row's language; the split endpoint gives the ids on each side.

**Round 3 (15 min).** Flag: `ml_label_leakage`. Explain why the holdout looks perfect and live traffic does not. Then run `POST /api/ml/drift` on `batch_stable` and read the `prediction` block as well as the features.

**Round 4 (10 min).** Flag: `ml_unseeded_training`. Run the full suite, including the `retrain` test. Then call `POST /api/ml/train` with `{"seed": 42}` twice yourself and compare `sha256`, `seed` and `test_metrics`. Your values will differ from your neighbour's: describe the property, not the numbers.

**Optional blind round (any time left).** Ask a partner to start your app with one to three `ml_*` flags of their choice while you look away, and not to tell you which. Do not open `/lab` or `GET /api/health`, which list the active flags in normal lab mode. Use only the suite and the probe, then name the flags with evidence and let your partner score you.

#### Part C · Report (20 min)

Write one bug report per flag you found, in this Jira-style template:

```text
Title:      [ML triage] <what is wrong, in user terms>
Component:  ML triage service, <training pipeline | serving path | data validation | drift check>
Build:      model_version <from the card>, lab flags <round>
Steps:      1. <exact request with body>
            2. <exact request with body>
Expected:   <value and the rule it comes from: API.md section or lesson>
Actual:     <measured value>
Evidence:   <test name that fails, probe line, second request that confirms>
Impact:     <who is affected and how: which slice, which reports, how many rows>
Notes:      <symptoms shared with other defects; what this report does not prove>
```

A good **Impact** line uses a slice number ("holdout recall for reports without `affected_users` falls from 0.882 to 0.294, 36 rows"), not an adjective.

**Done when**

- `pytest -q` shows 16 passed on the clean app, and `clean.txt` is saved
- Each of rounds 1 to 4 has a filled findings table with clean and round values for every red test
- Every flag in rounds 1 to 3 is named with at least one symptom only it explains
- You can explain the overlap and slice-gap interaction in round 2 with the numbers 297, 80 and 377
- Round 4 states the reproducibility property without relying on specific hashes
- There is one bug report per flag, each with exact requests and measured values
- The app is restarted with no lab bugs at the end
</div>

## Check your numbers

These were measured on QA Shift with seed 42. If yours differ in rounds 1 to 3, check that the app restarted with exactly the round's flags and that nothing retrained the model in between.

| Run | Suite result |
|---|---|
| Clean app | 16 passed |
| Round 1 (`-m "not retrain"`) | 10 failed, 5 passed, 1 deselected |
| Round 2 (`-m "not retrain"`) | 5 failed, 10 passed, 1 deselected |
| Round 3 (`-m "not retrain"`) | 4 failed, 11 passed, 1 deselected |
| Round 4 (full suite) | 1 failed (`test_same_seed_gives_same_model`), 15 passed |

## A note on the capstone

The ML triage model, its input validation and its drift check are three of the features that capstone mystery mode (`QA_SHIFT_MYSTERY=<seed>`) can hide defects in. This lab does not tell you, and the course never tells you, which defects any seed selects. What carries over is the method: a suite that is green on a known-good build, a probe that prints evidence, and findings written as reports.

## Solutions

<details markdown="1">
<summary>Round 1 answer key</summary>

The suite fails `test_invalid_input_is_rejected` for all five inputs, `test_dirty_batch_fails_validation`, `test_missing_users_get_training_median`, `test_card_matches_serving_path`, `test_every_language_meets_floor[holdout]` and `test_drift_psi_matches_its_own_shares`.

**`ml_silent_coercion`.** Only it explains the 200 responses to invalid input. `{"crash": "false"}` returns `high` with probability 0.981, the same as `"crash": true`: the string was coerced to true. `"1,200"` returns 200 with probability 0.5214 and an empty `imputed`, so the value silently became 0. `payments`, `EN` and `3.5` are accepted too. `POST /api/ml/validate` on `batch_dirty` reports 2 invalid rows (the two label problems) instead of 16, and zero type errors.

**`ml_missing_default`.** Only it explains `imputed` `{'affected_users': 0}` for a row with no `affected_users` (clean: 133.5, probability 0.9518; round: 0.5214). It also causes the back-to-back failure: the card still says test accuracy 0.8000 and recall 0.7547 (the pipeline imputes the median) while the served test numbers are 0.7923 and 0.7170. On holdout, the `affected_users=missing` slice (36 rows) drops to recall 0.2941 against 0.8824 clean, and overall holdout recall to 0.7105. The Spanish holdout slice falls to 0.6842, which fails the language floor: that is a side effect of this flag, not a language bug. The `affected_users=present` slice is unchanged at 0.8537, which tells you the damage is confined to rows with the field missing.

**`ml_drift_skips_feature`.** Only it explains a language PSI of 0.0 with status `stable` on `batch_drift` while the probe prints different shares (reference en 0.632, es 0.191, de 0.177; current en 0.32, es 0.265, de 0.415). Recomputing PSI from those shares gives 0.4398. `drift_detected` is false; `title_words` is still `moderate`.

Shared symptom: the 0.6842 Spanish slice could tempt you to blame a slice or drift bug. The probe settles it: language shares in the card are unchanged and the drop follows the missing-value slice.
</details>

<details markdown="1">
<summary>Round 2 answer key</summary>

The suite fails `test_label_agrees_with_reported_threshold`, `test_card_matches_serving_path`, both language floors and `test_split_is_disjoint_and_complete`. The probe shows `card triage-lr-1016e461 rows 600 train 377 test 130 vocab 210`.

**`ml_slice_gap`.** Training keeps only English rows. Evidence only it explains: the drift reference profile for language is `{'en': 1.0, 'es': 0.0, 'de': 0.0}`, so drift reports `major` for language even on `holdout` (PSI 3.644) and 6.3193 on `batch_drift`. The vocabulary shrinks from 357 to 210 words, the imputation median moves from 133.5 to 121.5 (the median of English rows), and slices fail: holdout Spanish 0.6579, `batch_stable` German 0.6531 and Spanish 0.6944, while holdout English rises to 0.9196.

**`ml_train_test_overlap`.** The split shows 80 ids on both sides, and `n_train + n_test` is 507, not 600. The interaction explains the 377: the clean split has 297 English rows in train and 80 English rows in test. The slice gap keeps the 297 English training rows, the overlap adds all test rows to training, and the slice gap again keeps only the 80 English ones. 297 + 80 = 377, and all 80 overlapping ids are English. With overlap alone you would see 600 train plus 130 test and 130 overlapping ids.

**`ml_threshold_flip`.** Only it explains 31 holdout predictions whose label disagrees with the reported threshold 0.4: for example H-0006 has probability 0.4855 and label `low`. Predictions are cut at 0.6 while the response says 0.4. It also explains the back-to-back failure: the card (pipeline, threshold applied correctly) says test recall 0.8868 and precision 0.7231; the serving path says 0.7547 and 0.8511. Holdout precision rises to 0.8286 and recall falls to 0.7632, the signature of a higher threshold.

Shared symptom: both language floors fail under the slice gap alone; the threshold flip lowers recall everywhere and makes them worse. The card-versus-serving difference comes from the flip, not from the overlap, because the card and the serving path use the same (overlapping) model.
</details>

<details markdown="1">
<summary>Round 3 answer key</summary>

The suite fails `test_missing_users_get_training_median`, `test_every_language_meets_floor[batch_stable]`, `test_model_uses_only_declared_inputs` and `test_live_batch_rate_is_plausible`.

The card's top weight is `sla_hours` at -5.323, while `inputs` lists only the seven real inputs: the card misdescribes its own model. A prediction without `sla_hours` shows `imputed` `{'affected_users': 133.5, 'sla_hours': 0}` and probability 0.9929. Holdout scores 1.0 on every metric and slice because holdout rows carry `sla_hours` like the training rows. `batch_stable`, like live traffic, has none: every row is predicted high (rate 1.0 against 0.405 clean), accuracy 0.36, and every language slice is between 0.31 and 0.39. Drift on `batch_stable` shows every feature stable but the `prediction` block reads PSI 5.3871, `major`, reference high rate 0.4319 against 1.0. `drift_detected` stays false, because it is computed from the input features only. Prediction drift is the alarm here.

Note what passes: the split check and the back-to-back check. Both code paths share the leaked model and both test rows carry `sla_hours`, so they agree perfectly. That is why the suite needs the declared-inputs test.
</details>

<details markdown="1">
<summary>Round 4 answer key</summary>

Only `test_same_seed_gives_same_model` fails. Two `POST /api/ml/train` calls with `{"seed": 42}` both report `"seed": 42` and return different `sha256` and `model_version` values; their `test_metrics` usually differ slightly too (in our runs test accuracy 0.8077 and 0.8). On the clean app both calls return `triage-lr-c4e73da0`. The defect is the false claim: the card records a seed that did not determine the model, so no approved model can be rebuilt. Note that the model at startup is also unseeded, so even the probe's `model_version` changes on every restart in this round.
</details>

<details markdown="1">
<summary>Example bug report (round 1)</summary>

```text
Title:      [ML triage] Missing affected_users is imputed as 0 at prediction time, not the training median
Component:  ML triage service, serving path
Build:      model_version triage-lr-c4e73da0, lab flags round 1
Steps:      1. POST /api/ml/predict with the GOOD row minus affected_users
            2. GET /api/ml/model/artefact, read numeric.affected_users.median
Expected:   imputed {"affected_users": 133.5} (docs/API.md: missing affected_users becomes the training median)
Actual:     imputed {"affected_users": 0}, probability_high 0.5214 (0.9518 with the median)
Evidence:   test_missing_users_get_training_median and test_card_matches_serving_path fail;
            card test recall 0.7547, served test recall 0.7170
Impact:     holdout reports without affected_users (36 of 200): recall 0.294 against 0.882;
            urgent defects with unknown reach are labelled low
Notes:      the model card is unchanged, so release metrics did not show it; the Spanish slice
            drop (0.684) is a side effect of this defect, not a separate language defect
```
</details>
