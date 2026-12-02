<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Labels are the expected results of ML. Bad labels mean the model learns, and your evaluation rewards, the wrong answer.
- Measure agreement between independent annotators. Percent agreement is easy to read; Cohen's kappa removes the agreement you would get by chance.
- Always break agreement down by slice. QA Shift's annotators reach kappa 0.731 overall but only 0.465 on German items.
- Use the model to find suspect labels (rows it confidently disagrees with), then have a person review them. A suspect is a candidate, not a proven error.
- Noise aimed at one class or one slice hurts more than random noise, and accuracy can hide it.

**Do this now:** Call `GET /api/ml/labels/audit` on your local app. Find the overall kappa, the kappa for each language, and the number of suspect labels. Write one sentence on which number worries you most and why.
</div>

In supervised machine learning, every training row carries a label, and every test row's label is the expected result your metrics compare against. If the labels are wrong, the model learns the wrong thing and your test report praises it for doing so. This lesson teaches you to test labels the way you would test any oracle: measure how consistent they are, find the ones most likely to be wrong, and understand what label noise does to a model.

By the end of this lesson you can:

- Compute percent agreement and Cohen's kappa by hand and explain why kappa is lower
- Read the QA Shift labels audit and find the slice where labelling is weakest
- Explain how out-of-fold predictions flag suspect labels, and why a suspect is not a proven error
- Describe, with measured numbers, how random and targeted label noise change model quality
- Write labelling quality gates in pytest and decide what a failing gate means

**Time:** about 18 minutes reading, 90 minutes of practice.

## 1. Why this matters: three illustrative incidents

These are composites of common failures, not real company cases.

**The perfect model that agreed with the wrong people.** A ticket-routing model scored 94% accuracy on its test set. Routing complaints kept coming. An audit found the labels had been produced by an older keyword rule: the model had learned to copy the rule, including its mistakes, and the test set measured agreement with the rule, not with reality.

**The one annotator.** A content team outsourced labelling of German-language reports to one contractor whose guidelines were a translated two-line summary. Overall agreement looked fine because most items were English. German recall in production was poor, and nobody had computed agreement per language.

**The cleanup that deleted the hard cases.** A data scientist removed every training row the model disagreed with "because they must be label errors". The model's test score rose. The removed rows were the ambiguous, borderline reports, exactly the ones triage most needed help with. The model got better at easy cases and worse at its job.

All three are oracle problems. A tester who measures label quality, by slice, and treats model-flagged rows as review candidates prevents them.

## 2. How it works inside: agreement and kappa

### 2.1 The annotations dataset

QA Shift ships 90 defect titles that two annotators, A and B, labelled independently as `high` or `low`. A reviewer then adjudicated a `gold` label. The audit endpoint computes agreement from these:

```python
import httpx

BASE = "http://127.0.0.1:8000"
with httpx.Client(base_url=BASE, timeout=30) as c:
    audit = c.get("/api/ml/labels/audit").json()

ann = audit["annotations"]
print("items", ann["n"], "agreement", ann["percent_agreement"], "kappa", ann["cohen_kappa"])
print("A vs gold", ann["annotator_a_accuracy"], "B vs gold", ann["annotator_b_accuracy"])
for lang, s in ann["by_language"].items():
    print(f"  {lang}: n={s['n']:<3} agreement={s['percent_agreement']:<7} kappa={s['cohen_kappa']:<7}"
          f" A={s['annotator_a_accuracy']:<7} B={s['annotator_b_accuracy']}")
print("disagreements", len(ann["disagreements"]))
sus = audit["suspect_labels"]
print("suspects", sus["n_suspect"], "of", sus["n_rows"])
for r in sus["rows"][:4]:
    print("  ", r["id"], r["severity"], r["probability_of_given_label"], r["title"])
```

Output:

