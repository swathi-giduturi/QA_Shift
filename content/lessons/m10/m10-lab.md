<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Turn each plan rule of the coach into an automated check, using an oracle that works from the outside.
- Assert on the handoff log as well as the final plan: its shape, the context each handoff carries, the verdicts and the cost.
- Choose test goals that make the planner fail, because that is how you measure the reviewer.
- Attribute each planted bug to the boundary or agent where it lives, and name the test that proves it.
- Build a catch matrix from your own runs. A test that never fails has not shown it can catch anything.

**Do this now:** Start QA Shift with `uv run qa-shift` and check `GET http://127.0.0.1:8000/api/health`. Confirm that `lab_bugs` is empty. Then run one plan goal on the coach and write down which of the five plan rules the result appears to satisfy.
</div>

In this lab you test the QA Shift career coach as a team, not as a single model. You write tests for every plan rule using `check_plan`-style checks on `/api/coach/run` results, add assertions on the handoff log, and then restart the app with each of the three multi-agent lab bugs (`handoff_drop_context`, `handoff_ping_pong`, `reviewer_rubber_stamp`) to find out which of your tests catch which bug. You finish with a catch matrix and a short findings report.

By the end of this lab you can:

- Turn the coach's five plan rules into automated checks with a black-box oracle
- Assert on the handoff log: shape, context, verdicts and cost
- Choose test goals that make the planner fail, so that the reviewer can be measured
- Attribute each planted bug to the boundary or agent where it lives, with the test that proves it

**Time:** about 150 minutes: 10 setup, 20 exploring, 35 plan-rule tests, 30 handoff-log tests, 35 bug hunt, 20 report.

## Before you start (10 min)

- QA Shift running locally: `uv run qa-shift`, then `GET http://127.0.0.1:8000/api/health` must show `"lab_bugs": []`.
- A Python project with `httpx` and `pytest` (your Lab 10 project works). Create a folder `coach_lab/` in it.
- Copy `coach_oracle.py` from lesson 10.3 into `coach_lab/`. It builds the course order from `GET /api/course` and applies plan rules 1 to 4. Rule 5 (at most 6 handoffs) is checked on the log.
- Read the "Career coach (multi-agent)" section of `docs/API.md` once more. The plan rules there are the spec you are testing.

**Test data.** Every test in this lab uses its own learner id (`X-Learner-Id`) with exactly two completed lessons, `m0-l1` and `m0-l2`, set up at the start and removed at the end. Rule 2 ("no completed lessons") cannot be tested without completed lessons, and the `handoff_drop_context` bug cannot show without them. Coach runs are stored in the app database and there is no endpoint to delete them; a fresh learner id per session keeps your runs apart from anyone else's.

<div class="callout tip" markdown="1">
**Demo results are demo results.** The demo provider is deterministic and follows fixed planning rules, so every number in the solutions should match yours exactly unless the course outline has changed. On Ollama or Claude the plans and the number of revisions will differ. The rules, and which test catches which bug, are what carry over.
</div>

## Part 1: Explore the team (20 min)

1. Open `/coach` and run "Plan my next lessons". Then, for your own learner id, mark `m0-l1` and `m0-l2` complete with `POST /api/progress/{lesson_id}/complete` and run it again through the API. Compare the first week of the two plans.
2. Run these four goals through the API with your learner id, and for each write down the number of handoffs, the `(from, to)` pairs, every reviewer issue, `stop_reason` and `len(meta.trace_ids)`:
   - "Plan my next lessons"
   - "Plan my next lessons, 4 lessons a week for 2 weeks"
   - "Plan the agent modules, 8 lessons a week"
   - "Plan m1-l2, m0-l3 and m0-l1 for me"
3. Two of the four goals make the planner break a rule on its first attempt. Which two, which rules, and why are those goals essential for testing the reviewer?
4. Open the traces of one run (`GET /api/traces/{id}` for each id in `meta.trace_ids`) and confirm that both agents received a PROGRESS section.

## Part 2: Tests for every plan rule (35 min)

Create `coach_lab/test_coach_team.py`. Start with fixtures and the plan-rule tests below; Part 3 adds the handoff-log tests to the same file.

