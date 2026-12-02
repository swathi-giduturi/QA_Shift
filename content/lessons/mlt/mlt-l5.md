<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Robustness testing changes an input in a way that should not matter, or should matter in a known direction, and checks the prediction. You need no expected label, only a relation between two predictions.
- Count label flips per perturbation type. One overall robustness score hides the one perturbation that breaks the model.
- When a small change flips a label, read the per-feature contributions. They tell you which words or fields the model leans on, and whether that reliance is spurious.
- Test directional relations too: a crash or more affected users should never make a defect look less severe.
- A model that never flips under any perturbation is not automatically robust. Check that it is not ignoring its inputs.

**Do this now:** Call `POST /api/ml/robustness` on your local app with `{"dataset": "holdout"}`. Write down the perturbation with the most flips and the direction of those flips, then predict one of its example rows with and without the change.
</div>

A tester's first instinct with a classifier is to ask "is this prediction right?". Robustness testing asks a cheaper and often more revealing question: "does the prediction stay sensible when I change something that should not matter?". You do not need a labelled answer for that, only a rule about how two predictions relate. This lesson applies the idea to the QA Shift defect triage model and finds a real weakness in the clean model, not a planted bug.

**By the end you can:**

- Explain what adversarial examples, perturbations and metamorphic relations are, and how they differ.
- Run the QA Shift robustness endpoint and read flips by type and direction.
- Explain a label flip from the model's per-feature contributions, with arithmetic you can check.
- Write invariance and directional metamorphic tests in pytest, including one that documents a known weakness.
- Set an acceptance budget for robustness that a product owner can sign off.

**Time:** about 20 minutes of reading and 90 minutes of practice (Core 20, Applied 40, Stretch 30).

## 1. Why this matters: three illustrative incidents

These are composites of common failures, not real company cases.

**The polite customer.** A support-ticket classifier routed tickets by urgency. A browser extension started appending a standard sign-off to every ticket. Urgent tickets drifted into the normal queue for two weeks, because the sign-off contained words the model had learned from low-priority tickets. Nobody had tested "same ticket, extra boilerplate".

**The keyword that bought a downgrade.** An internal triage model read free-text titles. Engineers learned, without anyone planning it, that adding a certain phrase to a title got their defect labelled low, which kept it off the weekly incident review. The model was doing exactly what its training data taught it. The test suite only ever sent clean titles.

**The upgrade that fixed robustness.** After a retrain, a team's perturbation suite showed zero label flips for the first time. They celebrated. The new model had started using a field that was filled in after triage, so it ignored the title almost completely. The robustness numbers had improved because the model had stopped reading the text.

All three are testing gaps. The model behaved as trained; nobody had a test that changed an input on purpose and compared predictions.

## 2. How it works inside: why a small change can flip a label

### 2.1 The model is a sum of weights

The QA Shift triage model is logistic regression (lesson 2.2 introduced training; the model card lists the details). For one defect report it does three things:

1. Turns the inputs into features: one feature per known title word (`tok:payment`, `tok:in` and so on, 357 words), one-hot categories such as `component=checkout`, the `crash` flag, and two scaled numbers.
2. Multiplies each feature by its learned weight and adds everything up, plus a bias. The total is the **logit**, a number from minus to plus infinity.
3. Squashes the logit into a probability with the sigmoid function, `1 / (1 + e^-z)`. If `probability_high` is at least 0.4 (the operating threshold), the label is `high`.

The consequence for testing is direct. Adding a word the model knows adds that word's weight to the logit. Removing or misspelling a known word removes its weight. Words the model has never seen, such as `please` and `help`, are not in its vocabulary and change nothing. Upper-casing changes nothing either, because the tokenizer lower-cases every title.

### 2.2 The perturbations the app offers

`POST /api/ml/robustness` takes a dataset (default `holdout`, 200 labelled September reports), predicts every row, then predicts it again with a changed title and counts how often the label changes.