```text
items 90 agreement 0.8778 kappa 0.7314
A vs gold 0.9556 B vs gold 0.9222
  en: n=54  agreement=0.8889  kappa=0.7568  A=0.9444  B=0.9444
  es: n=17  agreement=0.9412  kappa=0.8811  A=1.0     B=0.9412
  de: n=19  agreement=0.7895  kappa=0.4648  A=0.9474  B=0.8421
disagreements 11
suspects 12 of 600
   D-0509 low 0.0074 Report data lost after migration
   D-0216 high 0.0259 Settings icon misaligned on Galaxy S23
   D-0167 low 0.0484 El pago falla con error 500 al finalizar la compra
   D-0136 high 0.0625 App stürzt beim Start auf Android 14 ab
```

The annotators agree on 79 of 90 items (87.8%). That sounds good. Kappa says 0.731, which is "substantial" on the commonly used Landis and Koch scale but clearly lower. The German row is the one to stop at: agreement 79%, kappa 0.465.

### 2.2 Why kappa is lower: chance agreement

Two annotators who both label most items `low` will agree often even if they guess. Cohen's kappa corrects for that:

kappa = (p_o - p_e) / (1 - p_e)

- **p_o** is the observed agreement: the share of items where A and B gave the same label.
- **p_e** is the agreement expected by chance: for each label, multiply the share of items A gave it by the share B gave it, then add.

A kappa of 1 is perfect agreement, 0 is chance level, below 0 is worse than chance. Compute it yourself from the raw labels:

```python
from collections import Counter

import httpx

BASE = "http://127.0.0.1:8000"
with httpx.Client(base_url=BASE, timeout=30) as c:
    items = c.get("/api/ml/datasets/annotations", params={"limit": 500}).json()["rows"]


def kappa(a, b):
    n = len(a)
    p_o = sum(x == y for x, y in zip(a, b)) / n            # observed agreement
    ca, cb = Counter(a), Counter(b)
    p_e = sum((ca[k] / n) * (cb[k] / n) for k in ("low", "high"))  # agreement by chance
    return p_o, p_e, (p_o - p_e) / (1 - p_e)


a = [r["annotator_a"] for r in items]
b = [r["annotator_b"] for r in items]
table = Counter(zip(a, b))
print("A,B counts:", dict(table))
print("A high", a.count("high"), "B high", b.count("high"))
p_o, p_e, k = kappa(a, b)
print(f"p_o={p_o:.4f} p_e={p_e:.4f} kappa={k:.4f}")
de = [r for r in items if r["language"] == "de"]
print("de", [round(x, 4) for x in kappa([r["annotator_a"] for r in de], [r["annotator_b"] for r in de])])
```

```text
A,B counts: {('low', 'low'): 53, ('high', 'low'): 5, ('high', 'high'): 26, ('low', 'high'): 6}
A high 31 B high 32
p_o=0.8778 p_e=0.5449 kappa=0.7314
de [0.7895, 0.6066, 0.4648]
```

### 2.3 A worked example by hand

Overall: A and B agree on 53 + 26 = 79 items, so p_o = 79/90 = 0.8778. A said `high` 31 times and `low` 59 times; B said `high` 32 times and `low` 58 times.

p_e = (31/90 x 32/90) + (59/90 x 58/90) = 0.1225 + 0.4225 = 0.5449

kappa = (0.8778 - 0.5449) / (1 - 0.5449) = 0.3329 / 0.4551 = 0.7314

German: 19 items. The table is 12 low-low, 3 high-high, 3 low-high (A low, B high) and 1 high-low. They agree on 15, p_o = 15/19 = 0.7895. A said `high` 4 times, B 6 times.

p_e = (4/19 x 6/19) + (15/19 x 13/19) = 24/361 + 195/361 = 219/361 = 0.6066

kappa = (0.7895 - 0.6066) / (1 - 0.6066) = 0.1829 / 0.3934 = 0.4648

Notice why German kappa falls so far while agreement is still 79%: most German items are `low`, so chance agreement is already 61%. The annotators beat chance by much less than the raw agreement suggests. Kappa is most useful exactly when one label dominates, which is the normal case for defect severity, fraud, spam and medical findings.

### 2.4 How confident is a kappa from 19 items?

Not very. A bootstrap resamples the items with replacement many times and recomputes kappa each time; the middle 95% of the results is an approximate confidence interval.

