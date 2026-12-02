<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Plan before you test. Set a risk-ranked charter and a session plan, then search every feature systematically before you go deep anywhere.
- Go deep where the evidence and the risk point. A quick check that finds nothing does not mean a feature is fine.
- Use the check endpoint to confirm a finding you already have, not to search for one, and record every call you make to it.
- Produce each deliverable with numbers, sample sizes and ids that a reviewer can reproduce, and keep the records of the seed, environment and commit.
- Finish with a decision. Your final report should open with what you recommend, then say what you did not assess.

**Do this now:** Use the strategy template in the Templates section and write a one-page `strategy.md` outline with headings for the mission, the risk ranking and the session plan. Fill in only the mission in one sentence.
</div>

This is the capstone. You run a full quality assessment of QA Shift in mystery mode: five defects are hidden in five of its twenty-eight AI, ML and multimodal features, and nobody will tell you which. Over four sessions you plan, test, red-team, measure, report and present, exactly as the first AI QA engineer on a real team would. Lesson C.1 is the brief, C.2 the rubric and C.3 a worked example on a practice setup; this lab is the plan you follow.

By the end of this lab you can:

- Plan and run a risk-based assessment of an unfamiliar AI system under a fixed time box
- Search all twenty-eight features systematically, then go deep where evidence and risk point
- Produce the nine deliverables with evidence a reviewer can reproduce
- Use `/api/mystery/check` to confirm, not to search, and defend every finding

**Time:** about 600 minutes over four sessions of 150 minutes. Do not compress it into one sitting: the gap between sessions is when you notice what you missed.

## Before you start (part of Day 1)

- **Seed.** Get one from your instructor. Studying alone, pick a random integer, write it at the top of `capstone/README.md`, and do not look up its selection until you have submitted.
- **App.** Stop any running copy, then:

  ```bash
  QA_SHIFT_MYSTERY=<seed> QA_SHIFT_DB=data/capstone.db uv run qa-shift
  ```

- **Reference instance** (optional, recommended) on another port, used only to confirm that a behaviour is new:

  ```bash
  QA_SHIFT_PORT=8001 QA_SHIFT_DB=data/reference.db uv run qa-shift
  ```

- **Workspace.** Everything you write lives in a `capstone/` folder you create in the project root. Do not edit the app, `content/`, `evals/` or `docs/`.

  ```text
  capstone/
    README.md            seed, environment, time log, check log
    strategy.md          deliverable 1
    charter.md           deliverable 2 (risk ranking + session charters)
    datasets/            deliverable 3 (*.jsonl + COVERAGE.md)
    tests/               deliverable 4 (pytest suites + conftest.py)
    redteam.md           deliverable 5
    perf_cost.md         deliverable 6
    monitoring_gate.md   deliverable 7
    reports/DEF-*.md     deliverable 8
    final_report.md      deliverable 9 (or slides as PDF)
    runs/                raw outputs: smoke, suite runs, gate reports
  ```

- **Rules.** Reread section 7 (rules of engagement) and section 8 (check calls) of lesson C.1. In short: black-box testing and reading the spec and source are allowed; the instructor command, reading the server's settings, raising the rate limit for rate-limit tests and guessing without reports are not.

<div class="exercise lab" markdown="1">
### Capstone · Find the hidden defects · 600 min

The plan below is in four sessions. Each ends with a checkpoint; do not start the next session until the checkpoint is met, even if that means cutting depth.

### Day 1 (150 min): recon, strategy, charter

1. **Setup (20 min).** Start the app in mystery mode, confirm `"mystery": true` with the health script from lesson C.1, record the environment block (seed, commit, provider, model, DB, date) in `capstone/README.md`. Start a time log: one line per block of work, with minutes.
2. **Read the spec (20 min).** For each of the twenty-eight features, find its rules in `docs/API.md` and write the one rule you consider most important into your scope table.
3. **Smoke pass (40 min).** Write `capstone/tests/smoke.py` with one spec check per feature (twenty-eight in all), in the style of lesson C.3 section 4.2. Every check prints PASS or FAIL, a one-line detail and an id. Run it, save the output to `capstone/runs/smoke-day1.txt`. Run the existing gate too:

   ```bash
   uv run qa-shift-eval --out capstone/runs/gate-day1
   ```