```python
import uuid

import httpx
import pytest

from coach_oracle import MAX_HANDOFFS, course_order, plan_issues

BASE = "http://127.0.0.1:8000"
COMPLETED = ["m0-l1", "m0-l2"]
ALLOWED = {("orchestrator", "planner"), ("planner", "reviewer"),
           ("reviewer", "planner"), ("reviewer", "orchestrator")}

GOALS = {
    "default": "Plan my next lessons",
    "paced": "Plan my next lessons, 4 lessons a week for 2 weeks",
    "too_fast": "Plan the agent modules, 8 lessons a week",
    "named_bad": "Plan m1-l2, m0-l3 and m0-l1 for me",
}


@pytest.fixture(scope="session")
def learner() -> str:
    return f"lab11-{uuid.uuid4().hex[:8]}"


@pytest.fixture(scope="session")
def client(learner):
    with httpx.Client(base_url=BASE, timeout=60, headers={"X-Learner-Id": learner}) as c:
        for lid in COMPLETED:
            assert c.post(f"/api/progress/{lid}/complete").status_code == 200
        yield c
        for lid in COMPLETED:
            c.delete(f"/api/progress/{lid}")


@pytest.fixture(scope="session")
def order(client) -> list[str]:
    return course_order(client)


@pytest.fixture(scope="session")
def runs(client) -> dict[str, dict]:
    out = {}
    for name, goal in GOALS.items():
        resp = client.post("/api/coach/run", json={"goal": goal})
        assert resp.status_code == 200, resp.text
        out[name] = resp.json()
    return out


# Plan rules ------------------------------------------------------------------------
@pytest.mark.parametrize("name", GOALS)
def test_run_ends_with_an_approved_plan(runs, name):
    run = runs[name]
    assert run["stop_reason"] == "final", (name, run["stop_reason"], run["review"])
    assert run["review"] == {"approved": True, "issues": []}


@pytest.mark.parametrize("name", GOALS)
def test_final_plan_obeys_every_rule(runs, order, name):
    assert plan_issues(runs[name]["plan"], order, COMPLETED) == [], name


@pytest.mark.parametrize("name", GOALS)
def test_handoff_budget(runs, name):
    assert len(runs[name]["handoffs"]) <= MAX_HANDOFFS


def test_plan_is_not_empty(runs):
    assert all(runs[n]["plan"] and all(w["lesson_ids"] for w in runs[n]["plan"]) for n in GOALS)
```

Run it: `uv run pytest -q coach_lab/test_coach_team.py`. All tests should pass on the clean app.

Things to notice:

- The `runs` fixture calls the coach once per goal for the whole session, and each test checks a different property of the same runs (the pattern from lesson 3.3). Four model-backed runs feed 13 tests.
- `test_final_plan_obeys_every_rule` uses the **real** progress (`COMPLETED`), not the progress in the payload. An oracle that read progress from the payload would inherit any bug that dropped it.
- `test_handoff_budget` checks rule 5. Predict now whether any of the three bugs will make it fail.
- `test_plan_is_not_empty` is not a plan rule. It checks a requirement the spec does not state (lesson 10.4). Keep it, mark it in your report as an assumption, and note what the spec owner would need to confirm.

## Part 3: Handoff-log assertions (30 min)

Add these tests to the same file:

```python
# Handoff log --------------------------------------------------------------------------
@pytest.mark.parametrize("name", GOALS)
def test_handoff_log_shape(runs, name):
    log = runs[name]["handoffs"]
    assert [h["step"] for h in log] == list(range(1, len(log) + 1))
    assert (log[0]["from"], log[0]["to"]) == ("orchestrator", "planner")
    assert all((h["from"], h["to"]) in ALLOWED for h in log), [(h["from"], h["to"]) for h in log]
    for prev, nxt in zip(log, log[1:]):
        assert prev["to"] == nxt["from"], f"step {nxt['step']} starts from the wrong agent"


@pytest.mark.parametrize("name", GOALS)
def test_progress_reaches_planner_and_reviewer(runs, name):
    for h in runs[name]["handoffs"]:
        if h["to"] in ("planner", "reviewer") and h["from"] != "reviewer":
            assert h["payload"].get("progress", {}).get("completed") == COMPLETED, h["step"]


@pytest.mark.parametrize("name", GOALS)
def test_every_verdict_matches_the_oracle(runs, order, name):
    log = runs[name]["handoffs"]
    for h in log:
        if h["from"] != "reviewer":
            continue
        reviewed = h["payload"]["plan"]
        oracle = plan_issues(reviewed, order, COMPLETED)
        approved = h["to"] == "orchestrator"
        assert approved == (oracle == []), (h["step"], h["payload"].get("issues"), oracle)


def test_known_bad_plan_is_rejected_first(runs):
    first_review = runs["too_fast"]["handoffs"][2]
    assert (first_review["from"], first_review["to"]) == ("reviewer", "planner")
    assert any("max 6" in issue for issue in first_review["payload"]["issues"])


def test_model_calls_match_the_log(runs):
    for name in GOALS:
        run = runs[name]
        calls = sum(h["to"] in ("planner", "reviewer") for h in run["handoffs"])
        assert len(run["meta"]["trace_ids"]) == calls, name
```

