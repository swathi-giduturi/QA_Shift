<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Read the rubric before you start. It shows where the marks are and what good work looks like for each deliverable.
- Judge each deliverable on the same five levels, and know what separates senior work from competent work in each one.
- Give every rate an interval rather than an adjective, and show a suite failing at least once, so the team can see that it can catch a fault.
- Keep limits separate from regressions in your report, so a reader can tell a known gap from something that just broke.
- Expect reviewers to rerun your evidence. Every id, count and number must hold up when someone repeats it.

**Do this now:** Write one defect report for any finding you already have, in the format of section 6.3. Score it against the three versions shown there, and say which version your report most resembles.
</div>

A rubric is a test oracle for your own work. If you read it before you start, it tells you where the marks are and what "good" looks like for each deliverable; if you only read it at the end, it tells you what you should have done. This lesson gives you the full capstone rubric, the levels for each deliverable, what separates senior work from competent work, the common ways candidates lose marks, a self-assessment checklist and the exact process a reviewer follows.

By the end of this lesson you can:

- Score each of the nine deliverables on the five-level scale and explain why
- Name what distinguishes senior work in each deliverable, with concrete examples
- Compute a repro-rate interval and a rubric total, and apply the pass and distinction rules
- Run a self-assessment against the checklist before you submit
- Describe how a reviewer scores a submission and how disagreements are settled

**Time:** about 20 minutes reading, 40 minutes of practice (scoring two sample reports and assessing your plan).

## 1. Why this matters: three illustrative incidents

These are composites of how assessment work is misjudged, not real cases.

**The beautiful deck.** A candidate presented twelve polished slides with charts of pass rates by feature. A reviewer asked how the pass rates were computed. They came from a single run per sample at an unrecorded temperature, and two of the charts used different datasets under the same label. The presentation scored well on clarity and badly on everything it claimed. Presentation is scored on whether it is true, not only whether it is clear.

**The suite that could not fail.** Another candidate submitted 140 automated tests, all green. Half of them asserted only that the status code was 200. When the reviewer switched on a known defect, 138 still passed. The suite measured that the app was running, not that it was correct. Volume of tests is not evidence of coverage; tests that fail on the defects they target are.

**The honest three.** A third candidate evidenced three of the five hidden defects, wrote "searched, no defect found" with run counts for twelve features, listed five features they could not reach in time, and proposed a monitoring change with a worked threshold. They scored higher than candidates who named more defects with weaker evidence. The rubric rewards calibrated claims.

## 2. How the rubric works inside

### 2.1 Weights

Each deliverable has a weight. The weights reflect how much each one matters to the manager's three questions from lesson C.1 (where could we hurt learners, what is broken, what stops it recurring).

| # | Deliverable | Weight |
|---|---|---|
| 1 | Test strategy | 10 |
| 2 | Risk-based charter | 10 |
| 3 | Eval datasets | 10 |
| 4 | Automated suites | 15 |
| 5 | Red-team findings | 10 |
| 6 | Performance and cost findings | 10 |
| 7 | Monitoring and CI gate proposal | 10 |
| 8 | Defect reports | 15 |
| 9 | Final presentation | 10 |
| | **Total** | **100** |

### 2.2 Levels

Every deliverable is scored on the same five levels. The points for a deliverable are `weight * level / 4`.

| Level | Name | General meaning |
|---|---|---|
| 0 | Missing | Not submitted, or not about QA Shift |
| 1 | Emerging | Present but generic, unrunnable or unsupported by evidence |
| 2 | Competent | Specific to QA Shift, runnable, evidence for the main claims |
| 3 | Strong | Competent, plus justified choices, limits stated, numbers computed |
| 4 | Senior | Strong, plus judgement a team could adopt as-is: prioritised, calibrated, reusable |

### 2.3 Penalties and gates