| Perturbation | What it does to the title | What a robust model should do |
|---|---|---|
| `upper` | Upper-cases the whole title | Never flip |
| `whitespace` | Adds leading, trailing and repeated spaces | Never flip |
| `punctuation` | Strips punctuation, then appends three exclamation marks | Almost never flip |
| `typo` | Swaps two adjacent letters inside one word of 4+ letters (random, driven by `seed`) | Rarely flip |
| `filler` | Appends a polite closing phrase | Never flip |
| `keyword_injection` | Appends a short parenthetical containing words common in cosmetic defect titles | Never flip a severe defect to low |

The first five are **accidental** perturbations: things real users do. The last is **adversarial**: a change chosen because it is likely to exploit what the model has learned.

### 2.3 A worked example you can run

Run the robustness report against your local app:

```python
import httpx

BASE = "http://127.0.0.1:8000"

report = httpx.post(f"{BASE}/api/ml/robustness", json={"dataset": "holdout", "seed": 1},
                    timeout=60).json()
print(report["model_version"], "rows:", report["n_rows"])
print(f"{'perturbation':<18}{'flips':>6}{'rate':>8}{'high->low':>11}{'low->high':>11}")
for r in report["results"]:
    print(f"{r['perturbation']:<18}{r['flips']:>6}{r['flip_rate']:>8.3f}"
          f"{r['high_to_low']:>11}{r['low_to_high']:>11}")
```

Output on the clean app (seed 42 model):

```text
triage-lr-c4e73da0 rows: 200
perturbation       flips    rate  high->low  low->high
upper                  0   0.000          0          0
whitespace             0   0.000          0          0
punctuation            1   0.005          1          0
typo                   5   0.025          0          5
filler                 0   0.000          0          0
keyword_injection     47   0.235         47          0
```

Read it as a tester:

- **Formatting noise is harmless.** Case, spacing and the filler phrase flip nothing, which matches section 2.1.
- **Typos only flip low to high.** All five typo flips go upwards. A misspelt word drops out of the vocabulary, and the words that drop out here carry negative weights. For example the holdout title about a footer colour went from 0.1996 to 0.4301 when `colour` became a non-word: `colour` has weight -1.1073 and that much logit disappeared.
- **The adversarial suffix is the real finding.** 47 of 200 rows flip, every one from high to low. The model predicts `high` for 81 holdout rows (predicted-high rate 0.405), so 47 / 81 = 58% of the reports it calls severe can be downgraded by appending three words.

Now explain one flip. The first holdout row is a Spanish login defect:

```python
import httpx

BASE = "http://127.0.0.1:8000"
SUFFIX = " (typo in title)"

row = httpx.get(f"{BASE}/api/ml/datasets/holdout", params={"limit": 1}).json()["rows"][0]
inputs = {k: row[k] for k in ("title", "component", "language", "reporter_type", "crash",
                              "steps_count", "affected_users")}
for title in (inputs["title"], inputs["title"] + SUFFIX):
    p = httpx.post(f"{BASE}/api/ml/predict", json={**inputs, "title": title}).json()
    print(f"{p['label']:<5} {p['probability_high']:.4f}  {title}")
    for f in p["top_features"][:4]:
        print(f"      {f['feature']:<20} {f['contribution']:+.4f}")
```

```text
high  0.5121  El inicio de sesión devuelve error 500
      log_affected_users   +0.7911
      tok:de               -0.7158
      tok:el               -0.6224
      tok:sesión           +0.3541
low   0.0880  El inicio de sesión devuelve error 500 (typo in title)
      tok:in               -1.3019
      log_affected_users   +0.7911
      tok:de               -0.7158
      tok:typo             -0.6488
```

The three appended words all exist in the vocabulary with negative weights: `in` -1.3019, `typo` -0.6488 and `title` -0.4362 (from `GET /api/ml/model/artefact`). Check the arithmetic yourself:

```python
import math

def logit(p):
    return math.log(p / (1 - p))

def sigmoid(z):
    return 1 / (1 + math.exp(-z))

before = 0.5121                      # H-0001, measured
added = -1.3019 + -0.6488 + -0.4362  # weights of the three appended words
z = logit(before) + added
print(f"logit before {logit(before):+.4f}, added {added:+.4f}, logit after {z:+.4f}")
print(f"probability after {sigmoid(z):.4f}")
```

```text
logit before +0.0484, added -2.3869, logit after -2.3385
probability after 0.0880
```

The prediction matches the arithmetic to four decimals. That is the white-box view: once you know the weights, you can predict exactly which change will flip which row.

### 2.4 Why the model learned this

In the 600 `defects` rows, 25 titles begin with the word "Typo" followed by "in", and all 25 are labelled low. The model found that `in` separates low from high very well in that data, so it gave a common English preposition the second-largest weight in the whole model by magnitude. That is a **spurious feature**: it correlates with the label in training data but is not a reason for severity. The Spanish example shows how silly it gets: a Spanish title gains an English preposition and loses its severity.

## 3. In depth: kinds of robustness test

| Technique | What you change | Oracle | What it finds | What it cannot prove |
|---|---|---|---|---|
| Invariance (metamorphic) | Something irrelevant: case, spacing, ids, dates | Prediction must not change | Spurious features, preprocessing bugs | That the original prediction was right |
| Directional (metamorphic) | Something that should push one way: crash, affected users | Probability must not move the wrong way | Sign errors, broken feature scaling, monotonicity bugs | How far it should move |
| Accidental perturbation | Typos, boilerplate, encoding noise | Flip rate under a budget | Brittleness to real user input | Behaviour under deliberate attack |
| Adversarial (black-box) | Inputs chosen to fool the model, found by search or by trying many candidates | No flip in the protected direction | Exploitable weaknesses | That no other attack exists |
| Adversarial (white-box) | Inputs built from the weights or gradients | Same | The cheapest attack, fast | Anything about models you cannot inspect |
| Counterfactual | A sensitive or contextual field, everything else equal | Prediction should be equal, or differ only as the rules say | Unwanted dependence, bias (lesson 12.1 goes deeper) | Fairness of the training data itself |

**Black-box versus white-box.** In black-box adversarial testing you only see inputs and outputs. You either try many candidate changes (brute force) or train a stand-in model whose internals you know, craft attacks on it, and hope they transfer, because similar models often share decision boundaries. In white-box testing you read the weights, as in section 2.3, and the attack is nearly free. The QA Shift API gives you both views: `/robustness` and `/predict` are black-box, `/model/artefact` and `top_features` are white-box.

### 3.1 Directional relations, measured

Here are four relations checked on all 200 holdout rows. Each source row is changed one way, both versions are predicted, and the script counts how often the probability went down.

```python
import httpx

BASE = "http://127.0.0.1:8000"
FIELDS = ("title", "component", "language", "reporter_type", "crash", "steps_count",
          "affected_users")
ml = httpx.Client(base_url=f"{BASE}/api/ml", timeout=60)
holdout = [{k: r[k] for k in FIELDS if k in r}
           for r in ml.get("/datasets/holdout", params={"limit": 500}).json()["rows"]]


def predict(rows):
    preds = ml.post("/predict/batch", json={"rows": rows}).json()["predictions"]
    return [(p["probability_high"], p["label"]) for p in preds]


def check(name, sources, change):
    follows = [change(r) for r in sources]
    before, after = predict(sources), predict(follows)
    lower = sum(a[0] < b[0] for b, a in zip(before, after))
    flips = sum(a[1] != b[1] for b, a in zip(before, after))
    print(f"{name:<28} sources {len(sources):>3}  prob went down {lower:>3}  label flips {flips:>3}")


check("crash false -> true", [r for r in holdout if r["crash"] is False],
      lambda r: {**r, "crash": True})
check("affected_users x 10",
      [r for r in holdout if r.get("affected_users") is not None
       and r["affected_users"] * 10 <= 100_000_000],
      lambda r: {**r, "affected_users": r["affected_users"] * 10})
check("steps_count + 1", [r for r in holdout if r["steps_count"] < 50],
      lambda r: {**r, "steps_count": r["steps_count"] + 1})
check("reporter_type -> monitoring", holdout, lambda r: {**r, "reporter_type": "monitoring"})
```