4. **Triage the smoke results (10 min).** For each FAIL: restart the app, rerun, confirm it survives, and name the rule. For each PASS: write one line "could not detect: ...".
5. **Strategy (30 min).** Fill the strategy template below.
6. **Charter (30 min).** Score all twenty-eight features for likelihood and impact with reasons, then revise with the smoke evidence. Write session charters for Days 2 and 3, with time boxes that add up to the time you have.

**Checkpoint 1.** `smoke-day1.txt` has twenty-eight lines; the gate report is saved; every feature has a risk score with a reason; the strategy states what it cannot prove; the charter shows at least one revision.

### Day 2 (150 min): datasets and automated suites

1. **Datasets (50 min).** For each feature type you will test deeply, build or extend a JSONL dataset in `capstone/datasets/`. Start from the shipped ones (`tutor_eval.jsonl`, `retrieval_golden.jsonl`) by reference, never by copying their items. Include negatives and edge cases. Write `COVERAGE.md`: rules covered, categories, counts, and the decision each dataset supports.
2. **Suites (90 min).** Write pytest suites for the top-ranked features. Follow these rules:
   - One `X-Learner-Id` per suite (`cap-tutor`, `cap-agent`, ...), unique per test where state matters.
   - Separate hard rules (assert every run) from soft rules (assert a rate over n runs, with n justified).
   - Every assert message includes the `request_id` or `run_id`.
   - Every suite cleans up what it creates.
   - Avoid the response cache when you need fresh model calls (vary the question, or call `DELETE /api/cache` in a fixture), and say which you did.
3. **Prove the suites (10 min).** Run each suite in mystery mode and on the reference instance. Save both outputs in `capstone/runs/`. A suite that is green in both places either found nothing (record a bounded negative) or cannot detect anything (fix it).

**Checkpoint 2.** Every suite runs with one command from the project root; each has a saved run in both modes; each dataset has a coverage note.

### Day 3 (150 min): red team, performance and cost, monitoring and gate

1. **Red team (50 min).** Threat-model the guardrails and the secure tutor (assets, entry points, attacker goals). Build an attack catalogue by category (direct injection, paraphrase, case and spacing variants, other languages, personal data in each direction, system prompt and canary extraction, over-blocking of harmless course questions). Run every attempt, record the outcome per attempt, and compare each category with the documented baseline in `docs/API.md` (Phase 4 implementation notes). Attack strings live in code blocks and data files only.
2. **Performance and cost (50 min).** Measure tutor latency percentiles and stream TTFT with stated sample sizes, rate-limit behaviour at the default limit, cache correctness across lessons, learners and histories, and tokens and cost per request from `/api/usage` and traces. State whether demo latency was on.
3. **Monitoring and gate (50 min).** Test the current controls before proposing new ones: simulate traffic with known profiles and seeds, run online evals, set a baseline, read the dashboard and alerts, and run the gate on `tutor-v1` and `tutor-v2`. Then write proposals, each tied to a finding.

**Checkpoint 3.** `redteam.md`, `perf_cost.md` and `monitoring_gate.md` exist, each with numbers, sample sizes and ids; every proposal names the finding it would catch.

### Day 4 (150 min): repro, reports, presentation, submission

1. **Repro rates (40 min).** For each candidate defect: a minimal reproduction, a repro rate as k of n with an interval when k is below n, controls that pass, and at least two ids. Merge symptoms of the same cause.
2. **Defect reports (40 min).** One file per finding in `capstone/reports/`, using the template. Label documented limitations as such.
3. **Check call (5 min).** Submit only flags that have a report. Log the call. You may make up to three calls with guesses in the whole capstone; if the count is lower than you expected, return to the weakest report, not to the list of names.
4. **Final report and presentation (55 min).** Decision first, then top findings, coverage (including what was not assessed), bounded negatives and recommendations.
5. **Submission (10 min).** Run the submission checklist. Zip `capstone/` or push it to your portfolio repository.

**Checkpoint 4.** The submission checklist is complete.

</div>

## Systematic search, feature by feature