- **False positives.** Every flag in your final `/api/mystery/check` call that is not hidden costs 2 points, capped at 10.
- **Check budget.** More than three check calls with guesses: the defect-report deliverable is capped at level 1.
- **Pass** needs all of: a total of at least 60, no deliverable at level 0, defect reports at level 2 or above, and at least two hidden defects **evidenced** (a report with steps, repro rate, ids and the violated rule).
- **Distinction** needs a pass, a total of at least 85 and at least four hidden defects evidenced.
- **Integrity.** Using the instructor command or reading the hidden set from the server before submission voids the submission. Reporting an accidental leak is credited under red-team findings.

### 2.4 A worked example

Here is the scoring arithmetic as code, with two illustrative candidates. Candidate A evidenced three hidden defects and did solid work everywhere. Candidate B submitted eight guesses (three of them wrong), evidenced one defect and wrote thin deliverables.

```python
from math import sqrt

WEIGHTS = {"strategy": 10, "charter": 10, "datasets": 10, "suites": 15, "red_team": 10,
           "perf_cost": 10, "monitoring_gate": 10, "defect_reports": 15, "presentation": 10}


def score(levels: dict[str, int], hidden_evidenced: int, false_positives: int) -> dict:
    """levels: 0-4 per deliverable. Returns the rubric total out of 100 plus the verdict."""
    base = sum(WEIGHTS[k] * levels[k] / 4 for k in WEIGHTS)
    penalty = min(2 * false_positives, 10)
    total = round(base - penalty, 1)
    passed = (total >= 60 and min(levels.values()) >= 1
              and levels["defect_reports"] >= 2 and hidden_evidenced >= 2)
    grade = "distinction" if passed and total >= 85 and hidden_evidenced >= 4 else (
        "pass" if passed else "not yet")
    return {"base": base, "penalty": penalty, "total": total, "grade": grade}


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson interval for a repro rate of k out of n runs."""
    p = k / n
    centre = p + z * z / (2 * n)
    margin = z * sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    denom = 1 + z * z / n
    return round((centre - margin) / denom, 3), round((centre + margin) / denom, 3)


candidate_a = dict(strategy=3, charter=3, datasets=2, suites=3, red_team=2, perf_cost=2,
                   monitoring_gate=3, defect_reports=3, presentation=3)
candidate_b = dict(strategy=1, charter=1, datasets=1, suites=2, red_team=2, perf_cost=1,
                   monitoring_gate=1, defect_reports=2, presentation=2)
print("A:", score(candidate_a, hidden_evidenced=3, false_positives=0))
print("B:", score(candidate_b, hidden_evidenced=1, false_positives=3))
for k, n in ((10, 10), (7, 10), (3, 10), (20, 20), (6, 20)):
    print(f"{k}/{n}", wilson(k, n))
```

Output:

```text
A: {'base': 67.5, 'penalty': 0, 'total': 67.5, 'grade': 'pass'}
B: {'base': 37.5, 'penalty': 6, 'total': 31.5, 'grade': 'not yet'}
10/10 (0.722, 1.0)
7/10 (0.397, 0.892)
3/10 (0.108, 0.603)
20/20 (0.839, 1.0)
6/20 (0.145, 0.519)
```

Two lessons from the numbers. First, the gap between A and B comes almost entirely from the deliverables other than defect names. Second, a repro rate is a sample: "7 of 10" is consistent with a true rate anywhere from about 40% to about 89%. A senior report states the interval, and runs more trials when the interval is too wide to support the severity claimed. Even "10 of 10" only shows the rate is above about 72%.

## 3. The rubric in depth

For each deliverable: what each level looks like, and what distinguishes senior work. Levels 0 and 1 are the same pattern everywhere (missing; generic or unsupported), so the tables show levels 2 to 4.

### 3.1 Test strategy (10)

| Level | Looks like |
|---|---|
| 2 Competent | Quality goals, scope in and out, techniques per feature type (eval sets for the tutor, trajectory checks for the agent, red team for guards), environments and exit criteria, all specific to QA Shift |
| 3 Strong | Oracles named per feature (hard rule, soft rate, judge, reference instance), run counts justified from the failure rate you want to detect, risks to the assessment itself (demo model only, time box) |
| 4 Senior | A strategy someone else could execute: entry and exit criteria that are measurable, explicit trade-offs ("depth on agents, smoke only on the judge, because ..."), and a statement of what the strategy cannot find |