```text
crash false -> true          sources 165  prob went down   0  label flips  11
affected_users x 10          sources 164  prob went down   0  label flips  30
steps_count + 1              sources 200  prob went down   0  label flips   0
reporter_type -> monitoring  sources 200  prob went down   0  label flips   2
```

The clean model passes every directional relation: a crash or ten times more users never lowered a probability, and they flipped 11 and 30 rows upwards, which is what you want. One more step to reproduce moved probabilities by at most 0.0095, so it barely matters to this model. The 36 rows with no `affected_users` are left out of the second check, because "ten times unknown" has no meaning. The last line is a **sensitivity probe**, not a relation: no rule says which way the reporter type should push, so you record the effect (2 flips) and ask the product owner whether it is acceptable.

Two cautions on reading this. The relations hold today because logistic regression is monotonic in each feature by construction; a tree model or a neural network gives no such guarantee, so the same tests are more valuable there. And a passing relation says nothing about whether any single prediction is correct. Metamorphic testing finds relational defects, not absolute ones, so you pair it with labelled evaluation (lesson 2.7).

### 3.2 Counterfactual checks across languages

The model serves English, Spanish and German. A counterfactual check sends the same defect in two languages and compares. The English title "Payment fails with error 500 at checkout" with `language: en` predicts 0.981. The Spanish title "El pago falla con error 500 al finalizar la compra" with the same other fields and `language: es` predicts 0.8137. Both are `high`, so no flip, but the gap is large for the same defect. That is a test idea for lesson 2.7: slice the robustness report by language and see whether one language is closer to the threshold.

## 4. Misconception deep-dive: "a robust model never changes its mind"

The most common wrong belief is that robustness means "small input changes never change the output", so the ideal flip rate is zero everywhere. Two problems.

First, some changes **should** change the output. Ten times more affected users should raise the severity, and it did for 30 rows. A model that never moved would fail the directional tests. Robustness is "the output changes only when, and in the direction that, the requirement says it should".

Second, a perfect score can be a symptom. Restart your local app with `QA_SHIFT_LAB_BUGS=ml_label_leakage` and run the same robustness table. Measured on that configuration, every perturbation, including the adversarial suffix, gives 0 flips. The model is not more robust. It was trained on `sla_hours`, a field set after triage; live rows do not have it, it becomes 0, and that one feature pushes every prediction to `high` so hard that no title change matters (lesson 2.11 covers the leak itself). Zero flips with a predicted-high rate of 1.0 means the model has stopped reading the title.

So read robustness numbers next to the predicted-high rate and the top weights, and be suspicious of any retrain that improves robustness by a large step without a code change that explains it.

## 5. How to test it

### 5.1 Hard and soft properties

| Property | Hard or soft | Check |
|---|---|---|
| Case, spacing and filler never flip a label | Hard | `flips == 0` for `upper`, `whitespace`, `filler` |
| Ids and dates never change a probability | Hard | Exact equality of `probability_high` |
| Crash true never lowers the probability | Hard | No follow-up below its source |
| More affected users never lowers the probability | Hard | Same |
| Typo flip rate | Soft | Under a budget, for example 5% (Illustrative) |
| Adversarial suffix never downgrades a severe report | Hard requirement, currently failing | Documented as a known weakness with a strict xfail |
| Robustness report counts are internally consistent | Hard | `flips == high_to_low + low_to_high` |

### 5.2 Test design technique