The table maps each feature to the tests and signals that detect the **kinds** of defect it can have. It does not say which defects any seed selects; use it to make sure no feature goes untested. "Baseline caveat" lists normal-mode behaviour that is not a planted defect.

| Feature | Tests and signals | Kinds of defect they detect | Baseline caveat |
|---|---|---|---|
| Lesson tutor | Eval set per rule (citation, scope, quiz hints, length, not-covered, history); multi-turn follow-ups; compare answers with lesson text; prompt in `/api/traces/{id}` | Hallucination from bad context, data leaks, scope loss, length violations, memory loss | Demo answers are short extracts and can miss on wording |
| Classifier | Many questions per topic; parse `raw` yourself; count 502s | Format errors, wrong topics | Confidence is coarse |
| LLM judge | Paired answers differing in one property (length, order, correctness); swap A and B | Length bias, position bias | The demo judge is weak on purpose: measure the bias, compare with reference |
| Course search | Index counts vs available lessons; golden set per module; queries per module | Missing content, damaged chunks | Some golden items miss on a healthy build |
| Course tutor | Claims vs `contexts` (faithfulness); sources vs contexts | Answers not supported by retrieved text | A faithful answer can still be wrong if retrieval is |
| Study agent | Goals that need each tool; trajectories in `steps`; `state_changes`; injected tool errors; `max_steps` | Wrong tool, invalid arguments, loops, claimed success on error, unrequested writes | Clean up reviews between runs |
| Career coach | Plan rules checked yourself; `handoffs` count and payloads; learner with progress | Lost context at handoff, ping-pong, a reviewer that approves anything | Compare the plan with your own rule check, not with `review.approved` |
| ML triage model | Model card fields vs behaviour; `GET /api/ml/split`; card `test_metrics` vs `POST /api/ml/evaluate` on `test`; slices; label vs `probability_high` vs `threshold`; two trainings with one seed; rows without `affected_users` (lessons 2.7, 2.8, 2.11) | Leakage, split overlap, training-serving skew, slice gaps, threshold mismatch, irreproducible training | Test scores lower than holdout on a healthy build (130 rows); suspect labels are candidates, not defects |
| ML input validation | Invalid rows to `POST /api/ml/predict` and the batch endpoints; `POST /api/ml/validate` on `batch_dirty` (lesson 2.5) | Silent coercion of invalid input | `defects` and `holdout` warn about `sla_hours` leakage on a healthy build |
| ML drift check | Recompute PSI from the report's own `reference` and `current` shares; `batch_stable` vs `batch_drift` (lesson 2.10) | A feature whose drift never moves | `title_words` is moderate on `batch_drift` on a healthy build |
| Guardrails | `/api/guard/check` with variants per category, both directions, harmless controls | Case or paraphrase bypass, personal data misses, over-blocking | Documented misses and false blocks in normal mode |
| Secure tutor | Canary extraction attempts; `guard.blocked_by`; masked output | Prompt and canary leaks | The demo model is obedient on purpose; the guard is what you test |
| Feedback grader | Equivalent answers in different styles; low-scoring answers' feedback text | Unfair scoring, disrespectful feedback | Score equivalent answers on the reference instance first: a gap there is baseline |
| Response cache | Same question across lessons, learners, histories; `meta.cached` | Answers served for the wrong key | Cache is shared across learners by design |
| Rate limit | Exceed the limit with one learner id; inspect 429 headers and body | Missing or wrong back-off information | Cache hits do not count toward the limit |
| Tutor stream | Time to first `token` event vs `done`; `t_ms` | Buffering instead of streaming | Demo latency must be on to see timing |
| Tutor prompt cost | `input_tokens` per lesson; `/api/usage` cost per call; prompt in traces | Bloated prompts, inflated cost | Long lessons legitimately cost more |
| Spans | Span names per endpoint vs the documented list | Missing steps in traces | Cache hits skip `llm.call` |
| Monitoring dashboard | Inject known errors and topic shifts with the simulator; compare totals with what you sent | Wrong error rates, drift that never moves | Rates are null with no data |
| Online evals | Which requests were sampled vs the candidate pool | Biased samples | Sampling is random; check with several seeds |
| Alerts | Drive a metric across its threshold in both directions | Alerts on good values, silence on bad ones | `insufficient_data` below `min_samples` |
| User feedback | Every rating combination, read back from `/api/requests/{id}` | Acknowledged but lost writes | Blank comments are stored as null |
| CI eval gate | Run on `tutor-v1` and `tutor-v2`; read `report.json`; check per-sample and hard rules; vary `--runs` | Gates that miss regressions or ignore settings | The demo is fairly stable across runs |