```python
import random
from collections import Counter

import httpx

BASE = "http://127.0.0.1:8000"
with httpx.Client(base_url=BASE, timeout=30) as c:
    items = c.get("/api/ml/datasets/annotations", params={"limit": 500}).json()["rows"]


def kappa(pairs):
    n = len(pairs)
    p_o = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    p_e = sum(ca[k] * cb[k] for k in ("low", "high")) / n / n
    return None if p_e == 1 else (p_o - p_e) / (1 - p_e)


def bootstrap(pairs, runs=2000, seed=1):
    rng = random.Random(seed)
    values = []
    for _ in range(runs):
        k = kappa([rng.choice(pairs) for _ in pairs])
        if k is not None:
            values.append(k)
    values.sort()
    return round(values[int(0.025 * len(values))], 3), round(values[int(0.975 * len(values))], 3)


for lang in ("all", "en", "es", "de"):
    rows = [r for r in items if lang == "all" or r["language"] == lang]
    pairs = [(r["annotator_a"], r["annotator_b"]) for r in rows]
    print(lang, len(pairs), round(kappa(pairs), 3), bootstrap(pairs))
```

```text
all 90 0.731 (0.579, 0.88)
en 54 0.757 (0.559, 0.922)
es 17 0.881 (0.638, 1.0)
de 19 0.465 (-0.07, 0.872)
```

The German interval runs from below zero to 0.87. Nineteen items cannot prove that German labelling is bad. They can prove you need more German items before you trust it. That is a precise, honest finding: "German agreement is the lowest slice (kappa 0.465 on 19 items, 95% bootstrap interval -0.07 to 0.87); we need at least another 50 double-labelled German items to decide." The gold comparison adds evidence: annotator B matches gold on 84% of German items against 95% for A. Lesson 2.7 covers small-slice uncertainty in metrics; the same reasoning applies here.

## 3. In depth: finding and judging label problems

### 3.1 Approaches

| Approach | What it does | Strength | Weakness |
|---|---|---|---|
| Expert review of a sample | A domain expert relabels a random sample | Direct evidence of error rate | Expensive; the expert can be wrong too |
| Multiple annotation and agreement | Two or more people label independently; compute agreement and kappa | Finds ambiguous items and weak guidelines | Agreement is not correctness: two people can agree on a wrong label |
| Adjudicated gold set | A reviewer settles disagreements | Gives each annotator an accuracy | Only as good as the reviewer |
| Agreement by slice | Kappa per language, component, annotator | Finds where guidelines fail | Small slices give wide intervals |
| Rule-based label checks | Labels must obey known rules | Cheap, automatic | Only catches rule violations |
| Label distribution comparison | Compare label shares with a similar dataset | Finds systematic shifts | Cannot point to single rows |
| Model confidence (suspect labels) | Rows whose label the model finds very unlikely | Scales to all rows | Flags hard and ambiguous rows too, not only errors |
| Model loss analysis | Rows with the highest training loss | Same as above, inside training | Same as above |

### 3.2 Suspect labels from out-of-fold predictions

The audit's second part runs the model against its own training data, carefully. If you train on a row and then predict it, the model has seen the answer. So QA Shift uses **5-fold out-of-fold** predictions: split `defects` into five folds (grouped by title, like the main split), train on four, predict the fifth, rotate. Every row gets a prediction from a model that never saw it. A row is **suspect** when the probability of its given label is below 0.15.

Twelve of 600 rows are flagged. Read the full list in the audit response. Some look like real triage mistakes: "Report data lost after migration" labelled `low` (probability of that label 0.0074) or "El pago falla con error 500 al finalizar la compra" (payment fails with error 500) labelled `low`. Others are less clear. "Search issue after latest release" appears twice, and "Reports no funciona como se espera" (reports does not work as expected) appears twice, both labelled `low`. These titles carry almost no severity information. The model is not saying they are wrong; it is saying that, judging from the rest of the data, it would expect the other label.

<div class="callout warn" markdown="1">
**A suspect is a candidate for review, not a proven error.** The data generator flips about 3% of `defects` labels as triage mistakes, about 18 rows, and the audit flags 12. Some flagged rows may be correct but unusual; some real flips are not flagged because they look plausible. Deleting suspects automatically removes hard cases along with errors. Send them to a person with the evidence.
</div>