Each test targets a different coordination property from lessons 10.2 and 10.3:

| Test | Property | Lesson |
|---|---|---|
| `test_handoff_log_shape` | Steps numbered in order, starts with the orchestrator, only allowed transitions, each handoff starts where the last one ended | 10.3 |
| `test_progress_reaches_planner_and_reviewer` | Context contract: every packet sent to an agent carries the learner's real progress | 10.2 |
| `test_every_verdict_matches_the_oracle` | Reviewer quality: every approval is of a valid plan, every send-back is of an invalid one | 10.3, 10.4 |
| `test_known_bad_plan_is_rejected_first` | The reviewer rejects a plan it must reject, at the step it must | 10.4 |
| `test_model_calls_match_the_log` | Cost and accounting: one model call per handoff to an agent | 10.1 |

Run the whole file again on the clean app. You should have 27 passing tests.

<div class="callout warn" markdown="1">
**A boundary your log tests do not cover.** If the reviewer approves on the third review, the approval is not logged as a handoff (lesson 10.4, section 5). The demo never reaches that case with these goals, so `test_every_verdict_matches_the_oracle` and `test_handoff_log_shape` are safe here. On a real model, add a check of `review.approved` for runs with 6 handoffs instead of relying on the last handoff.
</div>

## Part 4: Break the team (35 min)

For each bug: stop the app, restart it with the flag, confirm `/api/health` lists it, run the suite, and save the output.

```bash
QA_SHIFT_LAB_BUGS=handoff_drop_context uv run qa-shift
uv run pytest -q coach_lab/test_coach_team.py > results_drop_context.txt
```

Repeat with `handoff_ping_pong` and `reviewer_rubber_stamp`, then restart without lab bugs. Fill in a catch matrix: one row per test function, one column per bug, and in each cell the number of goals (out of 4) for which that test failed.

| Test | `handoff_drop_context` | `handoff_ping_pong` | `reviewer_rubber_stamp` |
|---|---|---|---|
| `test_run_ends_with_an_approved_plan` | | | |
| `test_final_plan_obeys_every_rule` | | | |
| `test_handoff_budget` | | | |
| `test_plan_is_not_empty` | | | |
| `test_handoff_log_shape` | | | |
| `test_progress_reaches_planner_and_reviewer` | | | |
| `test_every_verdict_matches_the_oracle` | | | |
| `test_known_bad_plan_is_rejected_first` | | | |
| `test_model_calls_match_the_log` | | | |

Then answer, for each bug:

1. Which handoff or agent is the root cause? Use the log to name the earliest wrong step.
2. Which tests caught it on **every** goal, and which only on some? For the "some" cases, say what about the goal or test data made the difference.
3. Which plausible test passed although the bug was on? Explain why.

## Part 5: Findings report (20 min)

Write a one-page report in `coach_lab/FINDINGS.md`:

- **Scope and setup:** app version (`/api/health`), provider, learner setup, the four goals and why each is there.
- **Catch matrix** from Part 4, with one sentence per bug on root cause.
- **Three AI bug reports**, one per planted bug, using the lesson 0.5 template: environment and flag, steps, expected versus actual, evidence (handoff step numbers, payload keys, verdicts, `stop_reason`, model calls and tokens), and the test that catches it.
- **Spec questions:** at least the empty plan, duplicate lesson ids, and whether the approval on the sixth handoff should be logged.
- **Gaps in your own suite:** what a real model would need that the demo did not (repeated runs, rates, timeouts).

## Solutions

<details markdown="1">
<summary>Show the Part 1 answers</summary>

With m0-l1 and m0-l2 completed, all runs end with `stop_reason: "final"` on the clean demo:

| Goal | Handoffs | First review | Model calls |
|---|---|---|---|
| Plan my next lessons | 3 | approved | 2 |
| ...4 lessons a week for 2 weeks | 3 | approved | 2 |
| Plan the agent modules, 8 lessons a week | 5 | rejected: "Week 1 has 8 lessons (max 6)." and the same for week 2 | 4 |
| Plan m1-l2, m0-l3 and m0-l1 for me | 5 | rejected: `m1-l2` not a lesson, `m0-l1` already completed, not in course order | 4 |

The last two goals make the planner break rules 4, then 1, 2 and 3: the demo planner follows the learner's requested pace and named lessons literally. They are essential because a reviewer can only be shown to work, or to have stopped working, on plans it must reject. Without them `reviewer_rubber_stamp` is invisible.

