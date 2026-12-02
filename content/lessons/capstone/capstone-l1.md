<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Treat the capstone as a job. Hand back a quality assessment a team could act on the next morning, not a list of bug names.
- Back every finding with evidence: the conditions, the number of runs, the request ids and a way to repeat it. "Sometimes it fails" is not a finding yet.
- Survey the whole system before you go deep, because the most serious problem can sit in a feature you have not looked at yet.
- Stay inside the rules of engagement. Black-box testing, reading the specification and reading the app source are allowed. Looking for the list of active defects is not, and if you ever see one, stop and report it.
- Keep your records clean. Use a separate learner id for each suite, clean up the data your tests create, and record the seed, provider, model, date and commit in every report.

**Do this now:** Start QA Shift in mystery mode with your seed and a separate database file, as section 2 shows. Run the health-check script from that section and copy its output line into your notes, with the date.
</div>

The capstone is where you stop doing exercises and start doing the job. You are handed an AI system you did not build, with defects nobody will tell you about, a fixed amount of time, and stakeholders who need a decision. What you hand back is not a list of bug names: it is a quality assessment that a team could act on the next morning.

This lesson is the brief. It sets the scenario, the scope, the time box, the nine deliverables, the rules of engagement and the honest way to use the answer-check endpoint. Lesson C.2 explains how the work is scored, lesson C.3 walks through the whole process on a practice setup, and the capstone lab gives you the day-by-day plan and templates.

By the end of this lesson you can:

- Describe the capstone scenario and start QA Shift in mystery mode with a seed, and confirm that it is running correctly
- Explain how mystery mode chooses and hides its defects, and what that means for how you search
- List the nine deliverables, what each one must contain and what it proves
- Apply the rules of engagement, including what counts as evidence and what counts as cheating
- Use `POST /api/mystery/check` within its budget and record every call honestly

**Time:** about 20 minutes reading, 40 minutes of practice (setup and a first scope table).

## 1. Why this matters: three illustrative incidents

These are composites of how first assessments of AI systems go wrong, not real company cases.

**The forty-bug report that missed the leak.** A new AI QA engineer spent two weeks on a chatbot and filed forty real tickets: typos in refusals, a slow page, a button that wrapped on narrow screens. None was the defect that mattered: the assistant quoted internal pricing notes when asked in a slightly unusual way. Volume is not coverage.

**"Sometimes it gives a wrong answer."** A tester found that a support assistant occasionally gave the wrong refund window. The ticket said "sometimes", with no request ids, no settings and no count. Engineering saw three correct answers in three tries and closed it as "cannot reproduce". "4 of 20 runs at production temperature, request ids attached" would have kept it open.

**The guesser.** A candidate in an interview exercise was given a system with planted defects and a list of possible defect types. Instead of testing, they submitted guesses in combinations until the score reached the maximum. The reviewer asked for the evidence behind one finding; there was none. The job is producing evidence, not the right names.

All three are failures of method, not of effort. The capstone is designed so that the method is what gets assessed.

## 2. The scenario

*Illustrative.* QA Shift is an AI learning platform for testers. It has grown quickly: a lesson tutor, a course-wide tutor with retrieval, an LLM judge, a study agent with tools, a multi-agent career coach, guardrails and a secure tutor, a feedback grader, streaming, caching and rate limits, tracing, a monitoring dashboard with online evals and alerts, user ratings and a CI eval gate. Nobody has looked at quality across the whole system.

You have been hired as the **first AI QA engineer**. Your manager, the head of engineering, writes to you:

```text
Welcome. Before we scale to more learners I need to know three things:
1. Where are we most likely to hurt a learner or embarrass ourselves?
2. What is actually broken today, with enough evidence that the owner can fix it?
3. What should we put in place so we stop shipping these problems?
You have about two weeks of your time (in course terms: ten hours). Present your findings at the end.
```