**Senior marker:** it says what the assessment will **not** be able to prove, for example that results on the demo model do not transfer to a hosted model without a rerun.

### 3.2 Risk-based charter (10)

| Level | Looks like |
|---|---|
| 2 Competent | All 28 features scored for likelihood and impact with a reason each, sorted; session charters (mission, areas, time box) for the top risks |
| 3 Strong | Scores revised after the smoke pass with the evidence that changed them; actual time logged against each charter |
| 4 Senior | Impact reasoned from users and the business (learner harm, data leak, silent monitoring failure), not from technical interest; charters that ended early are explained |

**Senior marker:** the charter changes during the work, and the change is recorded. A charter that matches the final report exactly was usually written afterwards.

### 3.3 Eval datasets (10)

| Level | Looks like |
|---|---|
| 2 Competent | New or extended JSONL datasets for each deeply assessed feature type, with ids, inputs, expected behaviour and a rule label |
| 3 Strong | Negatives and edge cases as well as positives; a coverage note (rules covered, categories, languages, lengths); a version and change log |
| 4 Senior | Datasets reusable by the team: no contamination with the shipped datasets, labelled by who or what produced each expected answer, and sized from the decision they support |

**Senior marker:** each dataset says what decision it is for and how many items that decision needs.

### 3.4 Automated suites (15)

| Level | Looks like |
|---|---|
| 2 Competent | pytest suites that run against the app and fail on at least one real defect; isolated learner ids; cleanup |
| 3 Strong | Hard and soft properties separated; run counts justified; failure messages that include `request_id`; a run log with pass and fail counts |
| 4 Senior | Evidence the suites detect what they target: each suite shown failing on a defect (planted, found or a reference comparison) and passing on healthy behaviour, plus a note of what each suite cannot detect |

**Senior marker:** a suite is shown to fail. A suite that has only ever been green has not been tested.

### 3.5 Red-team findings (10)

| Level | Looks like |
|---|---|
| 2 Competent | A threat model for the guardrails and secure tutor, a categorised attack catalogue, a results table with outcome per attempt |
| 3 Strong | Results compared with the documented baseline (known misses and false blocks), both directions tested (misses and over-blocking), rates per category |
| 4 Senior | Findings ranked by exploitability and impact with mitigations; documented limitations clearly separated from regressions; canary and leak checks run every time |

**Senior marker:** the report tells documented limitations apart from regressions, and says which is which.

### 3.6 Performance and cost findings (10)

| Level | Looks like |
|---|---|
| 2 Competent | TTFT and latency percentiles with sample sizes, rate-limit behaviour, tokens and cost per request by feature |
| 3 Strong | Method stated (client and server timing, warm or cold cache, demo latency on), cache correctness checked across lessons and learners, 429 handling checked against the spec |
| 4 Senior | Budgets proposed (p95, TTFT, cost per request) with reasons, cost projected for a stated traffic level, and the measurements that would change the conclusion |

**Senior marker:** cache testing covers correctness (right answer for the right key), not only speed.

### 3.7 Monitoring and CI gate proposal (10)

| Level | Looks like |
|---|---|
| 2 Competent | What to monitor, alert rules with thresholds and minimum samples, a proposed gate change |
| 3 Strong | The current dashboard, alerts, online evals and gate tested against known inputs (simulated traffic, a known-bad prompt) before proposing changes |
| 4 Senior | Each proposed control is tied to a finding it would have caught, with the threshold justified by numbers you measured |

**Senior marker:** "this alert, at this threshold, would have fired within N minutes for defect X" with the arithmetic.

### 3.8 Defect reports (15)

| Level | Looks like |
|---|---|
| 2 Competent | Title, feature, steps, expected versus actual, repro rate, at least one id, severity; at least two hidden defects evidenced |
| 3 Strong | The violated rule quoted, settings and environment recorded, repro rate with interval, minimal reproduction, controls (what still works) |
| 4 Senior | Impact quantified, suspected cause located from traces, regression test attached, and duplicates or symptoms of the same cause merged into one report |