### 3.3 What label noise does to a model: a measured experiment

You cannot change the bundled datasets through the API, but you can run the training pipeline in-process from the project root to see what noise does. This script flips a share of the **training** labels at random (test-split rows are untouched), retrains with seed 42 and evaluates on the clean holdout. It uses internal functions of `qa_shift/ml.py`, so treat it as an experiment, not a stable API.

```python
import random
from pathlib import Path

from qa_shift import ml

content = Path("content")
defects = ml.load_file(content, "defects")
holdout = ml.load_file(content, "holdout")
FLIP = {"low": "high", "high": "low"}


def holdout_metrics(model):
    probs = [ml._sigmoid(model.logit(model.featurize(r, True, frozenset())[0])) for r in holdout]
    return ml.metrics([r["severity"] for r in holdout], probs, ml.THRESHOLD)


print("noise  holdout_acc  recall  precision  roc_auc  ece")
for noise in (0.0, 0.05, 0.10, 0.20, 0.30):
    rng = random.Random(7)
    noisy = []
    for r in defects:
        r = dict(r)
        if not ml.in_test_split(r) and rng.random() < noise:  # flip training labels only
            r["severity"] = FLIP[r["severity"]]
        noisy.append(r)
    m = holdout_metrics(ml.train(noisy, seed=42))
    print(f"{noise:<6} {m['accuracy']:<12.3f} {m['recall']:<7.3f} {m['precision']:<10.3f}"
          f" {m['roc_auc']:<8.3f} {m['ece']:.3f}")
```

Run it with `uv run python noise.py` from the project root:

```text
noise  holdout_acc  recall  precision  roc_auc  ece
0.0    0.855        0.842   0.790      0.934    0.054
0.05   0.870        0.882   0.798      0.919    0.098
0.1    0.825        0.882   0.720      0.916    0.097
0.2    0.765        0.868   0.641      0.869    0.089
0.3    0.655        0.816   0.530      0.781    0.111
```

Three readings:

1. **Small noise can be invisible in one run.** At 5% noise holdout accuracy went up, from 0.855 to 0.870. That is luck, not a benefit: with random-generator seeds 1, 2 and 3 instead of 7, the same 5% noise gives 0.83, 0.84 and 0.82. One run proves little; lesson 2.11 returns to this.
2. **Ranking quality degrades steadily.** ROC AUC falls from 0.934 to 0.781 at 30%, and calibration error (ECE, lesson 2.8) nearly doubles already at 5% (0.054 to 0.098).
3. **Errors are not symmetric in their effect.** Precision collapses (0.790 to 0.530) while recall holds up. More rows labelled `high` by mistake teaches the model to say `high` more often.

Now aim the noise. Suppose one annotator under-labels German high-severity reports, a pattern the audit hinted at:

```python
import random
from pathlib import Path

from qa_shift import ml

content = Path("content")
defects = ml.load_file(content, "defects")
holdout = ml.load_file(content, "holdout")


def recall_by_language(model):
    out = {}
    for lang in ("en", "es", "de"):
        rows = [r for r in holdout if r["language"] == lang]
        probs = [ml._sigmoid(model.logit(model.featurize(r, True, frozenset())[0])) for r in rows]
        out[lang] = round(ml.metrics([r["severity"] for r in rows], probs, ml.THRESHOLD)["recall"], 3)
    return out


for share in (0.0, 0.3, 0.6):
    rng = random.Random(7)
    noisy, flipped = [], 0
    for r in defects:
        r = dict(r)
        if (not ml.in_test_split(r) and r["language"] == "de" and r["severity"] == "high"
                and rng.random() < share):  # one annotator under-labels German high reports
            r["severity"] = "low"
            flipped += 1
        noisy.append(r)
    print(f"flip {share:.0%} of German high labels ({flipped} rows):",
          recall_by_language(ml.train(noisy, seed=42)))
```

```text
flip 0% of German high labels (0 rows): {'en': 0.9, 'es': 0.684, 'de': 0.882}
flip 30% of German high labels (13 rows): {'en': 0.9, 'es': 0.684, 'de': 0.588}
flip 60% of German high labels (25 rows): {'en': 0.875, 'es': 0.684, 'de': 0.176}
```