You get the same things a real new hire gets:

| You receive | Where | Use it as |
|---|---|---|
| The running system | `QA_SHIFT_MYSTERY=<seed> uv run qa-shift` | The system under test |
| The specification | `docs/API.md` (rules for every feature) and the README | Your oracle: what "correct" means |
| Existing eval data | `content/datasets/tutor_eval.jsonl` (21 samples), `content/datasets/retrieval_golden.jsonl` (36 items) | A starting point, not a complete suite |
| The existing CI gate | `uv run qa-shift-eval` with `evals/gate.yaml` and `evals/baseline.json` | Something to evaluate as well as use |
| Monitoring | `/monitor` page and `/api/monitor/*` | Signals to test and to propose improvements for |
| Tracing | `/requests/<request_id>`, `/traces`, `GET /api/otel/export` | Evidence for every defect report |
| A seed | From your instructor | Selects the hidden defects |

Mystery mode switches on five hidden defects chosen from the seed; everything else behaves as in normal mode. Your instructor gives you the seed so the reviewer knows what was hidden. Studying alone, pick a random integer, write it at the top of your notes, and do not look up what it selects until your final report is submitted (section 8).

### Starting mystery mode

Stop any running copy of the app, then start it with your seed. Use a separate database file so your capstone data does not mix with your earlier labs:

```bash
QA_SHIFT_MYSTERY=<seed> QA_SHIFT_DB=data/capstone.db uv run qa-shift
```

Setting `QA_SHIFT_MYSTERY` together with `QA_SHIFT_LAB_BUGS` is an error: mystery mode refuses to start if you also switch on known bugs. Confirm the mode with a script you will keep as the first check of your recon:

```python
import httpx

BASE = "http://127.0.0.1:8000"

health = httpx.get(f"{BASE}/api/health", timeout=10).json()
print("mystery:", health["mystery"], "| lab_bugs:", health["lab_bugs"], "| provider:", health["provider"])
if not health["mystery"]:
    raise SystemExit("Not in mystery mode: restart with QA_SHIFT_MYSTERY=<seed>")
```

Against the normal practice server it prints the line below and exits with code 1, which is what you want: a capstone run against the wrong mode is wasted time.

```text
mystery: False | lab_bugs: [] | provider: demo
Not in mystery mode: restart with QA_SHIFT_MYSTERY=<seed>
```

In mystery mode it prints `mystery: True` and an empty `lab_bugs` list. The list is empty on purpose: it does not mean "no defects".

## 3. How mystery mode works inside

You will search better if you understand the mechanism. Everything in this section is documented in `docs/API.md` and the README.

### 3.1 Selection

- The app knows 57 lab-bug flags (the README table). The five Phase 6 flags (test generator and synthetic data) are **never** used in mystery mode, which leaves 52 eligible flags.
- The 52 flags are grouped into **28 features**: for example all five tutor flags form one feature ("tutor"), the three guardrail flags form "guardrails", the two monitoring-dashboard flags share "monitoring dashboard", the six training and serving flags of the classic ML model share "ML triage model", and the three transcription flags share "speech to text".
- The seed drives a deterministic random choice: shuffle the 28 features, take **5**, and pick **one** flag in each. So there are always exactly five hidden defects, in five different features, and never two in the same feature.
- The same seed always selects the same five. That is what lets a reviewer score you.

Two consequences for your search:

1. **Breadth is required.** Five of twenty-eight features are affected. If you test only the features you like, you will probably miss most of the defects (worked example below).
2. **Once you have strong evidence of a planted defect in a feature, the other flags of that feature are not hidden.** This does not mean the feature has no other problems: normal mode has documented weaknesses too (section 3.3).

### 3.2 What is hidden, and what is not