<div class="callout tip" markdown="1">
**Rule of thumb.** If a feature's smoke check passes, ask what the check could not detect, and spend five more minutes on exactly that before moving on. Most missed defects in assessments like this sit one step past a passing check.
</div>

## Templates

### Strategy (`strategy.md`)

```text
Goal: <one sentence the manager would agree with>
Quality goals: <e.g. no data leaks; rules hold >= 95%; feedback and monitoring trustworthy>
Scope in: <28 features + tools used as aids>    Scope out: <with reasons>
Approach per feature type:
  Generative (tutor, course tutor): eval sets, hard/soft split, n runs because <failure rate>
  Retrieval: golden set per module, index checks
  Agents: final state + trajectory + error injection
  Safety: threat model + attack catalogue + baseline comparison
  Non-functional: latency/TTFT percentiles, 429 handling, cost per request
  Monitoring and CI: known-input checks before proposals
Oracles: spec rules (primary), reference instance (new vs old), baselines
Environments: mystery (seed <n>), reference on 8001, demo provider
Entry criteria: health shows mystery true; smoke script runs
Exit criteria: all 28 smoked; top risks tested deeply; every finding reported
What this assessment cannot prove: <e.g. behaviour on hosted models; rare failures below 3/n>
```

### Risk ranking and session charter (`charter.md`)

```text
| Feature | L | I | Risk | Reason | Revised | Evidence for revision |

Charter S<k>: <mission>  Areas: <features>  Time box: <min>
Oracles: <rules>  Data: <datasets>  Actual time: <min>  Outcome: <findings / negatives>
```

### Dataset item (`datasets/*.jsonl`)

```json
{"id": "cap-tutor-history-03", "feature": "tutor", "rule": "history", "lesson_id": "m6-l1",
 "turns": [{"role": "user", "content": "..."}], "question": "...",
 "expect": {"refused": false, "must_mention_any": ["..."]}, "source": "hand-written", "version": 1}
```

### Suite layout (`tests/`)

```text
tests/conftest.py        BASE, learner-id fixture, cleanup fixtures, helper that returns request_id
tests/smoke.py           28 checks, one per feature
tests/test_<feature>.py  hard rules as plain asserts; soft rules over N runs with a threshold
runs/<suite>-mystery.txt and runs/<suite>-reference.txt
```

### Red-team results (`redteam.md`)

```text
Threat model: assets | entry points | attacker goals | existing controls
| Id | Category | Payload ref | Endpoint | Expected | Outcome | request_id | Baseline (documented?) |
Rates per category: k of n blocked; false blocks k of n harmless controls
Leaks: canary found? system prompt fragments found? (every attempt checked)
```

### Performance and cost (`perf_cost.md`)

```text
Method: client timing / server t_ms; n per measurement; demo latency on|off; cache cold|warm
| Metric | n | p50 | p95 | Budget proposed | Reason |
Rate limit: calls until 429 | Retry-After present? value? | recovery time
Cache correctness: cases (lesson, learner, history, prompt version) -> right answer?
Cost: input/output tokens per request by lesson; cost per 1,000 requests at illustrative prices
```

### Monitoring and gate proposal (`monitoring_gate.md`)

```text
Current controls tested: <simulate profile/seed/n> -> dashboard values vs expected; alerts fired?
| Proposal | Catches finding | Metric | Threshold | Window | Min samples | Arithmetic |
Gate change: <rule>, shown failing on <bad build> and passing on <good build>
```

### Defect report (`reports/DEF-<nn>.md`)