Thirteen wrong labels out of 600, about 2% of the data, cut German recall from 0.882 to 0.588. English and Spanish do not move. An overall metric would barely notice; a slice metric shows it at once. Targeted noise is a bias problem: one group of users gets a worse model because of how its data was labelled. This connects to the bias lesson (12.1) and to slice analysis (2.7).

## 4. Misconception deep-dive: "high agreement means correct labels"

Agreement measures consistency, not truth. Two annotators trained on the same flawed guideline will agree on the same wrong labels, and kappa will reward them. The first incident in section 1 is this failure.

Three habits protect you:

- **Keep a gold set adjudicated by someone senior, from the source of truth.** In QA Shift, A matches gold on 95.6% and B on 92.2%, which tells you something agreement alone cannot: when they disagree, A is right more often (7 of the 11 disagreements against 4 for B).
- **Read the disagreements, not only the number.** The 11 disagreements are listed in the audit response. Disagreements cluster on borderline titles, such as "Sort dropdown label has inconsistent casing" or a misplaced coupon field. Those clusters tell you which guideline rule is missing (for example "cosmetic issues on payment pages are low unless they block payment").
- **Check where the labels come from.** If labels were derived from a rule, a field or another model, your test set measures agreement with that source.

## 5. From Selenium and Cucumber

Labels are your expected results. You have tested expected results before.

| You know | In ML label testing |
|---|---|
| Expected results in a test case, reviewed by a second tester | Labels from two independent annotators |
| Two testers disagree on whether a behaviour is a bug | An annotator disagreement; fix the requirement, not just the label |
| Acceptance criteria written before testing | Labelling guidelines written before annotation |
| A test that passes because its expected value is wrong | A model that scores well against wrong labels |
| Triage meeting to settle a disputed bug | Adjudication to a gold label |
| Test data reviewed for each locale | Agreement computed per language |

A Cucumber feature for labelling quality gates might read:

```gherkin
Feature: Severity labels are fit to train and test the triage model

  Scenario: Annotators agree well beyond chance
    Given the double-labelled annotation set
    When I compute Cohen's kappa between annotator A and annotator B
    Then the kappa is at least 0.6

  Scenario Outline: Agreement holds in every language
    Given the double-labelled items in "<language>"
    When I compute Cohen's kappa
    Then the kappa is at least 0.6

    Examples:
      | language |
      | en       |
      | es       |
      | de       |
```

The new part is the statistics: your "expected result" is itself uncertain, and you measure that uncertainty instead of assuming the oracle is right.

## 6. How to test it

### 6.1 Hard and soft properties

| Property | Kind | Check |
|---|---|---|
| The audit's agreement matches the raw labels | Hard | Recompute from `/api/ml/datasets/annotations` |
| Kappa formula is correct | Hard | Hand calculation on a small table |
| Every disagreement is listed | Hard | Count equals items where A and B differ |
| Overall kappa at or above the agreed target | Soft | Target agreed before measuring (0.6 here) |
| Kappa per slice at or above the target | Soft | Same target, with sample size reported |
| Suspect rate low | Soft | For example at most 5% of rows |
| Suspects reviewed by a person | Process | Review log, not deletion |

### 6.2 A pytest suite for label quality

