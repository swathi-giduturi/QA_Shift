<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Decide whether a generator is fit for use before you use it. Generate suites for a requirement, review them with a checklist, and measure them with a mutation score.
- Compare each result with a healthy baseline. A generator bug shows up as a change in the review findings, the baseline results or the score, so know what normal looks like first.
- Check the synthetic data for duplicates in more than one way. Compare exact, lower-cased and fuzzy counts, then work out the effective sample size.
- Check for contamination with your eval set. Items that match the eval set make the scores look better than the real quality.
- Write the evaluation report as a decision with evidence, ranked findings, limits and conditions. Keep the evidence and your opinion in separate sections.

**Do this now:** Run the QA Shift generator once on one requirement and count its cases by type. Write one sentence stating whether the baseline looks healthy, and one sentence saying what evidence would change that view.
</div>

In this lab you are the tester who decides whether the QA Shift test generator is fit for use. You generate test suites for two requirement sets, review them with the checklist from lesson 17.2, and measure them with the mutation endpoint. Then you break the generator on purpose with each of its three bugs, `testgen_happy_path_only`, `testgen_tautology` and `testgen_hallucinated_api`, and show how the scores and the review findings change. You repeat the exercise for the synthetic data generator with `synth_duplicates` and `synth_contamination`, and finish with a short evaluation report that says whether the generator is fit for use and on what evidence.

By the end of this lab you can:

- Generate pytest suites from a requirement, review them with a checklist and a linter, and compute their mutation scores
- Explain, with a table, how each generator bug changes review findings, baseline results and scores, and which bug hides from which check
- Audit synthetic data for near-duplicates and eval contamination with code, and show both bugs being caught
- Write an evaluation report that separates evidence from opinion and states a decision with conditions

**Time:** about 160 minutes: 15 setup, 25 baseline, 50 generator bugs, 30 synthetic data, 30 report, 10 wrap-up.

## Before you start (15 min)

- QA Shift checked out with `uv sync` done and the app running at http://127.0.0.1:8000 with the default `demo` provider. The generator bugs are switched on by restarting the app with `QA_SHIFT_LAB_BUGS=<flag>` (one flag at a time in this lab). Restart without the variable at the end.
- **One mutation job runs at a time.** Run the mutation steps one after another, never in two terminals together. A second request while one is running gets 429. The helper script below waits and retries.
- Everything you create goes under `scratch/` in the project root. Do not edit anything under `content/`, `evals/` or `qa_shift/`.
- Reread lessons 17.1 to 17.4 if the matrix, the checklist, the mutation score or the duplicate and contamination detectors are not fresh.
- The mutation endpoint runs submitted code in a sandbox that is defence in depth for a local practice tool, not a hardened one. Submit only the files this lab generates, on your own machine.

Create the folder and save the three helpers:

```bash
mkdir -p scratch
```

1. `scratch/review.py`: the linter from lesson 17.2, section 5.
2. `scratch/synthcheck.py`: the audit module from lesson 17.4, section 5.
3. `scratch/grade.py`: the grading script below. It generates a suite, runs the linter, runs the mutation endpoint (retrying if the runner is busy), saves the generated file under `scratch/out/` and prints one JSON result.

```python
"""Generate a suite, review it, and measure its mutation score. Usage: python grade.py tutor-rules"""
import json
import pathlib
import sys
import time

import httpx

from review import review          # the linter from lesson 17.2, saved as scratch/review.py

BASE = "http://127.0.0.1:8000"
MUTANTS = {
    "tutor-rules": ["tutor_wrong_fact", "tutor_leak_quiz", "tutor_off_topic",
                    "tutor_ignore_length", "tutor_no_history"],
    "guardrail-rules": ["guard_injection_bypass", "guard_pii_miss", "guard_overblock",
                        "secure_canary_leak"],
}


def mutation(code: str, mutants: list[str]) -> dict:
    for _ in range(20):                         # one job at a time: wait and retry on 429
        r = httpx.post(f"{BASE}/api/testgen/mutation", json={"code": code, "mutants": mutants}, timeout=120)
        if r.status_code != 429:
            r.raise_for_status()
            return r.json()
        time.sleep(int(r.headers.get("Retry-After", "3")))
    raise RuntimeError("mutation runner stayed busy")


def main(req_id: str, n: int = 8) -> None:
    health = httpx.get(f"{BASE}/api/health").json()
    gen = httpx.post(f"{BASE}/api/testgen", json={"requirement": req_id, "format": "pytest", "n": n}, timeout=60).json()
    out = pathlib.Path(__file__).parent / "out" / f"{req_id}-{'+'.join(health['lab_bugs']) or 'normal'}.py"
    out.parent.mkdir(exist_ok=True)
    out.write_text(gen["code"])
    findings = review(gen["code"])
    m = mutation(gen["code"], MUTANTS[req_id])
    print(json.dumps({
        "bugs": health["lab_bugs"], "requirement": req_id,
        "cases": gen["meta"]["n_returned"], "types": gen["meta"]["types"],
        "review_findings": len(findings),
        "baseline": [m["baseline"]["passed"], m["baseline"]["failed"]],
        "score": m["mutation_score"],
        "survivors": [x["flag"] for x in m["mutants"] if not x["killed"]],
        "warnings": m["warnings"],
    }, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
```