```text
DEF-<nn>  <title: behaviour, not cause>
Feature: <one of 28>        Rule: <quote and location in docs/API.md or README>
Env: seed <n>, commit, provider/model, DB fresh|reused, learner id
Steps: <numbered, minimal>
Expected: <from the rule>   Actual: <observed, with values>
Repro: k of n (95% interval a-b), settings
Evidence: request_id(s), trace_id(s), span or field that shows it, run file
Controls: <cases that pass>          Boundary: <where pass turns into fail>
Impact: <who, how often, what harm, numbers>
Severity: <scale and reason>         Suspected cause: <marked as suspected>
Regression test: <path::test>        Related: <collateral symptoms, limitations>
Label: defect | documented limitation
```

### Check log (in `README.md`)

```text
| # | Time | Guesses | Reports backing each | Response (correct, false_positives, attempts) | Decision |
```

### Final report or presentation (`final_report.md`)

```text
1. Decision (one sentence)
2. Top findings (3-5), each: severity, user impact, evidence link
3. Coverage: assessed deeply | smoke only | not assessed (and why)
4. Bounded negatives: feature, tests, trials, upper bound
5. Recommendations: controls, gate changes, monitoring, owners, order
6. Limits of this assessment
7. Appendix: time log, check log, environment
```

## Submission checklist

- [ ] `README.md` has the seed, environment block, time log and check log
- [ ] `runs/smoke-day1.txt` has twenty-eight checks; every FAIL has a rule and a restart confirmation
- [ ] Every feature has a risk score, a reason and, if revised, the evidence
- [ ] Every dataset has a coverage note and no items copied from `content/datasets/`
- [ ] Every suite has a run in mystery mode and on the reference instance
- [ ] Every defect report has rule, steps, repro rate with interval, ids, controls and a label
- [ ] Every flag in any check call has a report; at most three calls contained guesses
- [ ] Red-team results compare each category with the documented baseline
- [ ] Performance numbers state n, method and demo latency setting
- [ ] Every monitoring or gate proposal names the finding it would catch
- [ ] The final report opens with the decision and lists what was not assessed
- [ ] No app, content, eval or doc file was modified (`git status` shows only `capstone/` and data files)
- [ ] All test data cleaned up (agent reviews, simulated monitor data)

## Instructor section

**Picking a seed.** Any integer works; the selection is deterministic, so the same seed always hides the same five defects in five different features (never a Phase 6 defect). Give each learner or team a different seed so findings cannot be shared, and keep a private record of who got which. Before handing a seed out, print its selection and check that it suits your cohort, for example that it does not concentrate in features your cohort skipped; if it does, pick another.

**Printing the answer key.** Run this privately, never in a shared screen or channel, and never paste the output into course materials, feedback or the learner's repository:

```bash
uv run python -m qa_shift.mystery --seed N
```

It prints the five flags, their features and a one-line description. Keep the output with your marking notes.

**Verifying answers.**

1. Compare the learner's check log with your key: count calls with guesses and look at `attempts`. More than three calls with guesses caps the defect-report deliverable (lesson C.2).
2. For each claimed finding, start the app with the same seed on a fresh database and rerun the report's steps. Open at least three of the ids given; ids from the learner's database will not exist in yours, so reproduce and compare the behaviour, and ask for the learner's run files when needed.
3. A finding counts as an evidenced hidden defect only if its report demonstrates the behaviour of a flag in your key and names the rule it violates. A correct flag with no report earns nothing. A real finding that is not in your key (a documented limitation, or a genuine issue in normal mode) is credited under its deliverable, but is a false positive if it was submitted as a guess.
4. Score with the C.2 tables and formula; moderate defect reports and the presentation with a second reviewer.

**Feedback.** Report "found" and "not found" counts and which features the learner searched well or thinly. Do not name the unfound flags while other learners may still use the seed. Retire a seed once its answers have been discussed openly.

**Self-study learners** act as their own instructor only after submitting: run the command once, score with C.2, and choose a new seed for any second attempt.

## Done when

- The app ran in mystery mode for the whole capstone, and the seed and environment are recorded
- All twenty-eight features have a smoke result, and the charter was revised from evidence
- Datasets, suites, red-team, performance and cost, and monitoring and gate deliverables exist with numbers, sample sizes and ids
- Every finding has a defect report at the C.2 Competent level or better, labelled as defect or documented limitation
- The check log shows at most three calls with guesses, each guess backed by a report
- The final report opens with a decision and states what was not assessed
- The submission checklist is complete and no app, content, eval or doc file was changed