```python
import httpx
import pytest

BASE = "http://127.0.0.1:8000"
MIN_KAPPA = 0.6          # team agreement target, written down before measuring
MIN_GOLD_ACCURACY = 0.9  # each annotator against the adjudicated gold label
MAX_SUSPECT_RATE = 0.05  # share of training rows the model-based check may flag


@pytest.fixture(scope="module")
def audit():
    with httpx.Client(base_url=BASE, timeout=30) as c:
        return c.get("/api/ml/labels/audit").json()


@pytest.fixture(scope="module")
def items():
    with httpx.Client(base_url=BASE, timeout=30) as c:
        return c.get("/api/ml/datasets/annotations", params={"limit": 500}).json()["rows"]


def test_reported_agreement_matches_the_raw_labels(audit, items):
    same = sum(r["annotator_a"] == r["annotator_b"] for r in items)
    assert audit["annotations"]["percent_agreement"] == round(same / len(items), 4)
    assert len(audit["annotations"]["disagreements"]) == len(items) - same


def test_overall_kappa_meets_target(audit):
    assert audit["annotations"]["cohen_kappa"] >= MIN_KAPPA


@pytest.mark.parametrize("who", ["annotator_a_accuracy", "annotator_b_accuracy"])
def test_each_annotator_matches_gold(audit, who):
    assert audit["annotations"][who] >= MIN_GOLD_ACCURACY


@pytest.mark.parametrize("lang", ["en", "es", "de"])
def test_kappa_per_language(audit, lang):
    s = audit["annotations"]["by_language"][lang]
    assert s["cohen_kappa"] >= MIN_KAPPA, f"{lang}: kappa {s['cohen_kappa']} on {s['n']} items"


def test_suspect_label_rate_is_low(audit):
    sus = audit["suspect_labels"]
    assert sus["n_suspect"] / sus["n_rows"] <= MAX_SUSPECT_RATE
```

Run it on the normal app: **1 failed, 7 passed**. The failure is:

```text
AssertionError: de: kappa 0.4648 on 19 items
```

This is a finding, not a broken test. The app is working as specified; the data it ships has a labelling weakness, and the gate exposes it. Do not lower `MIN_KAPPA` to make it green. Report it, with the sample size and the bootstrap interval from section 2.4, and agree a decision: more German double-labelling, a guideline fix for German, or an explicit, signed-off exception. In Java terms this is a known failing test you would track with an issue rather than delete.

The suite's first test is the cheapest and the most important: it checks the audit tool itself. A labelling report is software, and software has bugs.

### 6.3 Labelling guidelines are a test artefact

Review the guidelines like requirements. Each rule should be testable on a single item, cover borderline cases with examples in every language, and say what to do when unsure ("label high and add the tag `unsure`" is better than a guess). When disagreements cluster on one kind of item, the fix is usually a new guideline rule plus a re-label of that cluster.

## 7. Common misconceptions

| Belief | Reality |
|---|---|
| "Labels are ground truth." | Labels are human judgements with an error rate. Measure it. |
| "88% agreement is good enough." | It may be mostly chance when one label dominates. Look at kappa. |
| "Overall kappa covers every slice." | QA Shift is 0.731 overall and 0.465 on German. Break it down. |
| "Remove every row the model disagrees with." | That removes hard, ambiguous rows too. Review suspects, then decide. |
| "A little random noise does not matter." | Precision, ROC AUC and calibration degrade even at 5-10%; one run can hide it. |
| "Noise affects everyone equally." | Targeted noise (one language, one class) damages one slice and barely moves the total. |

## 8. Interview questions

<details markdown="1">
<summary>Two annotators agree on 79 of 90 items. Why might kappa be only 0.73, and why does it matter?</summary>

Kappa subtracts the agreement expected by chance from each annotator's label rates. Here chance agreement is about 0.545 because both annotators label most items low, so kappa = (0.878 - 0.545) / (1 - 0.545) = 0.731. It matters because a raw agreement figure looks good even when annotators are barely better than chance on an imbalanced task.
</details>

<details markdown="1">
<summary>How would you find mislabelled rows in a training set of 100,000 items?</summary>

Use out-of-fold model predictions (or training loss) to rank rows by how unlikely their given label is, then send the top candidates to expert review. Combine that with double annotation of a random sample to estimate the overall error rate, and with agreement by slice to find where the guidelines fail. Do not delete flagged rows automatically.
</details>

<details markdown="1">
<summary>Your gate says German kappa is 0.465 on 19 items. What do you report?</summary>

That German has the lowest agreement but the sample is too small to be sure: the bootstrap interval is roughly -0.07 to 0.87. Add the supporting evidence (annotator B matches gold on 84% of German items against 95% for A), recommend more double-labelled German items and a guideline review, and keep the gate failing until the team decides.
</details>

<details markdown="1">
<summary>Is high inter-annotator agreement proof of correct labels?</summary>

No. It proves consistency. Annotators following the same flawed guideline, or copying the same upstream source, agree on wrong labels. You need an independent gold set, a review of disagreements and knowledge of where the labels came from.
</details>