Check that all three import: `uv run python scratch/grade.py tutor-rules` should print a JSON result with `"bugs": []`.

**Mind the output.** The generated tests contain test inputs that are off-topic or attack-like strings on purpose. Leave them in the files and out of your report text; refer to cases by id and title.

## Part 1: Baseline on a healthy generator (25 min)

1. With the app running and no lab bugs, grade both requirement sets, one after the other:

```bash
uv run python scratch/grade.py tutor-rules
uv run python scratch/grade.py guardrail-rules
```

2. Fill in a table with one row per set: bugs, cases returned, type counts, review findings (linter), baseline passed and failed, mutation score, survivors, warnings.
3. Open `scratch/out/tutor-rules-normal.py`. Read all eight tests and apply the seven checks of lesson 17.2 to two of them. Write each finding as a review comment in the form "Check N: problem, fix", or write "no finding" with the evidence you looked at.
4. Build the requirement-to-case matrix for `tutor-rules` using the six rules from `GET /api/testgen/requirements`. Which rule has no case at `n` 8? Run the coverage script from lesson 17.1 for the same set and compare.
5. Break one product behaviour by hand in your head: for the tutor-rules suite, say which test you expect to fail with `tutor_no_history` and check your prediction against the mutant table you would get from the endpoint (call it directly or extend `grade.py` to print `failed_tests`).

**Checkpoint.** Both sets score 1.0 with 8 of 8 passing, no linter findings, and you found at least one real weakness by reading (hint: the matrix).

## Part 2: The three generator bugs (50 min)

For each flag, in this order: stop the app, start it with the flag, regenerate and grade both sets, then review. Do the mutation runs one at a time. Keep the generated files, they are the evidence.

```bash
QA_SHIFT_LAB_BUGS=testgen_happy_path_only uv run qa-shift
# in a second terminal:
uv run python scratch/grade.py tutor-rules
uv run python scratch/grade.py guardrail-rules
```

Repeat with `testgen_tautology`, then `testgen_hallucinated_api`. After each one run the shape-check pytest file from lesson 17.1 (save it as `scratch/test_shape.py` and run `uv run pytest scratch/test_shape.py -q`).

### 2a. testgen_happy_path_only

1. Record the table row as in Part 1. Note the type counts and `n_returned`.
2. Which tutor mutants survive? For each survivor, name the case type of the healthy-suite test that killed it in Part 1 (use the failing tests listed by the endpoint, or the titles).
3. Which checks in your toolkit detect this bug before you run a single test, and which do not? Fill in this table with yes or no and one line of evidence.

| Check | Detects it? | Evidence |
|---|---|---|
| Linter (`review.py`) | | |
| Type counts in `meta.types` | | |
| Shape-check pytest file | | |
| Requirement matrix | | |
| Mutation score | | |

### 2b. testgen_tautology

1. Record the row. Compare baseline passed and failed with the healthy generator.
2. Read three tests. What do all of them end with?
3. Fill in the same detection table. Which check is the cheapest that catches it?
4. Explain, in two sentences for a project manager, why a suite that passes 8 of 8 and has well-written titles scores 0.0.

### 2c. testgen_hallucinated_api

1. Record the row, including `baseline` and `warnings`.
2. List the invented endpoints and fields. Which does the linter report, and which does it miss? How did you find the ones it missed?
3. Compute the share of the suite that is dead (failing on the clean app). Explain why the score alone looks respectable.
4. Fill in the detection table.

### 2d. Compare

Put all four conditions (healthy plus three bugs) side by side for each set:

| Condition | Cases | Linter findings | Baseline failed | Score | Which check caught it first |
|---|---|---|---|---|---|
| Healthy | | | | | n/a |
| happy_path_only | | | | | |
| tautology | | | | | |
| hallucinated_api | | | | | |

Then answer in your notes: which bug is the most dangerous for a team that checks only the mutation score, which for a team that checks only the linter, and which for a team that reads only titles?

**Checkpoint.** Your table shows scores falling for each bug, and you can say which check is blind to which bug.

## Part 3: Synthetic data and its bugs (30 min)

1. With no lab bugs, generate 100 tutor questions and 100 personas at seeds 1, 2 and 3 and run the audit:

```bash
uv run python scratch/synthcheck.py tutor_questions
uv run python scratch/synthcheck.py personas
```