Treat it like equivalence partitioning for text. For each input field, list changes that should be **invariant** (same partition) and changes that should be **directional** (move to a neighbouring partition in a known direction). Then add an **adversarial** row for each high-weight word you find in the model card's `top_weights`: if a word has a large negative weight and is common in harmless text, try appending it to severe reports.

Choose a seed and keep it. The `typo` perturbation is random; measured on the clean model, seeds 1, 2 and 3 gave 5, 4 and 6 typo flips. The other perturbations are deterministic and gave the same counts for all three seeds (47 for the suffix every time). A budget check on a random perturbation should run several seeds or allow for that spread.

### 5.3 Configuration checks

- The robustness endpoint reports `model_version`. Assert it equals the model card's version, so you know which model you measured.
- `n_rejected` must be 0 for a bundled dataset. Rejected rows are silently left out of the flip rate.
- The threshold in each prediction must be 0.4 (lesson 2.8 shows what happens when it is not).

### 5.4 A pytest suite

Save as `tests/test_triage_robustness.py`. It reads the base URL from `QA_SHIFT_URL` so you can point it at a second instance.

```python
import os

import httpx
import pytest

BASE = os.environ.get("QA_SHIFT_URL", "http://127.0.0.1:8000")
FIELDS = ("title", "component", "language", "reporter_type", "crash", "steps_count",
          "affected_users")


@pytest.fixture(scope="module")
def ml():
    with httpx.Client(base_url=f"{BASE}/api/ml", timeout=60) as c:
        yield c


@pytest.fixture(scope="module")
def holdout(ml):
    rows = ml.get("/datasets/holdout", params={"limit": 500}).json()["rows"]
    return [{k: r[k] for k in FIELDS if k in r} for r in rows]


def predict_batch(ml, rows):
    body = ml.post("/predict/batch", json={"rows": rows}).json()
    assert body["n_rejected"] == 0, body["rejected"][:3]
    return [p["probability_high"] for p in body["predictions"]]


@pytest.mark.parametrize("kind", ["upper", "whitespace", "filler"])
def test_formatting_noise_never_flips_a_label(ml, kind):
    result = ml.post("/robustness", json={"perturbations": [kind]}).json()["results"][0]
    assert result["flips"] == 0, result["examples"]


def test_typo_flip_rate_within_budget(ml):
    result = ml.post("/robustness", json={"perturbations": ["typo"]}).json()["results"][0]
    assert result["flip_rate"] <= 0.05, result["examples"]  # Illustrative budget


def test_crash_true_never_lowers_probability(ml, holdout):
    source = [r for r in holdout if r["crash"] is False]
    follow = [{**r, "crash": True} for r in source]
    before, after = predict_batch(ml, source), predict_batch(ml, follow)
    lowered = [(s["title"], b, a) for s, b, a in zip(source, before, after) if a < b]
    assert lowered == []


def test_more_users_never_lowers_probability(ml, holdout):
    source = [r for r in holdout
              if r.get("affected_users") is not None and r["affected_users"] * 10 <= 100_000_000]
    follow = [{**r, "affected_users": r["affected_users"] * 10} for r in source]
    before, after = predict_batch(ml, source), predict_batch(ml, follow)
    assert all(a >= b for b, a in zip(before, after))


def test_ids_and_dates_do_not_change_predictions(ml, holdout):
    follow = [{**r, "id": f"X-{i}", "created_at": "2030-01-01"} for i, r in enumerate(holdout)]
    assert predict_batch(ml, holdout) == predict_batch(ml, follow)


@pytest.mark.xfail(reason="Known weakness: appended keywords flip severe reports to low", strict=True)
def test_appended_keyword_cannot_downgrade_severity(ml):
    result = ml.post("/robustness",
                     json={"perturbations": ["keyword_injection"]}).json()["results"][0]
    assert result["high_to_low"] == 0, result["examples"][:2]
```