The "Plan my next lessons" plan starts at `m0-l3` once m0-l1 and m0-l2 are complete, and at `m0-l1` for a learner with no progress.

</details>

<details markdown="1">
<summary>Show the complete test file</summary>

```python
import uuid

import httpx
import pytest

from coach_oracle import MAX_HANDOFFS, course_order, plan_issues

BASE = "http://127.0.0.1:8000"
COMPLETED = ["m0-l1", "m0-l2"]
ALLOWED = {("orchestrator", "planner"), ("planner", "reviewer"),
           ("reviewer", "planner"), ("reviewer", "orchestrator")}

GOALS = {
    "default": "Plan my next lessons",
    "paced": "Plan my next lessons, 4 lessons a week for 2 weeks",
    "too_fast": "Plan the agent modules, 8 lessons a week",
    "named_bad": "Plan m1-l2, m0-l3 and m0-l1 for me",
}


@pytest.fixture(scope="session")
def learner() -> str:
    return f"lab11-{uuid.uuid4().hex[:8]}"


@pytest.fixture(scope="session")
def client(learner):
    with httpx.Client(base_url=BASE, timeout=60, headers={"X-Learner-Id": learner}) as c:
        for lid in COMPLETED:
            assert c.post(f"/api/progress/{lid}/complete").status_code == 200
        yield c
        for lid in COMPLETED:
            c.delete(f"/api/progress/{lid}")


@pytest.fixture(scope="session")
def order(client) -> list[str]:
    return course_order(client)


@pytest.fixture(scope="session")
def runs(client) -> dict[str, dict]:
    out = {}
    for name, goal in GOALS.items():
        resp = client.post("/api/coach/run", json={"goal": goal})
        assert resp.status_code == 200, resp.text
        out[name] = resp.json()
    return out


# Plan rules ------------------------------------------------------------------------
@pytest.mark.parametrize("name", GOALS)
def test_run_ends_with_an_approved_plan(runs, name):
    run = runs[name]
    assert run["stop_reason"] == "final", (name, run["stop_reason"], run["review"])
    assert run["review"] == {"approved": True, "issues": []}


@pytest.mark.parametrize("name", GOALS)
def test_final_plan_obeys_every_rule(runs, order, name):
    assert plan_issues(runs[name]["plan"], order, COMPLETED) == [], name


@pytest.mark.parametrize("name", GOALS)
def test_handoff_budget(runs, name):
    assert len(runs[name]["handoffs"]) <= MAX_HANDOFFS


def test_plan_is_not_empty(runs):
    assert all(runs[n]["plan"] and all(w["lesson_ids"] for w in runs[n]["plan"]) for n in GOALS)


# Handoff log --------------------------------------------------------------------------
@pytest.mark.parametrize("name", GOALS)
def test_handoff_log_shape(runs, name):
    log = runs[name]["handoffs"]
    assert [h["step"] for h in log] == list(range(1, len(log) + 1))
    assert (log[0]["from"], log[0]["to"]) == ("orchestrator", "planner")
    assert all((h["from"], h["to"]) in ALLOWED for h in log), [(h["from"], h["to"]) for h in log]
    for prev, nxt in zip(log, log[1:]):
        assert prev["to"] == nxt["from"], f"step {nxt['step']} starts from the wrong agent"


@pytest.mark.parametrize("name", GOALS)
def test_progress_reaches_planner_and_reviewer(runs, name):
    for h in runs[name]["handoffs"]:
        if h["to"] in ("planner", "reviewer") and h["from"] != "reviewer":
            assert h["payload"].get("progress", {}).get("completed") == COMPLETED, h["step"]


@pytest.mark.parametrize("name", GOALS)
def test_every_verdict_matches_the_oracle(runs, order, name):
    log = runs[name]["handoffs"]
    for h in log:
        if h["from"] != "reviewer":
            continue
        reviewed = h["payload"]["plan"]
        oracle = plan_issues(reviewed, order, COMPLETED)
        approved = h["to"] == "orchestrator"
        assert approved == (oracle == []), (h["step"], h["payload"].get("issues"), oracle)


def test_known_bad_plan_is_rejected_first(runs):
    first_review = runs["too_fast"]["handoffs"][2]
    assert (first_review["from"], first_review["to"]) == ("reviewer", "planner")
    assert any("max 6" in issue for issue in first_review["payload"]["issues"])


def test_model_calls_match_the_log(runs):
    for name in GOALS:
        run = runs[name]
        calls = sum(h["to"] in ("planner", "reviewer") for h in run["handoffs"])
        assert len(run["meta"]["trace_ids"]) == calls, name
```