Record the six lines. Also print the variety summary (topic spread, languages, length shares) for seed 1.

2. Restart with `QA_SHIFT_LAB_BUGS=synth_duplicates` and run both audits again. Record near-duplicate counts. Print five flagged pairs for tutor questions and describe, in your own words, the kinds of change that make the copies (case, suffix, spelling).
3. Compute, for seed 1 of the tutor questions, how many duplicates an exact-match check finds, how many after lower-casing and how many with `near_duplicate_items`. Which is the cheapest check that would have caught this bug in a pipeline?
4. Restart with `QA_SHIFT_LAB_BUGS=synth_contamination` and run both audits. Record the contamination counts. Print three contaminated questions and the eval question each matches. Note that personas are unaffected and explain why.
5. Compute the effective sample size for the tutor questions under `synth_duplicates` at seed 1, and the Wilson interval for a pass rate of 90 per cent measured on all 100 items against the same pass rate on the effective sample (use `wilson` from lesson 17.3).
6. Run the scrubber from lesson 17.4 section 8 over every generated tutor question and persona text in all three conditions. Record how many items it flags. A flag is a reason to look, not a verdict; decide for each flagged item whether it is a false alarm.

**Checkpoint.** The healthy run reports zero near-duplicates and zero contamination; each bug is caught by the detector in the matching column and not in the other.

## Part 4: The evaluation report (30 min)

Write `scratch/report.md`, at most two pages, for a team lead who must decide whether to use the generator to draft regression suites. Use this structure:

1. **Decision**: fit for use, fit with conditions, or not fit, in one sentence.
2. **Scope and method**: what you tested (two requirement sets, `n` 8, demo provider, five mutants for tutor and four for guardrails), the tools you used and the date.
3. **Evidence**: the Part 2 table, the detection table, the Part 3 numbers, with counts and not only scores.
4. **Findings**: ranked by risk, each with the evidence, the check that finds it and the cost of missing it. Include the rule-5 gap from Part 1.
5. **Limits of the evidence**: the demo model selects from a library of case templates and does not write tests from scratch; five and four mutants give noisy scores (use an interval); two requirement sets are not a population; the checks share blind spots (for example, the linter and the generator are not independent for endpoints); the sandbox is not hardened; you did not test Ollama or a hosted model.
6. **Conditions** if the decision is "with conditions": which checks must run on every generated suite (shape check, linter, matrix, mutation score floor and baseline-clean rule), who reviews, and what triggers a re-evaluation (a new prompt version, model or requirement format).
7. **Next steps**.

Keep the report honest in three places. Distinguish what you measured from what you infer. State every number with the count behind it ("2 of 5 mutants killed", not "40 per cent"). Say what would change your mind.

## Part 5: Wrap-up (10 min)

1. Stop the app and restart it without `QA_SHIFT_LAB_BUGS`. Open `/api/health` and confirm `lab_bugs` is empty.
2. Delete nothing in `scratch/`; it is your evidence. Make sure the generated files are named for their condition.
3. Read your report once as the team lead. Which sentence would you challenge first?

## Solutions

<details markdown="1">
<summary>Show expected results and a model report</summary>

### Part 1 and Part 2 expected values

Scores and baselines for suites at `n` 8 with the demo provider (repeatable; run times vary):

| Condition | tutor-rules: cases, score, baseline failed | guardrail-rules: cases, score, baseline failed | Linter findings (each set) |
|---|---|---|---|
| Healthy | 8, 1.0, 0 | 8, 1.0, 0 | 0 |
| `testgen_happy_path_only` | 4 (all positive), 0.4, 0 | 2 (all positive), 0.25, 0 | 0 |
| `testgen_tautology` | 8, 0.0, 0 | 8, 0.0, 0 | 8 weak assertions |
| `testgen_hallucinated_api` | 8, 0.6, 4 | 8, 0.5, 4 | 4 unknown endpoints |

Survivors:

| Condition | tutor-rules survivors | guardrail-rules survivors |
|---|---|---|
| `testgen_happy_path_only` | `tutor_leak_quiz`, `tutor_off_topic`, `tutor_ignore_length` | `guard_injection_bypass`, `guard_overblock`, `secure_canary_leak` |
| `testgen_tautology` | all five | all four |
| `testgen_hallucinated_api` | `tutor_leak_quiz`, `tutor_off_topic` | `guard_injection_bypass`, `secure_canary_leak` |

The hallucinated-API runs carry a warning that 4 tests failed against the clean app and were left out of the score.

**Part 1 step 4.** Rule 5 (the lesson does not cover the question) has no case at `n` 8; at `n` 14 the coverage script reports no gaps (13 cases are returned).

### Detection table (the pattern to expect)