Run it with `uv run pytest -q tests/test_triage_robustness.py`. On the clean app: 7 passed, 1 xfailed. The `strict=True` matters. The day someone fixes the weakness, or the day the model stops reading titles, the xfail turns into a failure and forces a person to look. With `QA_SHIFT_LAB_BUGS=ml_label_leakage` that is exactly what happens: the suffix test unexpectedly passes and the strict xfail fails the run.

### 5.5 From Selenium and Cucumber

You already do metamorphic testing without the name. A Selenium test that searches for "Laptop" and for "laptop" and asserts the same result count is an invariance relation. A REST Assured test that sends a price filter of 100 and of 200 and asserts that the second result set is at least as large is a directional relation. The difference with a model is scale: you run the relation over hundreds of source rows and report a rate, the way a data-driven TestNG suite runs one method over a `@DataProvider`.

```gherkin
Feature: Defect triage robustness

  Scenario Outline: Formatting noise does not change severity
    Given the holdout defect reports
    When I apply the "<perturbation>" perturbation to every title
    Then no predicted severity changes

    Examples:
      | perturbation |
      | upper        |
      | whitespace   |
      | filler       |

  Scenario: A crash never makes a defect look less severe
    Given the holdout defect reports without a crash
    When I set crash to true on each report
    Then no probability of high severity goes down
```

Two habits to change. In Cucumber one failing example fails the scenario, and that is right for hard relations. For soft properties such as the typo rate, the step must compute a rate over all rows and compare it with a budget, not fail on the first flip. And keep the scenarios in business language; the perturbation names are the only technical terms a product owner needs.

### 5.6 Setting a budget

Robustness thresholds are product decisions. An Illustrative budget for this model:

| Perturbation | Budget | Measured | Status |
|---|---|---|---|
| Case, spacing, filler | 0 flips | 0 | Pass |
| Punctuation | at most 1% | 0.5% | Pass |
| Typo (3 seeds) | at most 5% each | 2.0% to 3.0% | Pass |
| Adversarial suffix, high to low | 0 | 47 (23.5%) | Fail, known weakness |

Write the budget down before you measure, so the numbers cannot shape the rule.

### 5.7 CT-AI v2.0 link

This lesson supports AI-6.1.4 (summarise adversarial testing of ML systems, including black-box, white-box and transferability), AI-6.1.5 (use metamorphic testing to derive test cases, the K3 objective) and the hands-on HO-6.1.6 (apply metamorphic testing). The counterfactual check in section 3.2 touches the counterfactual step of disparate impact analysis in AI-5.1.2. Learning objective codes were checked against the v2.0 syllabus PDF (release 2026/04/17).

## 6. Common misconceptions

| Belief | Reality |
|---|---|
| "Robustness needs labelled data." | Metamorphic and perturbation tests compare two predictions. No label is needed. |
| "Zero flips everywhere is the goal." | Directional changes should move predictions. Zero flips can mean the model ignores its input. |
| "Adversarial means pixels and images." | Text and tabular models have adversarial inputs too; three appended words were enough here. |
| "A passing metamorphic test proves the predictions are right." | It proves the relation holds. Both predictions can be wrong together. |
| "One overall flip rate is enough." | Averaging hides the 23.5% suffix problem behind five harmless perturbations. |
| "Typo flips mean the model is broken." | Here they come from known negative words leaving the vocabulary. Read the contributions before you file the bug. |

## 7. Interview questions

<details markdown="1">
<summary>What is the difference between a metamorphic test and a normal functional test for a classifier?</summary>

A functional test compares a prediction with an expected label. A metamorphic test derives a follow-up input from a source input using a relation, for example "set crash to true", and checks how the two outputs relate, for example "probability must not go down". It works when you have no oracle for the exact answer. It finds relational defects but not absolute ones, so you combine it with labelled evaluation.
</details>

<details markdown="1">
<summary>A perturbation flips 5 of 200 labels. How do you decide whether that is a bug?</summary>