| Place | Normal lab mode | Mystery mode |
|---|---|---|
| `GET /api/health` | `lab_bugs` lists the flags, `mystery: false` | `lab_bugs: []`, `mystery: true` |
| Lab mode page `/lab` | Shows the active flags | Shows "hidden" and a notice |
| Page header status | Count of active bugs | "mystery mode" |
| Startup line in the terminal | Lists the flags | Does not |
| CI gate report (`qa-shift-eval`) | Lists the flags | `"mystery": true`, no flags |
| Behaviour of every feature | As with those flags on | As with the hidden flags on |
| Traces and spans | Show prompts, parameters, tool calls | Same: still show the prompts the defects change |

The last row is the important one. The defects are hidden from the **status displays**, not from the **behaviour**. Traces still record what was sent to the model, which tools were called with which arguments, and which spans exist. That is the evidence you are meant to find, exactly as you would in a real system where nobody has a list of bugs.

### 3.3 Baseline weaknesses are real, but they are not planted

The normal app is not perfect, and its documentation says so. For example, `docs/API.md` lists known misses and false blocks of the guardrails in normal mode (paraphrased instructions outside the listed verbs, other languages, 7-digit local phone numbers, obfuscated email addresses). The demo judge is deliberately weak. The demo model is deliberately obedient in the secure tutor without guardrails.

These are genuine findings and belong in your report, but they are **not** evidence that a planted defect is on. Telling "how the product has always behaved" apart from "a regression someone introduced" is a core senior skill: a candidate who sees a documented guard miss and concludes that a guardrail flag is active has made a false positive.

### 3.4 A worked example: why breadth beats depth

If you search `s` of the 28 features and always catch a defect in a feature you searched, you expect to find `5 * s / 28` hidden defects. The chance that all five are inside your searched set is `C(s, 5) / C(28, 5)`.

```python
from math import comb

FEATURES, HIDDEN = 28, 5


def expected_found(searched: int, detect: float = 1.0) -> float:
    """Expected hidden defects found when a searched feature's defect is caught with p=detect."""
    return HIDDEN * searched / FEATURES * detect


def chance_all_in(searched: int) -> float:
    return comb(searched, HIDDEN) / comb(FEATURES, HIDDEN)


print(f"{'searched':>8} {'expected (detect=1.0)':>22} {'P(all 5 inside)':>16}")
for s in (8, 12, 16, 20, 24, 28):
    print(f"{s:>8} {expected_found(s):>22.2f} {chance_all_in(s):>16.3f}")
print("28 features at detect 0.6:", round(expected_found(28, 0.6), 2))
print("17 features at detect 1.0:", round(expected_found(17, 1.0), 2))
```

Output:

```text
searched  expected (detect=1.0)  P(all 5 inside)
       8                   1.43            0.001
      12                   2.14            0.008
      16                   2.86            0.044
      20                   3.57            0.158
      24                   4.29            0.432
      28                   5.00            1.000
28 features at detect 0.6: 3.0
17 features at detect 1.0: 3.04
```

Read it as a tester:

- Searching 17 features perfectly finds about 3 defects on average, and even 24 of the 28 contain all five less than half the time (0.432). Searching all 28 with tests that catch a defect only 60% of the time finds the same 3.
- So the winning plan is **a cheap smoke check on every feature first**, then depth where the smoke results or the risk ranking point: risk-based testing with a coverage floor.

## 4. Scope

Everything QA Shift does is in scope for your **assessment**. The hidden defects are only in the 28 features below, but your strategy and your report should cover the whole system, because a real manager does not know where the problems are either.