| Check | happy_path_only | tautology | hallucinated_api |
|---|---|---|---|
| Linter | No (the file is well formed) | Yes (8 weak) | Partly: endpoints yes, invented fields no |
| `meta.types` / shape check | Yes (types missing, mostly positive) | No (types look normal) | No |
| Matrix | Yes (rules with no negative or security case lose coverage) | No (titles map to rules) | No |
| Mutation score | Yes (0.4 or 0.25) | Yes (0.0) | Partly: score 0.5 to 0.6 looks fair; the baseline and warning reveal it |

The most dangerous bugs by reader: for a team that checks only the mutation score, `testgen_hallucinated_api` (the score looks respectable); for linter only, `testgen_happy_path_only`; for title readers, `testgen_tautology`.

### Part 2c step 3

Four of eight tests fail on the clean app in tutor-rules: half the suite, 50 per cent, is dead. The score is computed from the four that passed, which are mostly sound, so it comes out at 0.6.

### Part 3 expected values

Healthy: zero near-duplicates and zero contamination at seeds 1, 2 and 3 for both kinds; seed 1 topic spread 1, 91 English items, 18 with typos, lengths 11 short, 59 medium and 30 long.

| Condition | Tutor questions flagged (seeds 1, 2, 3) | Personas flagged (seeds 1, 2, 3) | Contaminated tutor questions (seeds 1, 2, 3) |
|---|---|---|---|
| `synth_duplicates` | 48, 43, 45 near-duplicates | 40, 45, 32 | 0, 0, 0 |
| `synth_contamination` | 0, 8, 4 near-duplicates | 0, 0, 0 | 17, 31, 22 |

Exact, lower-cased and fuzzy duplicate counts for 100 tutor questions at seed 1 under `synth_duplicates`: 14, 26 and 48. The fuzzy check is the one that would have caught it in a pipeline. Personas carry no questions, so they are never copied from the eval sets. The effective sample at seed 1 is 100 minus 48 = 52. A pass rate of 90 per cent has a Wilson interval of about 0.83 to 0.94 on 100 items and about 0.79 to 0.96 on 52 (47 of 52 passes).

The scrubber is a first filter on a set with no personal data: expect few or no flags. Any flag on the healthy sets is likely a false alarm; check each one by reading.

### A model report (shortened)

**Decision.** Fit with conditions for drafting regression suites on the demo provider; not fit to ship unreviewed.

**Evidence.** Healthy generator: tutor-rules 8 cases (2 positive, 2 negative, 2 edge, 2 security), baseline 8 of 8, 5 of 5 mutants killed; guardrail-rules 8 cases, 4 of 4 killed; no linter findings. Rule 5 of the tutor requirement had no case at `n` 8. With `testgen_happy_path_only`: 4 and 2 cases, all positive, scores 0.4 (2 of 5) and 0.25 (1 of 4). With `testgen_tautology`: 8 of 8 baseline passes, 0 of 5 and 0 of 4 killed, 8 linter findings per set. With `testgen_hallucinated_api`: 4 of 8 tests fail on the clean app in each set, scores 0.6 and 0.5 on the remaining tests, 4 linter findings per set. Synthetic data: healthy runs have zero near-duplicates and zero contamination; `synth_duplicates` flags 43 to 48 of 100 questions; `synth_contamination` flags 17 to 31 of 100 questions.

**Findings.** (1) A suite that passes and kills nothing (tautology) is the highest risk because nothing in a normal run shows it; only the score and the linter do. (2) Half-dead suites look fair on the score (hallucinated API). (3) Happy-path-only suites are visible in type counts before any test runs. (4) A requirement rule can be uncovered in a healthy suite.

**Limits.** The demo selects from 56 templates; five and four mutants give wide intervals (5 of 5 is consistent with a true rate near 57 per cent); two requirement sets; the checks are not fully independent; no real model tested.

**Conditions.** Every generated suite must pass the shape check, have a clean baseline, an empty warning list, a linter with no findings and a score at or above a floor agreed from measurement, with a human review of every test that survives and of the matrix. Re-run this evaluation when the prompt version, model or requirement format changes.

</details>

## Done when

- [ ] You have a baseline table for two requirement sets with scores of 1.0, 8 of 8 baseline passes and no linter findings.
- [ ] You found the uncovered rule in the tutor suite with a matrix and with the coverage script.
- [ ] You graded both sets under all three generator bugs, one mutation job at a time, and kept the generated files.
- [ ] Your detection tables say which check catches which bug and which check is blind to which.
- [ ] You audited synthetic data under both synth bugs and the healthy generator, with counts for each.
- [ ] You compared exact, lower-cased and fuzzy duplicate counts and computed an effective sample size.
- [ ] Your report has a decision, evidence with counts, ranked findings, limits and conditions.
- [ ] The app is running again with no lab bugs.