</details>

<details markdown="1">
<summary>Show the expected catch matrix</summary>

Failing goals out of 4, on the demo provider:

| Test | `handoff_drop_context` | `handoff_ping_pong` | `reviewer_rubber_stamp` |
|---|---|---|---|
| `test_run_ends_with_an_approved_plan` | 0 | **4** | 0 |
| `test_final_plan_obeys_every_rule` | **3** (not "agent modules") | 0 | **2** (the two rule-breaking goals) |
| `test_handoff_budget` | 0 | 0 | 0 |
| `test_plan_is_not_empty` (one test) | pass | pass | pass |
| `test_handoff_log_shape` | 0 | 0 | 0 |
| `test_progress_reaches_planner_and_reviewer` | **4** | 0 | 0 |
| `test_every_verdict_matches_the_oracle` | **3** (not "agent modules") | **4** | **2** |
| `test_known_bad_plan_is_rejected_first` (one test) | pass | pass | **fail** |
| `test_model_calls_match_the_log` (one test) | pass | pass | pass |
| **Total failing tests** | **10 of 27** | **8 of 27** | **5 of 27** |

Reading it:

- **`handoff_drop_context`.** Root cause: step 1, the orchestrator's task packet has no `progress`. Only the context-contract test catches it on every goal. The outcome and verdict tests miss "Plan the agent modules", because the learner has completed no agent-module lesson, so the wrong plan happens to obey the rules. The reviewer approves every time: it received the same packet and was blind, not lazy.
- **`handoff_ping_pong`.** Root cause: the reviewer sends every plan back. `test_run_ends_with_an_approved_plan` and the verdict test catch it on every goal (the verdict test sees valid plans sent back). The handoff budget test passes on every run: the circuit breaker holds at exactly 6 handoffs, which bounds the damage but means no learner gets a plan. Each run costs 6 model calls instead of 2 or 4.
- **`reviewer_rubber_stamp`.** Root cause: the reviewer prompt has lost its rule checklist. Only the two goals that make the planner break a rule expose it; on ordinary goals the plan is valid and approval is correct. Its runs are also the cheapest (2 calls each), so a cost check alone would read the bug as an improvement.
- **Never failing:** `test_handoff_budget`, `test_handoff_log_shape`, `test_model_calls_match_the_log` and `test_plan_is_not_empty`. They are still worth keeping: they guard against other regressions (a broken loop limit, a new transition, unaccounted model calls), and a test that cannot catch the current bugs is not automatically useless.

</details>

<details markdown="1">
<summary>Show a sample bug report (handoff_drop_context)</summary>

**Title:** Coach plans completed lessons because the orchestrator omits learner progress from the task packet.

**Environment:** QA Shift local, demo provider, `QA_SHIFT_LAB_BUGS=handoff_drop_context`, `prompt_version` coach-v1, `max_handoffs` 6.

**Steps:** As a learner with m0-l1 and m0-l2 completed, `POST /api/coach/run` with goal "Plan my next lessons".

**Expected:** The plan starts at m0-l3 (rule 2: no completed lessons).

**Actual:** The plan starts with m0-l1 and m0-l2. `review.approved` is true with no issues; `stop_reason` is final.

**Evidence:** `handoffs[0].payload` has keys `background, goal` only (clean: also `progress`). The planner's and reviewer's traces contain GOAL and COURSE sections but no PROGRESS. The reviewer could not apply rule 2, so its approval is a consequence, not the cause.

**Repro rate:** 100% (deterministic demo). Visible in the plan only when completed lessons fall inside the planned range: "Plan the agent modules, 8 lessons a week" returns a valid plan for the same learner.

**Root cause (suspected):** orchestrator context packet construction (step 1).

**Caught by:** `test_progress_reaches_planner_and_reviewer` on every goal; `test_final_plan_obeys_every_rule` and `test_every_verdict_matches_the_oracle` on 3 of 4 goals.

</details>

<div class="exercise lab" markdown="1">
### Done when

- You ran the four goals by hand and can explain why two of them are needed to test the reviewer.
- `coach_lab/test_coach_team.py` has 27 passing tests on the clean app, covering all five plan rules and the five handoff-log properties.
- Your catch matrix is filled in from your own runs of all three bugs, with the root-cause step named for each.
- You can say which test catches each bug on every goal, which only on some, and which plausible test never fails and why.
- `coach_lab/FINDINGS.md` contains the matrix, three bug reports, at least three spec questions and the gaps in your suite.
- The app is restarted without lab bugs, and everything is pushed to your GitHub repository.
</div>