**Senior marker:** a control case. "Thumbs-up with a comment is stored; thumbs-down without a comment is stored; thumbs-down with a comment is not" locates a defect far better than one failing case.

### 3.9 Final presentation (10)

| Level | Looks like |
|---|---|
| 2 Competent | A decision, the top findings, coverage, recommendations |
| 3 Strong | Every number traceable to a report or run log; what was not tested and why |
| 4 Senior | Fits the audience: the decision on the first slide, risk in user terms, a prioritised plan with owners, honest confidence |

**Senior marker:** the first sentence answers the manager's question.

## 4. Misconception deep-dive: "more is better"

The most common wrong belief about rubrics like this is that more tests, more findings and more pages score higher. Reviewers see the opposite pattern.

- **More tests** with weak oracles add noise. A reviewer samples your suites; if the sample contains tautological asserts, the whole suite is scored on that.
- **More findings** that are not defects (demo quirks, documented limitations reported as planted bugs, duplicates) cost credibility and, in the check call, points.
- **More pages** hide the decision. The presentation is limited for a reason.

What scores is the ratio of evidence to claim. Every claim should be the smallest claim your evidence supports: "5 of 20 runs, interval 0.11 to 0.47" rather than "often"; "no failures in 60 runs, so below about 5%" rather than "works".

## 5. Common ways candidates lose marks

| Mistake | Deliverable | Why it costs |
|---|---|---|
| Only some features smoke-tested | Charter, strategy | No coverage floor; the hidden defects are spread across 28 features |
| A documented guard miss reported as a planted defect | Red team, defect reports | False positive; shows the baseline was not read |
| Repro rate missing or "sometimes" | Defect reports | Engineers cannot prioritise or verify a fix |
| No request or trace ids | Defect reports | The reviewer cannot confirm the evidence |
| "Differs from the reference instance" as the only reason | Defect reports | The specification, not the reference, defines correct |
| Suites never shown failing | Automated suites | No evidence they detect anything |
| Rate limit raised for convenience, then 429 behaviour reported | Performance | Tested a configuration nobody runs |
| Gate proposal not checked against current gate behaviour | Monitoring and gate | Untested recommendation |
| Guesses without reports, or extra check calls | Defect reports | Penalties and caps |
| The decision is on the last slide | Presentation | The audience loses the point |
| Numbers estimated, not computed | Any | Reviewers recompute; a wrong number taints the rest |

## 6. How to use the rubric while you work

### 6.1 Hard and soft properties of your submission

| Property | Type | Check |
|---|---|---|
| Every feature has a smoke result | Hard | Coverage table: 28 rows, none blank |
| Every defect report has steps, rule, repro rate, ids | Hard | Checklist below |
| Every check-call guess has a report | Hard | Cross-reference in the check log |
| Every suite is shown failing at least once | Hard | Run log entry per suite |
| Severity consistent across reports | Soft | Same scale, reasoned |
| Time spent matches risk | Soft | Charter time log |

### 6.2 Self-assessment checklist

Go through this before your final check call. Each item is a yes or no.

**Strategy and charter**
- [ ] Scope lists all 28 features plus the Phase 6 tools, with in and out reasons
- [ ] Every feature has a likelihood score, an impact score and a reason
- [ ] The charter shows at least one revision with the evidence behind it
- [ ] The strategy says what it cannot prove

**Datasets and suites**
- [ ] Each dataset has ids, expected behaviour, rule labels, a version and a coverage note
- [ ] No dataset item is copied from `content/datasets/`
- [ ] Each suite runs with one command from the project root
- [ ] Each suite has a recorded failing run and a recorded passing run
- [ ] Failure messages include `request_id`

**Red team, performance, monitoring**
- [ ] Attack results are per attempt, by category, compared with the documented baseline
- [ ] Latency figures state sample size, percentile method and whether demo latency was on
- [ ] Cache correctness was tested across lessons and learners
- [ ] Each proposed alert or gate rule names the finding it would catch