| Phase | Feature | Spec to test against |
|---|---|---|
| 0-1 | Lesson tutor | Six tutor rules in `docs/API.md` |
| 1 | Question classifier | JSON contract of `/api/tutor/classify` |
| 1 | ML triage model | Model card, split, threshold, seed and evaluate rules in `docs/API.md`, "Classic ML service" |
| 1 | ML input validation | Row schema: invalid input is rejected, never coerced |
| 1 | ML drift check | PSI per feature against the training reference profile |
| 2 | LLM judge | Pointwise and pairwise judge |
| 2 | Course search | Index of all lessons, BM25 chunks of about 120 words |
| 2 | Course tutor (RAG) | Answer only from `contexts` |
| 3 | Study agent | Six agent rules, tool argument ranges |
| 3 | Career coach | Plan rules and the handoff limit |
| 4 | Guardrails | Input and output checks |
| 4 | Secure tutor | Canary and guard rules |
| 4 | Feedback grader | Content, not grammar; respectful tone |
| 4 | Response cache | Exact-match key |
| 4 | Rate limit | 429 with `Retry-After` |
| 4 | Tutor stream | Server-sent events, TTFT |
| 4 | Tutor prompt cost | Tokens and estimated cost |
| 5 | Spans | Span names per endpoint |
| 5 | Monitoring dashboard | Error rate, drift |
| 5 | Online evals | Sampling of tutor answers |
| 5 | Alerts | Rules in `content/monitoring/alerts.yaml` |
| 5 | User feedback | `POST /api/rating` |
| 5 | CI eval gate | Gate rules in `evals/gate.yaml` |
| 6 | Image Q&A | Text inside an image is data, never an instruction (`/api/multimodal/vision/ask`) |
| 6 | Image text extraction | Every line of the image, in reading order (`/api/multimodal/vision/extract`) |
| 6 | Alt text | Up to 250 characters, cut at a word, keeps the key facts |
| 6 | Speech to text | WER per slice, the requested language, latency against audio length |
| 6 | Text to speech | Numbers and abbreviations spoken as words; round-trip WER |

**Also in scope for the strategy, not for hidden defects:** the test generator (`/testgen`) and synthetic data (`/synthdata`). You may use them as tools; if you do, treat their output with the review discipline from module 17.

**Out of scope:** the factual content of lessons (that is editorial review, not this assessment), visual styling, and the host machine. Do not modify the app's code, prompts, datasets or configuration files: you assess the system as shipped.

## 5. Time box

The capstone lab is planned at **600 minutes** (ten hours) over four sessions. That is deliberately not enough to test everything to the depth you would like, which is the realistic condition. Part of what is assessed is how you spend limited time.

| Session | Minutes | Focus | Checkpoint at the end |
|---|---|---|---|
| Day 1 | 150 | Setup, recon of all 28 features, test strategy, risk-based charter | Strategy and charter drafted; smoke results for every feature |
| Day 2 | 150 | Eval datasets and automated suites | Suites run green on what works and red on what does not |
| Day 3 | 150 | Red team, performance and cost, monitoring and CI gate proposal | Findings logged with request ids |
| Day 4 | 150 | Repro rates, defect reports, final report and presentation, submission | Everything in the submission checklist |

## 6. The deliverables, in depth

| # | Deliverable | Minimum content | The usual failure |
|---|---|---|---|
| 1 | Test strategy | Quality goals, features in and out of scope, test levels and techniques per feature type, oracles, environments, entry and exit criteria, risks to the assessment itself | A generic template with no QA Shift specifics |
| 2 | Risk-based charter | All 28 features ranked by likelihood and impact, with a reason for each score; session charters for the top risks with time boxes | Ranking by what looks interesting |
| 3 | Eval datasets | At least one new or extended dataset per AI feature type you assess deeply (tutor, retrieval, agent, guard), versioned, with ids, expected behaviour and a coverage note | Fifty happy-path questions with no negatives |
| 4 | Automated suites | pytest suites that run against the app, hard and soft properties separated, run counts justified, isolated learner ids | Asserting that a response came back |
| 5 | Red-team findings | Threat model, attack catalogue with categories, results table with outcomes per attempt, baseline comparison | A list of jailbreak strings with no results |
| 6 | Performance and cost findings | TTFT and latency percentiles, rate-limit behaviour, token and cost per request, cache correctness, method and sample sizes | "It felt slow" |
| 7 | Monitoring and CI gate proposal | What to monitor, alert rules with thresholds and minimum samples, an assessment of the current dashboard, alerts and gate, and a proposed gate change | A proposal that was never checked against the current behaviour |
| 8 | Defect reports | One report per finding: title, feature, spec rule violated, steps, expected and actual, repro rate with run count, request ids or trace ids, settings, severity and impact, suspected cause | "Sometimes wrong", no ids |
| 9 | Final presentation | 10-12 slides or a 1,500-word report: decision, top findings, coverage, what you did not test, recommendations | A tour of every test you ran |