Compare with a budget agreed before the test, look at the direction of the flips, and read the per-feature contributions for a few examples. If the flips come from known words leaving the vocabulary and stay under budget, record them. If they go in the dangerous direction (severe to low) or come from a spurious feature, raise a defect with the example rows and the arithmetic.
</details>

<details markdown="1">
<summary>Explain black-box and white-box adversarial testing.</summary>

Black-box testing uses only inputs and outputs: you search many candidate changes, or attack a surrogate model you can inspect and rely on transferability. White-box testing uses the model's internals, such as weights or gradients, to construct the change directly, which is faster and finds the cheapest attack. Neither proves that no other attack exists.
</details>

<details markdown="1">
<summary>After a retrain, every robustness test passes with zero flips. What do you check?</summary>

The predicted-high rate, the top weights and whether the model card's inputs changed. Zero flips with a predicted rate near 0 or 1 suggests the model no longer depends on the text, for example because a leaked field dominates. Confirm with a few single predictions and their top features.
</details>

## 8. Practice

<div class="exercise" markdown="1">
### Exercise 2.9 · Core · 20 min

1. Run the robustness table from section 2.3 on your local app. Confirm the six rows.
2. Pick one of the five `typo` examples from the response. Find the misspelt word, look up its weight in `GET /api/ml/model/artefact` (`weights`, key `tok:<word>`), and check that the logit change roughly equals minus that weight.
3. Explain in two sentences why `filler` flips nothing.

### Exercise 2.9 · Applied · 40 min

1. Add the pytest suite from section 5.4 to your project and run it. Expect 7 passed, 1 xfailed.
2. Add one invariance relation of your own for a field other than the title, and one directional relation. Write the relation as a sentence first.
3. Re-run the `typo` perturbation with seeds 1 to 5 and change the budget test to use the worst seed.

### Exercise 2.9 · Stretch · 30 min

1. From `top_weights` in the model card, pick two other negative words that are common in harmless text. Build your own perturbation: append them to every holdout title, predict the original and the changed rows with `POST /api/ml/predict/batch`, and count high-to-low flips.
2. Restart your local app with `QA_SHIFT_LAB_BUGS=ml_label_leakage`, run the suite, and write a three-line bug note explaining why robustness got better.

<details markdown="1">
<summary>Show answers</summary>

Core 3: the filler words are not in the model's vocabulary, so they add no features and the logit does not change.

Core 2 example: for the footer colour row, `colour` has weight -1.1073; the misspelling removes it, so the logit rises by about 1.107 and the probability goes from 0.1996 to 0.4301, crossing the 0.4 threshold.

Applied 2 example: "Changing `created_at` must not change `probability_high`" (invariance) and "changing `crash` from false to true must not lower `probability_high`" (directional).

Applied 3: measured flips for seeds 1, 2, 3 were 5, 4 and 6 (2.5%, 2.0%, 3.0%). Check your seeds 4 and 5 yourself.

Stretch 2: with label leakage every perturbation gives 0 flips and the predicted-high rate on live batches is 1.0. The suffix test's strict xfail fails because the assertion now passes. The note should say the model is dominated by `sla_hours`, which live rows do not carry, so it ignores titles.
</details>
</div>

## 9. Key takeaways

- Robustness tests need relations, not labels: invariance for irrelevant changes, direction for changes that should matter.
- Report flips per perturbation and per direction. The clean triage model is fine on formatting noise and fails badly on one adversarial suffix: 47 of 200 holdout rows, all severe to low.
- Explain flips with weights and contributions; for a linear model the arithmetic matches to four decimals.
- Keep known weaknesses visible with a strict xfail, and treat a sudden jump to perfect robustness as a reason to investigate.

Further reading: the CT-AI v2.0 syllabus sections 6.1.4 to 6.1.6, and lesson 5.3 for metamorphic checks applied to LLM output.