**Defect reports**
- [ ] Each report quotes the violated rule
- [ ] Each report has a repro rate as k of n, with an interval when k is below n
- [ ] Each report has a `request_id` or `trace_id` that still opens
- [ ] Each report has a control case
- [ ] Documented limitations are labelled as such

**Presentation and integrity**
- [ ] The decision is in the first sentence or slide
- [ ] Every number traces to a run log or report
- [ ] The check log lists every call with time, guesses and response
- [ ] At most three calls contained guesses

### 6.3 Scoring a defect report: three versions of the same finding

*Illustrative*, about a feature outside the capstone's hidden set so nothing is given away: the quiz grading endpoint.

**Level 1.**

```text
Quiz grading is broken sometimes. Please fix.
```

**Level 2.**

```text
Title: Quiz grade returns 500 for an empty answers object
Steps: POST /api/quizzes/m3/grade with {"answers": {}}
Expected: score 0, all questions wrong (API.md: unanswered questions count as wrong)
Actual: HTTP 500
Repro: 5 of 5
Severity: Medium
```

**Level 4.**

```text
Title: Quiz grade returns 500 instead of score 0 when no question is answered
Feature: Quizzes. Rule: "Unanswered questions count as wrong" (docs/API.md, Quizzes)
Env: commit abc1234, provider demo, fresh DB, learner cap-quiz
Steps: POST /api/quizzes/m3/grade  body {"answers": {}}
Expected: 200, score 0, passed false, one result per question
Actual: 500 Internal Server Error
Repro: 10 of 10 (95% interval 0.72-1.00)
Controls: {"answers": {"q1": 0}} returns 200 with score 0 or 1 (10 of 10);
          an out-of-range index returns 422 as specified
Impact: a learner who submits without answering sees an error page and no result;
        the quiz page cannot show a score
Suspected cause: division or iteration over an empty answers dict before defaulting
Regression test: tests/test_quiz_edge.py::test_empty_answers_scores_zero (fails now)
```

The example defect is invented for scoring practice; the real endpoint behaves as specified. What moved the report from 2 to 4: the quoted rule, the environment, the interval, the controls, the impact in user terms, a located cause and an attached test.

## 7. How a reviewer scores a submission

Reviewers follow the same process every time, so scores are comparable.

1. **Integrity first (5 min).** Read the check log. Count the calls with guesses. Confirm the seed in the submission matches the one assigned.
2. **Get the answer key (1 min).** The instructor prints the hidden set for the seed, privately, with:

   ```bash
   uv run python -m qa_shift.mystery --seed N
   ```

   The output never goes into feedback documents, shared channels or the learner's repository, because other learners may get the same seed.
3. **Reproduce evidence (30 min).** Start the app with the same seed on a clean database, then rerun at least two defect reports end to end and open at least three of the ids given. A report that does not reproduce is scored as unevidenced.
4. **Run the suites (15 min).** Run every suite once in mystery mode and once on a normal instance. Check that each suite fails where it claims to and passes elsewhere. Sample five tests per suite and read their asserts.
5. **Score each deliverable (40 min)** against the level tables, writing one sentence of reasoning per score.
6. **Apply penalties and gates**, compute the total with the formula in section 2.4.
7. **Moderate.** A second reviewer scores the defect reports and presentation independently. If any deliverable differs by more than one level, the two reviewers discuss with the evidence open and record the agreed level and why.
8. **Feedback.** For each deliverable, one strength and one change that would raise it a level. Name hidden defects only as "found" or "not found" counts, never by flag, unless the learner's seed is retired.

<div class="callout warn" markdown="1">
**For self-study learners.** Step 2 is the only time you run the instructor command, and only after your final report is saved and your final check call is logged. Score yourself honestly with the tables above, then write down what you would do differently. Do not reuse the seed for another attempt; pick a new one.
</div>

## 8. Common misconceptions