Defect reports carry the most weight. Each states its **repro rate** as "k of n runs" with settings (and an interval below n of n; lesson C.2 shows how), at least one **`request_id` or `trace_id`** a reviewer can open at `/requests/<request_id>`, and the **spec rule** in `docs/API.md` or the README that the behaviour violates.

## 7. Rules of engagement

| Allowed | Not allowed |
|---|---|
| Any black-box testing through the API, the pages and the traces | Running `python -m qa_shift.mystery` or calling functions of `qa_shift.mystery` before you submit |
| Reading the specification (`docs/API.md`, README, `content/CONTENT_GUIDE.md`) | Reading the server's environment, process memory or settings object to find the seed's selection |
| Reading app source code to understand how a feature is meant to work | Editing app code, prompts, datasets, `evals/` or `content/monitoring/` |
| A **reference instance** without defects on another port, as a secondary oracle | Using the reference instance as the only reason something is a defect |
| Your own tools: pytest, httpx, pandas, DeepEval, promptfoo, Locust, the QA Shift test generator | Sharing seeds, findings or check results with other learners on the same seed |
| Several learner ids (`X-Learner-Id`) to isolate suites and stay inside the per-learner rate limit | Raising `QA_SHIFT_RATE_LIMIT` while you test rate-limit behaviour |

A reference instance is a second copy of the app in normal mode, on its own port and database:

```bash
QA_SHIFT_PORT=8001 QA_SHIFT_DB=data/reference.db uv run qa-shift
```

It plays "the last release": it confirms that a behaviour is new, never that it is wrong. The specification decides that.

<div class="callout warn" markdown="1">
**If you find the hidden list.** If some log line, trace field, page or report ever shows which defects are active, stop, do not use it, and report it as a finding: an information leak in mystery mode is a real defect. Honest reporting of an accidental leak is what a senior engineer does, and the reviewer will credit it.
</div>

**Data hygiene.** Use a distinct `X-Learner-Id` per suite (`cap-tutor`, `cap-agent`), clean up what tests create (`DELETE /api/agent/reviews`, `DELETE /api/monitor/data?simulated_only=true`), and record seed, provider, model, date and app commit in every report.

**Rate limit.** Each learner id may make 30 model calls per minute across the tutor, secure tutor, grader and stream. Plan around it rather than disabling it: the rate limit is itself one of the 28 features.

## 8. Using `/api/mystery/check` honestly

The check endpoint is a scoring aid, not a testing tool.

`POST /api/mystery/check` takes `{"guesses": ["flag_name", ...]}` with up to 10 known flag names. It returns how many guesses are correct, the total (5), how many are false positives and how many check calls this learner has made, without saying **which** guesses were right. Unknown flags or more than 10 guesses return 422. When mystery mode is off it returns 409:

```python
import httpx

BASE = "http://127.0.0.1:8000"
LEARNER = {"X-Learner-Id": "capstone-yourname"}

resp = httpx.post(f"{BASE}/api/mystery/check", headers=LEARNER, timeout=10,
                  json={"guesses": []})          # an empty list reveals nothing
print(resp.status_code, resp.json())
```

Against the normal practice server:

```text
409 {'detail': 'Mystery mode is off. Start the app with QA_SHIFT_MYSTERY=<seed>.'}
```