## 9. CT-AI v2.0 link

This lesson supports ISTQB CT-AI v2.0 objective AI-5.1.6 (label correctness testing: expert review, multiple annotation with agreement measures such as Cohen's kappa, risk-based selection of items to review, model loss and model confidence analysis) and part of AI-5.1.2 (testing for bias, where mislabelling for one group teaches the model a wrong association). It also contributes to the hands-on objective HO-5.1.7. Lesson 5.5 applies the same agreement ideas to human raters of LLM output.

## 10. Key takeaways

- Labels are expected results with an error rate. Measure it before you trust any metric computed from them.
- Use kappa, not just percent agreement, and always report it per slice with the sample size.
- Small slices give wide intervals: report the uncertainty and ask for more data instead of over-claiming.
- Model-flagged suspect labels are candidates for human review, never an automatic delete list.
- Targeted label noise is a fairness risk: thirteen wrong German labels cut German recall from 0.882 to 0.588 in our experiment.

Further reading: the ISTQB CT-AI v2.0 syllabus, section 5.1.6 (free from the ISTQB website), and the labels audit section of `docs/API.md`.

## 11. Practice

<div class="exercise" markdown="1">
### Exercise 2.6 · Core · 20 min

1. Fetch the annotations dataset and count the Spanish items into a 2x2 table (A label by B label).
2. Compute p_o, p_e and kappa for Spanish by hand, then check against the audit's `by_language.es.cohen_kappa`.

<details markdown="1">
<summary>Show the answer</summary>

Spanish: 17 items; 9 low-low, 7 high-high, 1 low-high (A low, B high), 0 high-low. p_o = 16/17 = 0.9412. A said high 7 times, B 8 times. p_e = (7/17 x 8/17) + (10/17 x 9/17) = 56/289 + 90/289 = 146/289 = 0.5052. kappa = (0.9412 - 0.5052) / (1 - 0.5052) = 0.8811, matching the audit.
</details>

### Exercise 2.6 · Applied · 40 min

1. Save the pytest suite from section 6.2 and run it. Confirm 1 failed, 7 passed.
2. Add a test that the 11 disagreements are split by language as the raw data says (count them yourself from the annotations dataset).
3. Read all 12 suspect labels in the audit response. Sort them into three groups: probably a triage mistake, ambiguous title, and cannot tell. Give one reason per row.
4. Write a short bug report for the German agreement finding: title, evidence (numbers with sample sizes), impact and a recommendation.

<details markdown="1">
<summary>Show a partial answer</summary>

The disagreements split en 6, de 4, es 1. For the suspects, reasonable groupings: likely mistakes include "Report data lost after migration" (low), "El pago falla con error 500 al finalizar la compra" (low), "Login crashes on Chrome" (low), "Search returns no results for any query" (high is plausible, so possibly ambiguous) and "Settings icon misaligned on Galaxy S23" (high). Ambiguous: "Search issue after latest release" and "Reports no funciona como se espera", each listed twice, because the titles carry no severity information. There is no single right grouping; the reasons are what a reviewer needs. A good bug report states kappa 0.465 on 19 items with the bootstrap interval, B's gold accuracy of 84% on German, the impact (German recall at risk, see section 3.3) and asks for more German double-labelling and a guideline review.
</details>

### Exercise 2.6 · Stretch · 30 min

1. Change the noise experiment in section 3.3 so that it only flips `high` training labels to `low`, across all languages, at 10% and 20%.
2. Report holdout accuracy, recall and precision for each. Which metric would a dashboard showing only accuracy miss?

<details markdown="1">
<summary>Show the answer</summary>

With `random.Random(7)` and seed 42: at 10% (26 rows flipped) accuracy 0.880, recall 0.803, precision 0.871; at 20% (49 rows) accuracy 0.845, recall 0.684, precision 0.881. Compared with the clean 0.855 / 0.842 / 0.790, accuracy barely changes while recall falls to 0.684: the model misses almost a third of high-severity defects. An accuracy-only dashboard misses it; recall on the positive class shows it. Under-labelling the costly class looks like a more precise model.
</details>
</div>