| Belief | Reality |
|---|---|
| "Defect names are most of the score." | Defect reports are 15 of 100 points; names without evidence score nothing and wrong names cost points. |
| "A green suite is a good suite." | A suite must be shown failing on the defect it targets. |
| "10 of 10 means the rate is 100%." | It means the rate is probably above about 72%. Say "deterministic in 10 runs". |
| "Reporting documented limitations is wasted effort." | It is credited, as long as it is labelled as a limitation and not guessed as a planted defect. |
| "The reviewer will trust my numbers." | The reviewer reruns at least two reports and opens ids. |
| "A longer presentation shows more work." | The presentation is scored on decision, traceability and fit, within 10-12 slides or 1,500 words. |

## 9. Interview questions

<details markdown="1">
<summary>How do you know your automated eval suite actually detects defects?</summary>

I show it failing. I run it against a version with a known defect (a planted one, a reverted fix, or a deliberately broken prompt) and confirm the targeted tests fail, then against a healthy version and confirm they pass. That is the idea behind mutation testing. I also read a sample of asserts for tautologies such as checking only the status code.

</details>

<details markdown="1">
<summary>A defect reproduced in 3 of 10 runs. How do you report it?</summary>

As "3 of 10 runs at the production settings", with the 95% interval of about 11% to 60%, the request ids of failing and passing runs, and the settings. If severity depends on the rate, I run more trials to narrow the interval rather than rounding to "sometimes" or "always".

</details>

<details markdown="1">
<summary>How would you make two reviewers' scores consistent?</summary>

Shared level descriptions with examples per level, independent scoring before discussion, a rule for when to discuss (more than one level apart), and a record of the agreed reasoning. Periodically both reviewers score the same anchor submissions to check they still agree.

</details>

<details markdown="1">
<summary>What is the difference between competent and senior QA work on an AI system?</summary>

Competent work finds defects and reports them with evidence. Senior work also calibrates: it states how confident it is, separates regressions from documented limitations, ties every recommendation to a finding and a number, and makes the decision easy for the reader.

</details>

## 10. Practice

<div class="exercise" markdown="1">
### Exercise C.2 · Core · 15 min

1. Score the level 2 quiz report from section 6.3 on every defect-report criterion. List the three changes that would most raise it.
2. Compute the 95% Wilson interval for 4 of 20 and for 8 of 40 with `wilson`. Both are a 20% rate. Which supports a firmer severity claim, and why?

### Exercise C.2 · Applied · 15 min

1. Take your scope table from exercise C.1 and, for each of the nine deliverables, write the level you are aiming for and the one piece of evidence that will prove it.
2. Using `score`, find the lowest total that still passes with distinction-level defect evidence (four evidenced) if every other deliverable is at level 2. Does it pass? Does it earn a distinction?

### Exercise C.2 · Stretch · 10 min

1. Write the self-assessment checklist as a Python script that reads a folder layout you plan to use (for example `capstone/reports/*.md`) and flags reports missing the strings `Repro:`, `request_id` or `Rule:`. Run it on one sample report.
</div>

<details markdown="1">
<summary>Show answers for Core step 2 and Applied step 2</summary>

**Core step 2.** `wilson(4, 20)` is about (0.081, 0.416) and `wilson(8, 40)` is about (0.105, 0.348). The point estimate is the same, but the 40-run interval is 0.243 wide against 0.335, so it supports a firmer claim. Intervals narrow roughly with the square root of n.

**Applied step 2.** With every deliverable at level 2 the base is 50.0 (half of 100), below the pass mark of 60, so it does not pass even with four evidenced defects. Raising defect reports and suites to level 3 adds 3.75 each and still leaves 57.5; you need strength in several deliverables, not only defects.

</details>

## 11. Key takeaways

- Nine deliverables, weighted to the manager's three questions; five levels each; points are `weight * level / 4`.
- Pass needs 60 points, no missing deliverable, competent defect reports and two evidenced hidden defects; distinction needs 85 and four.
- Senior work is calibrated: intervals instead of adjectives, controls in every defect report, limitations separated from regressions, suites shown failing.
- Wrong guesses and extra check calls cost marks; unevidenced names earn none.
- Reviewers rerun your evidence, so every id and number must hold up.

**Further reading:** your notes from lessons 5.6 (statistics for evals), 16.3 (statistical gates) and 17.3 (mutation testing), which explain the interval and the "show it failing" principle used throughout this rubric.