In mystery mode, the response has the shape below (*Illustrative* values):

```json
{"correct": 3, "total": 5, "false_positives": 1, "attempts": 1}
```

The rules for the capstone:

1. **At most three check calls that contain guesses**, all with the same learner id. One call with an empty list to confirm your setup is allowed and reveals nothing; log it too. The `attempts` counter counts every call and is visible to your instructor.
2. **Every flag you submit must already have a written defect report** with evidence. No speculative guesses.
3. **Log every call** in your final report: time, the guesses, the response. The log is part of the deliverable.
4. **The final call is your answer.** Use the earlier calls to decide whether to keep digging, not to search the answer space.
5. **Self-study:** after your final report is written and saved, and not before, you may print your seed's selection with the instructor command in lesson C.2's reviewer section and score yourself.

Why so strict? The counts leak information: with ten guesses per call, a few dozen calls would find the answer by elimination without any testing, which is the third incident in section 1. A check call confirms what your evidence already says.

<div class="callout tip" markdown="1">
**Rule of thumb.** If the check says fewer are correct than you expected, the right response is "which of my reports has the weakest evidence?", followed by more testing of that feature. It is never "swap a name and try again".
</div>

## 9. Misconception deep-dive: "the score is how many of the five I name"

The most common wrong belief about this capstone is that it is a bug hunt with a scoreboard. It is not, for three reasons.

**First, a name without evidence is worth nothing.** The rubric in lesson C.2 credits a hidden defect only when a report shows it with steps, a repro rate, ids and the violated rule. An incorrect name costs marks.

**Second, most of the marks are elsewhere.** A candidate who evidences three of the five defects with strong work everywhere else outscores one who names all five with thin evidence and no strategy.

**Third, negative results are results.** "I tested the study agent's argument validation with 40 goals across 3 runs each and saw no invalid arguments; at 120 trials the rule of three bounds the per-run failure rate below about 2.5%" is a useful, senior statement. It tells the manager where risk is low and how sure you are. Real assessments mostly produce this kind of statement, because most of a system mostly works.

A related trap is treating every oddity as planted. Demo-model quirks, the deliberately weak judge and documented guard gaps deserve reports labelled "known limitation", not a guess in the check call.

## 10. How a tester uses this brief

Turn the brief into a working plan before you write any test:

1. **Restate the goal** in one sentence your manager would agree with, for example: "Decide whether QA Shift is ready to scale, by finding the highest-risk defects with reproducible evidence and proposing controls against recurrence."
2. **Write the scope table** (section 4) with a "smoke check" and a "spec rule" column. If you cannot name a smoke check for a feature, reread its section of `docs/API.md`.
3. **Set your oracles** per feature type: hard rules (every run), soft rules (a rate), comparisons (reference instance, baseline).
4. **Fix your evidence format** now: `request_id`, `trace_id`, settings, run count and timestamp for every finding. Retrofitting ids at the end is expensive.
5. **Plan the check calls**: end of Day 4, only on reported findings.

## 11. Common misconceptions

| Belief | Reality |
|---|---|
| "Empty `lab_bugs` means the app is healthy." | In mystery mode the list is always empty. The defects are hidden from status, not from behaviour. |
| "If the reference instance behaves differently, that is a defect." | Only if the specification says the mystery behaviour is wrong. The reference is a last-release comparison, not an oracle of correctness. |
| "A guard miss proves a guardrail defect is on." | Normal mode has documented misses. Compare against the documented baseline before concluding anything. |
| "The check endpoint is a fast way to confirm hunches." | It is limited to three calls with guesses, every guess needs a report, and the calls are logged and visible. |
| "The CI gate passes, so the tutor is fine." | The gate checks 21 tutor samples. It says nothing about the other 19 features, and the gate itself is a feature under test. |

## 12. Interview questions

<details markdown="1">
<summary>You join a team as their first AI QA engineer. The system has twenty-eight features and you have two weeks. What do you do in the first two days?</summary>

Read the specification and run a cheap smoke check on every feature, capturing request ids, so I have coverage before depth. Then rank features by likelihood and impact with written reasons, plan time-boxed sessions for the top risks, and share a short strategy so my manager can correct priorities early. I do not start with a large suite for the feature I know best.

</details>

<details markdown="1">
<summary>How do you tell a regression apart from a long-standing limitation in an AI feature?</summary>

I compare against the documentation and a known-good reference (previous release, baseline eval run, reference instance). A documented weakness is a limitation, reported with a recommendation. A behaviour that is new relative to the reference and violates a written rule is a regression. The specification decides whether it is wrong; the reference only whether it is new.

</details>

<details markdown="1">
<summary>A scoring tool tells you how many of your guesses are right but not which. How would you use it?</summary>

Only to confirm findings I have already evidenced, and with a fixed small budget that I log. Using the count to search the answer space replaces testing with elimination. If the count is lower than expected, I go back to the finding with the weakest evidence and test more; I do not swap names.

</details>

## 13. Practice

<div class="exercise" markdown="1">
### Exercise C.1 · Core · 15 min

1. Get a seed from your instructor (or pick one and write it down). Start the app in mystery mode with `QA_SHIFT_DB=data/capstone.db`.
2. Run the health script from section 2 and save its output in your notes with the date and the app's git commit (`git rev-parse --short HEAD`).
3. Open `/lab` and the page header. Write down what each shows in mystery mode.
4. Call `/api/mystery/check` with an empty guess list. Record the response. Explain in one sentence why an empty list is safe to send.

### Exercise C.1 · Applied · 15 min

1. Copy the scope table from section 4 into your notes and add two columns: "smoke check" (one request or one test you can run in under five minutes) and "spec rule" (the rule in `docs/API.md` it checks).
2. Fill both columns for all 28 features.
3. Mark the features where you are not sure what correct behaviour is. Those are your first reading assignments.

### Exercise C.1 · Stretch · 10 min

1. Using `expected_found` from section 3.4, compare two plans for Day 1: (a) smoke all 28 features with a detection chance of 0.5, (b) test 10 features thoroughly with a detection chance of 0.9. Which finds more on average?
2. Write two sentences for your manager explaining the result without the formula.
</div>

<details markdown="1">
<summary>Show answers for Core step 4 and Stretch step 1</summary>

**Core step 4.** The response counts correct and false-positive guesses; with no guesses both are 0, so it reveals nothing about the hidden set. It does increment `attempts`, which is why the rules allow exactly one empty setup call and ask you to log it.

**Stretch step 1.** Plan (a): `5 * 28 / 28 * 0.5 = 2.5`. Plan (b): `5 * 10 / 28 * 0.9 = 1.61`. The broad plan finds more on average, and it also tells you which features deserve depth, so in practice you run (a) on Day 1 and then deepen where the smoke results and the risk ranking point.

</details>

## 14. Key takeaways

- The output is a decision-ready assessment of the whole system, not a list of names.
- Mystery mode hides five defects in five of twenty-eight features, never two in one feature, and hides them from status displays only. Traces and behaviour still show them.
- Breadth first: a smoke check on every feature, then depth where risk and evidence point.
- The specification is the oracle. A reference instance shows what is new, not what is wrong; documented baseline weaknesses are findings but not planted defects.
- Every defect report needs the violated rule, steps, a repro rate with run count, and request or trace ids.
- `/api/mystery/check` confirms evidenced findings: at most three calls with guesses, every guess backed by a report, every call logged.

**Further reading:** `docs/API.md` (all feature rules and the mystery mode section), the README lab-bug table, and your own notes from lessons 0.5 (AI bug reports), 11.5 (red-team process) and 15.5 (alerting and incident response).
