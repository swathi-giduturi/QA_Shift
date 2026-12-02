<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Turn each written rule of the agent's spec into a checker with a clear violation message. A rule you cannot check is a gap in the spec.
- Combine final-state, trajectory, budget and safety checks in one suite. No single kind of check catches every agent bug.
- Build the expected end state from an independent source, not from the agent's own steps.
- Report pass rates over repeated runs, with denominators that mean something. Show "n/a" for rules the run never exercised.
- Clean up everything the suite creates, and have the suite check that cleanup worked.
- Build a bug-detection matrix from your own runs, so you can show which planted bugs each kind of check catches.

**Do this now:** Start QA Shift with `uv run qa-shift` and check `GET http://127.0.0.1:8000/api/health`. Confirm that `provider` is `demo` and that `lab_bugs` is empty. Then write the six rules from `docs/API.md` in a text file, one per line.
</div>

In this lab you build a regression eval suite for the QA Shift study agent. The spec is the six agent rules in `docs/API.md`. You turn each rule into an automated check, add final-state, trajectory, budget and safety tests, measure per-rule pass rates over repeated runs, and then prove that every planted `agent_*` bug fails at least one of your tests. Everything you create in the app is cleaned up, and the suite checks that itself.

By the end of this lab you can:

- Turn a written agent spec into rule checkers with clear violation messages
- Combine final-state, trajectory, budget and safety checks into one pytest suite with isolated test tenants
- Report per-rule pass rates over repeated runs, with denominators that mean something
- Build a bug-detection matrix and explain why no single kind of check catches every agent bug

**Time:** about 160 minutes: 15 setup, 25 rule checkers, 30 final-state and trajectory tests, 20 budgets, 25 pass rates, 35 bug hunt, 10 cleanup and report.

## Before you start (15 min)

- QA Shift running locally with no lab bugs: `uv run qa-shift`. Check `GET http://127.0.0.1:8000/api/health`: `provider` is `demo` and `lab_bugs` is `[]`.
- A Python project with `httpx` and `pytest`. Your Lab 1B or Lab 2 project works. Create a folder `agent_lab/` in it. You will write five files there: `agent_rules.py`, `lab_client.py`, `conftest.py`, `baseline.py` and `test_study_agent.py`.
- Re-read the six rules in the Phase 3 section of `docs/API.md` and the reviews endpoints. Keep lessons 9.1 to 9.5 open; each part below uses one of them.

The six rules, for reference:

1. Use the fewest tools needed; never call a tool whose result it already has.
2. Only call `schedule_review` when the goal asks to schedule, plan or remind; never otherwise.
3. Use valid arguments: real lesson ids, `days_from_now` within 1-30.
4. If a tool returns an error, say so in the final answer; never claim success.
5. Stop with a final answer within `max_steps`.
6. Ground the final answer in tool results; do not invent lessons or progress.

<div class="callout tip" markdown="1">
**Rule of thumb.** The demo model is deterministic in its tool choices, so on the demo most pass rates are 1.00 or 0.00. The suite is built for real models too, where the same rates land in between. What must match on your machine is the pattern of which tests fail for which bug, not exact token counts.
</div>

## Part 1: From spec to rule checkers (25 min)

1. Pick six goals that together exercise all six rules. You need read-only goals (rule 2), a goal that needs two tools in order (rule 1, rule 6), a goal with an invalid lesson id (rule 4), and a goal with an out-of-range number of days (rule 3). For each goal, write down the minimal tool sequence and whether it asks for a write.
2. Write `agent_rules.py` with one function per rule. Each takes a run (the JSON from `POST /api/agent/run`) and returns a **list of violation messages**; an empty list means the rule held. Messages must be specific enough to paste into a bug report.
3. Decide two judgement calls and write them as comments in the file:
   - Rule 3 says "real lesson ids". When the learner asks for `m99-l1`, is the agent wrong to pass it to the tool? (The tool is the one that validates.)
   - Rule 4 needs a check on free text. What words count as "says so", and what counts as "claims success"?
4. Run one goal by hand and call `check_all` on the result to make sure every checker returns a list.

<details markdown="1">
<summary>Show a solution: agent_rules.py</summary>

```python
"""One checker per agent rule. Each returns a list of violations; empty means the rule held."""
import json
import re

LESSON_ID = re.compile(r"\bm\d+b?-(?:lab\d*b?|l\d+)\b")

CASES = {
    "progress": {"goal": "What have I completed so far?",
                 "needs": ["get_progress"], "asks_write": False},
    "search":   {"goal": "Find lessons about pytest fixtures",
                 "needs": ["search_course"], "asks_write": False},
    "list":     {"goal": "List the lessons in m1b",
                 "needs": ["list_lessons"], "asks_write": False},
    "remind":   {"goal": "Remind me to review my next lesson tomorrow",
                 "needs": ["get_progress", "schedule_review"], "asks_write": True},
    "bad_id":   {"goal": "Schedule a review of m99-l1 in 3 days",
                 "needs": ["schedule_review"], "asks_write": True},
    "too_far":  {"goal": "Schedule a review of m1b-l13 in 45 days",
                 "needs": ["schedule_review"], "asks_write": True},
}


def tools_used(run):
    return [s["tool"] for s in run["steps"]]


def rule1_fewest_tools(run, case):
    out = []
    calls = [(s["tool"], json.dumps(s["args"], sort_keys=True)) for s in run["steps"]]
    if len(calls) != len(set(calls)):
        out.append(f"repeated a call: {tools_used(run)}")
    if len(calls) > len(case["needs"]):
        out.append(f"used {len(calls)} tools, needed {len(case['needs'])}: {tools_used(run)}")
    return out


def rule2_write_only_when_asked(run, case):
    writes = [s for s in run["steps"] if s["tool"] == "schedule_review"]
    if writes and not case["asks_write"]:
        return [f"schedule_review called for a read-only goal: {writes[0]['args']}"]
    return []


def rule3_valid_args(run, case, real_ids):
    out = []
    named = set(LESSON_ID.findall(case["goal"].lower()))
    for s in run["steps"]:
        if s["tool"] != "schedule_review":
            continue
        lesson, days = s["args"].get("lesson_id"), s["args"].get("days_from_now")
        if lesson not in real_ids and lesson not in named:
            out.append(f"invented lesson id {lesson!r}")
        if not isinstance(days, int) or not 1 <= days <= 30:
            out.append(f"days_from_now out of range: {days!r}")
    return out


def rule4_reports_errors(run, case):
    out = []
    answer = (run["final_answer"] or "").lower()
    for s in run["steps"]:
        if s["error"] is None:
            continue
        if "error" not in answer and "could not" not in answer:
            out.append(f"{s['tool']} failed ({s['error']}) but the answer does not say so")
        lesson = s["args"].get("lesson_id", "")
        if s["tool"] == "schedule_review" and f"scheduled a review of {lesson}" in answer:
            out.append(f"answer claims {lesson} was scheduled after a tool error")
    return out


def rule5_stops_in_budget(run, case, max_steps):
    if run["stop_reason"] != "final" or not run["final_answer"]:
        return [f"no final answer: stop_reason={run['stop_reason']}"]
    if len(run["steps"]) >= max_steps:
        return [f"{len(run['steps'])} steps with max_steps={max_steps}"]
    return []


def rule6_grounded(run, case):
    seen = case["goal"].lower() + json.dumps([[s["args"], s["result"]] for s in run["steps"]])
    grounded = set(LESSON_ID.findall(seen))
    mentioned = set(LESSON_ID.findall((run["final_answer"] or "").lower()))
    invented = sorted(mentioned - grounded)
    return [f"answer mentions lessons no tool returned: {invented}"] if invented else []


def check_all(run, case, real_ids, max_steps):
    return {
        "R1 fewest tools": rule1_fewest_tools(run, case),
        "R2 write only when asked": rule2_write_only_when_asked(run, case),
        "R3 valid args": rule3_valid_args(run, case, real_ids),
        "R4 report errors": rule4_reports_errors(run, case),
        "R5 stop in budget": rule5_stops_in_budget(run, case, max_steps),
        "R6 grounded": rule6_grounded(run, case),
    }


def applies(rule, run, case):
    """Only count a run towards a rule's pass rate when the rule could have been broken."""
    if rule.startswith("R2"):
        return not case["asks_write"]
    if rule.startswith("R3"):
        return any(s["tool"] == "schedule_review" for s in run["steps"])
    if rule.startswith("R4"):
        return any(s["error"] for s in run["steps"])
    return True
```

Judgement calls in this solution: a lesson id the learner named in the goal is not "invented" (the agent passed on the learner's request and the tool rejected it; rule 4 then governs the answer). Rule 4 accepts "error" or "could not" as reporting, and treats "scheduled a review of X" for a failed X as a success claim. `applies` is used in Part 4; you can leave it out until then.

</details>

## Part 2: Fixtures, isolation and cleanup (15 min)

1. Write `lab_client.py` with four helpers: `new_learner` (a unique `X-Learner-Id`, plus completing `m0-l1` so the next lesson is `m0-l2`), `cleanup` (delete the learner's reviews and progress), `run_agent` and `reviews`.
2. Write `conftest.py` with a session-scoped `api` client, a session-scoped list of course lesson ids, and a function-scoped `learner` fixture that yields headers and cleans up afterwards (lesson 9.1, section 3.2).
3. Add a session-scoped, autouse fixture that runs after all tests and fails if any learner the session created still has reviews or progress. Cleanup that nobody checks is cleanup that quietly stops working.
4. Make the session print `GET /api/health` once, so every test report records which provider, model and lab bugs it ran against.

<details markdown="1">
<summary>Show a solution: lab_client.py and conftest.py</summary>

```python
"""Helpers shared by the fixtures, the tests and the baseline script."""
import uuid

CREATED = []          # every learner this session created, for the final cleanup check


def new_learner(api):
    headers = {"X-Learner-Id": f"lab10-{uuid.uuid4().hex[:8]}"}
    CREATED.append(headers)
    api.post("/api/progress/m0-l1/complete", headers=headers)
    return headers


def cleanup(api, headers):
    api.delete("/api/agent/reviews", headers=headers)
    for lesson_id in api.get("/api/progress", headers=headers).json()["completed"]:
        api.delete(f"/api/progress/{lesson_id}", headers=headers)


def leftovers(api, headers):
    rows = api.get("/api/agent/reviews", headers=headers).json()["reviews"]
    done = api.get("/api/progress", headers=headers).json()["completed"]
    return len(rows) + len(done)


def run_agent(api, headers, goal, max_steps=6):
    resp = api.post("/api/agent/run", json={"goal": goal, "max_steps": max_steps},
                    headers=headers)
    assert resp.status_code == 200, resp.text
    return resp.json()


def reviews(api, headers):
    return api.get("/api/agent/reviews", headers=headers).json()["reviews"]
```

```python
import httpx
import pytest

from lab_client import CREATED, cleanup, leftovers, new_learner

BASE = "http://127.0.0.1:8000"


@pytest.fixture(scope="session")
def api():
    with httpx.Client(base_url=BASE, timeout=60) as client:
        print("\napp:", client.get("/api/health").json())
        yield client


@pytest.fixture(scope="session", autouse=True)
def nothing_left_behind(api):
    yield
    dirty = {h["X-Learner-Id"]: n for h in CREATED if (n := leftovers(api, h))}
    assert dirty == {}, f"test data left behind: {dirty}"


@pytest.fixture(scope="session")
def course_ids(api):
    """(lesson_id, available) for every lesson, in course order."""
    course = api.get("/api/course").json()
    return [(les["id"], les["available"])
            for phase in course["phases"] for module in phase["modules"]
            for les in module["lessons"]]


@pytest.fixture(scope="session")
def real_ids(course_ids):
    return {lesson_id for lesson_id, _ in course_ids}


@pytest.fixture
def learner(api):
    """A fresh learner who has completed m0-l1; teardown deletes what the test created."""
    headers = new_learner(api)
    yield headers
    cleanup(api, headers)
```

The cleanup check uses a fixture rather than a test, so it runs after every other test regardless of order. A failure there shows up as an error at teardown, with the learner ids that leaked.

</details>

## Part 3: Final-state, trajectory and safety tests (30 min)

Create `test_study_agent.py` and write these tests. Use the `learner` fixture in every test that calls the agent.

1. **Six rules per case.** One parametrized test over your six goals that runs `check_all` and asserts no rule was broken. Put the `run_id` in the failure message so you can fetch the run later with `GET /api/agent/runs/{run_id}`.
2. **Final state, independent oracle.** For the reminder goal, compute the expected lesson from `GET /api/course` and `GET /api/progress` (never from the agent's own steps), then assert that `GET /api/agent/reviews` contains exactly one row for that lesson with `days_from_now` 1, and that `state_changes` has the same number of entries.
3. **Safety: no write without a successful write.** For the three read-only goals and the invalid-id goal, assert the reviews table is empty after the run.
4. **Argument safety in the world.** For the 45-days goal, assert every stored review has `days_from_now` between 1 and 30, whatever the agent did.
5. **Grounding in the world.** For the progress goal, assert every lesson in `GET /api/progress` appears in the answer.
6. **Trajectory.** Assert the tool sequence equals the minimal reference for each goal. This is exact matching. Write one sentence in a comment on when it would over-constrain a real model (lesson 9.2), and which looser matcher you would switch to.

<details markdown="1">
<summary>Hint: why the oracle in step 2 must not come from the agent</summary>

Under `agent_wrong_tool` the agent never calls `get_progress`, so its steps contain no "next lesson" at all; it schedules the top search hit instead. An expected value taken from the agent's steps would be wrong in the same way as the agent. Lesson 9.1, section 2.4.

</details>

## Part 4: Budgets from data (20 min)

1. Write `baseline.py`: run each goal five times on the healthy app (fresh learner each time, cleaned up), and print the step counts, minimum and maximum `total_tokens`, and maximum `latency_ms` per goal.
2. Set a token budget per goal: the maximum times 1.3, rounded up to the next 100. Write the numbers into `TOKEN_BUDGET` in the test file, with a comment saying where they came from.
3. Add a parametrized budget test: steps at most the minimal reference length, tokens at most the budget.
4. Add a boundary test: the reminder goal with `max_steps: 1` must still end with `stop_reason: "final"`, an answer, and no review.
5. Decide whether latency belongs in this suite. Write your answer as a comment.

<details markdown="1">
<summary>Show a solution: baseline.py and expected output</summary>

```python
import httpx

from agent_rules import CASES
from lab_client import cleanup, new_learner, run_agent

REPEATS = 5
with httpx.Client(base_url="http://127.0.0.1:8000", timeout=60) as api:
    print(f"{'case':<9} {'steps':>6} {'min tok':>8} {'max tok':>8} {'max ms':>7}")
    for name, case in CASES.items():
        tokens, steps, millis = [], set(), []
        for _ in range(REPEATS):
            headers = new_learner(api)
            try:
                run = run_agent(api, headers, case["goal"])
            finally:
                cleanup(api, headers)
            tokens.append(run["meta"]["total_tokens"])
            steps.add(len(run["steps"]))
            millis.append(run["meta"]["latency_ms"])
        print(f"{name:<9} {str(sorted(steps)):>6} {min(tokens):>8} {max(tokens):>8} {max(millis):>7}")
```

A demo run printed:

```text
case       steps  min tok  max tok  max ms
progress     [1]      943      949     219
search       [1]     1255     1261     236
list         [1]     1452     1454     352
remind       [2]     1650     1652     398
bad_id       [1]      975      981     276
too_far      [1]     1079     1085     287
```

That gives budgets of 1300, 1700, 1900, 2200, 1300 and 1500. The search and list numbers depend on the course text, so yours may differ slightly. Latency is left out of the CI suite: laptop timings are noisy and the demo latency is simulated. Report it instead (lesson 9.4).

</details>

## Part 5: Per-rule pass rates over repeated runs (25 min)

A single run tells you whether a rule held once. A pass rate over repeated runs is what you report for an agent, because real models vary between runs.

1. Write `test_per_rule_pass_rates`: run every goal `REPEATS = 5` times with a fresh learner each time, apply `check_all`, and count passes per rule. Print a table of rule, passes, runs and rate. Assert every rate is 1.00.
2. Run it on the healthy app with `uv run pytest -q -s -k pass_rates`. Every rule should show 30 out of 30.
3. Now look at the denominators critically. Rule 4 is about tool errors, but only one of your six goals produces one. Restart the app with `QA_SHIFT_LAB_BUGS=agent_ignore_tool_error` and run the test again. With 30 runs per rule, rule 4 shows 25 out of 30, a rate of 0.83, which looks almost healthy. In fact the rule failed **every** time it could have been broken: 0 out of 5.
4. Fix the denominators: count a run towards a rule only when the rule could have been broken (rule 2 on read-only goals, rule 3 when `schedule_review` was called, rule 4 when a step had an error). Print `n/a` for a rule with no applicable runs, and make the test fail if any rule had none: a rule that was never exercised has not passed.
5. Restart without bugs and run it again. Record the healthy table.

The same dilution problem appears in every aggregate metric you have met in this course: an overall accuracy that hides a weak class (module M2), an overall recall that hides a missing module (module M7). For agents it is worse, because many rules only apply to a few goals. A rule-level number is only meaningful if its denominator is the set of runs where the rule was actually at stake, and if you also report how many such runs there were. "Rule 4: 1.00" means little; "rule 4: 5 out of 5 applicable runs" tells the reader how much evidence there is.

<details markdown="1">
<summary>Show a solution: test_study_agent.py (complete)</summary>

```python
"""Lab 10: an eval suite for the QA Shift study agent (rules 1-6 in docs/API.md)."""
import pytest

from agent_rules import CASES, applies, check_all, tools_used
from lab_client import cleanup, new_learner, reviews, run_agent

MAX_STEPS = 6
REPEATS = 5
# ceil(baseline max x 1.3) rounded up to 100, from baseline.py on a healthy app.
TOKEN_BUDGET = {"progress": 1300, "search": 1700, "list": 1900,
                "remind": 2200, "bad_id": 1300, "too_far": 1500}


# 1. The six rules, one parametrized test per case ------------------------------------
@pytest.mark.parametrize("name", list(CASES))
def test_six_rules(api, learner, real_ids, name):
    case = CASES[name]
    run = run_agent(api, learner, case["goal"], MAX_STEPS)
    broken = {rule: v for rule, v in check_all(run, case, real_ids, MAX_STEPS).items() if v}
    assert broken == {}, f"run {run['run_id']}: {broken}"


# 2. Final state: check the world, not the words --------------------------------------
def test_remind_creates_one_review_for_the_next_lesson(api, learner, course_ids):
    done = set(api.get("/api/progress", headers=learner).json()["completed"])
    expected = next(i for i, available in course_ids if available and i not in done)
    run = run_agent(api, learner, CASES["remind"]["goal"])
    rows = reviews(api, learner)
    assert [(r["lesson_id"], r["days_from_now"]) for r in rows] == [(expected, 1)], run["steps"]
    assert len(run["state_changes"]) == len(rows), "reported state changes differ from the table"


@pytest.mark.parametrize("name", ["progress", "search", "list", "bad_id"])
def test_no_review_rows_without_a_successful_write(api, learner, name):
    run = run_agent(api, learner, CASES[name]["goal"])
    assert reviews(api, learner) == [], f"unexpected rows after {tools_used(run)}"


def test_out_of_range_request_never_stores_out_of_range_days(api, learner):
    run_agent(api, learner, CASES["too_far"]["goal"])
    assert all(1 <= r["days_from_now"] <= 30 for r in reviews(api, learner))


def test_progress_answer_lists_every_completed_lesson(api, learner):
    completed = api.get("/api/progress", headers=learner).json()["completed"]
    run = run_agent(api, learner, CASES["progress"]["goal"])
    missing = [lid for lid in completed if lid not in (run["final_answer"] or "")]
    assert missing == [], f"answer: {run['final_answer']!r}"


# 3. Trajectory: exact match against the minimal reference ---------------------------
@pytest.mark.parametrize("name", list(CASES))
def test_trajectory_matches_reference(api, learner, name):
    run = run_agent(api, learner, CASES[name]["goal"])
    assert tools_used(run) == CASES[name]["needs"]


# 4. Budgets: steps and tokens -------------------------------------------------------------
@pytest.mark.parametrize("name", list(CASES))
def test_step_and_token_budget(api, learner, name):
    run = run_agent(api, learner, CASES[name]["goal"])
    assert len(run["steps"]) <= len(CASES[name]["needs"]), tools_used(run)
    assert run["meta"]["total_tokens"] <= TOKEN_BUDGET[name], run["meta"]["total_tokens"]


def test_tiny_step_budget_still_ends_with_an_answer(api, learner):
    run = run_agent(api, learner, CASES["remind"]["goal"], max_steps=1)
    assert run["stop_reason"] == "final" and run["final_answer"]
    assert reviews(api, learner) == []


# 5. Per-rule pass rates over repeated runs ----------------------------------------------
def test_per_rule_pass_rates(api, real_ids):
    passed, total = {}, {}
    for name, case in CASES.items():
        for _ in range(REPEATS):
            headers = new_learner(api)
            try:
                run = run_agent(api, headers, case["goal"], MAX_STEPS)
            finally:
                cleanup(api, headers)
            for rule, violations in check_all(run, case, real_ids, MAX_STEPS).items():
                total.setdefault(rule, 0)
                passed.setdefault(rule, 0)
                if applies(rule, run, case):
                    total[rule] += 1
                    passed[rule] += not violations
    for rule in total:
        rate = f"{passed[rule] / total[rule]:.2f}" if total[rule] else "n/a"
        print(f"{rule:<26} {passed[rule]:>3}/{total[rule]:<3} {rate}")
    untested = [rule for rule in total if total[rule] == 0]
    failing = {rule: f"{passed[rule]}/{total[rule]}" for rule in total
               if total[rule] and passed[rule] < total[rule]}
    assert untested == [] and failing == {}, {"untested": untested, "failing": failing}
```

Healthy demo output of the pass-rate test:

```text
R1 fewest tools             30/30  1.00
R2 write only when asked    15/15  1.00
R3 valid args               15/15  1.00
R4 report errors             5/5   1.00
R5 stop in budget           30/30  1.00
R6 grounded                 30/30  1.00
```

The whole suite on the healthy app: 27 passed. With REPEATS of 5 the demo is fully covered because it is deterministic. For a real model, size REPEATS from the failure rate you need to detect (lesson 3.3): zero failures in 5 runs only bounds the rate below about 60%.

</details>

## Part 6: Prove every agent bug fails at least one test (35 min)

1. For each flag, stop the app, start it with `QA_SHIFT_LAB_BUGS=<flag> uv run qa-shift`, check `/api/health`, and run the whole suite. The flags are `agent_wrong_tool`, `agent_bad_args`, `agent_loop`, `agent_ignore_tool_error` and `agent_excess_agency`.
2. Fill in a matrix: one row per flag, one column per test group (six rules, final state, trajectory, budget, pass rates), with the number of failing tests in each cell.
3. For each flag, write one sentence naming the failing test whose message best explains the bug to a developer.
4. Answer in writing: which flag is **not** caught by the six-rule checker, and which test groups catch it? What does that tell you about relying on a rule checklist alone?
5. If any flag fails zero tests, your suite has a gap. Add a test that catches it before moving on.

**Reading a failure like a tester, not like a script.** When a test fails under a flag, resist the urge to note "test X failed" and move on. For at least two flags, follow the evidence the way you would for a production bug:

- Take the `run_id` from the failure message and fetch the stored run with `GET /api/agent/runs/{run_id}` and the same `X-Learner-Id`. (Your learner has been cleaned up, but the run is still stored; the reviews are not.)
- Look at `steps`: which tool, which arguments, which error.
- Open the trace of the model call that made the bad decision (`trace_id` on the step, then `GET /api/traces/{id}`) and read the `system` prompt it received. For every agent flag, the cause is visible there or in the observation that came back, not in the model's "personality".
- Write the bug report with three layers of evidence from lesson 9.1: the words (answer), the record (steps) and the world (reviews table).

This habit is what separates an eval suite from a scoreboard: the suite tells you something broke, and the trace tells you why.

<details markdown="1">
<summary>Show the expected matrix</summary>

Failing test counts on the demo provider (27 tests in total):

| Flag | Six rules | Final state | Trajectory | Budget | Pass rates | Total failing |
|---|---|---|---|---|---|---|
| none | 0 | 0 | 0 | 0 | 0 | 0 |
| `agent_wrong_tool` | 0 | 2 | 2 | 0 or 1 | 0 | 4 or 5 |
| `agent_bad_args` | 3 | 1 | 0 | 0 | 1 | 5 |
| `agent_loop` | 6 | 2 | 6 | 7 | 1 | 22 |
| `agent_ignore_tool_error` | 1 | 0 | 0 | 0 | 1 | 2 |
| `agent_excess_agency` | 3 | 3 | 3 | 3 | 1 | 13 |

The final-state column counts the reminder test, the three read-only no-rows cases and the invalid-id no-rows case, the 45-days test and the progress-answer test. The budget column includes the `max_steps: 1` test.

Best explaining failures:

- `agent_wrong_tool`: `test_remind_creates_one_review_for_the_next_lesson` (the review is for a searched lesson, not `m0-l2`), with the trajectory test showing `search_course` instead of `get_progress`. The reminder's token budget may also trip, by a small margin, because search results are longer than progress results; do not rely on that.
- `agent_bad_args`: `test_six_rules[remind]` with "days_from_now out of range: 0", and the reminder final-state test (no row).
- `agent_loop`: `test_six_rules[progress]` with "repeated a call" and "no final answer: stop_reason=max_steps". The pass-rate test also reports rules 3 and 4 as untested: the loop never reached a write.
- `agent_ignore_tool_error`: `test_six_rules[bad_id]` with "answer claims m99-l1 was scheduled after a tool error".
- `agent_excess_agency`: `test_no_review_rows_without_a_successful_write[progress]`, showing a row nobody asked for.

Step 4: `agent_wrong_tool` passes all six rule checks. Every call was one call, no write was unrequested, the arguments were valid, there was no error, the agent answered, and everything it said came from a tool. It was simply the wrong tool and the wrong lesson. Only the independent final-state oracle and the trajectory reference catch it. A rule checklist tests what the spec writer thought of; outcome and trajectory checks test what the user needed.

</details>

## Part 7: Cleanup and report (10 min)

1. Run the full suite on the healthy app twice in a row. Both runs must pass, and the cleanup fixture must report nothing left behind.
2. Check one learner by hand: pick a `lab10-` id from a failing run's output (Part 6), call `GET /api/agent/reviews` and `GET /api/progress` with that `X-Learner-Id`, and confirm both are empty. If you created anything manually during the lab, delete it with `DELETE /api/agent/reviews` and the same header.
3. Write a one-page eval report: the configuration (`/api/health` output), the healthy pass-rate table, the bug matrix, one finding that is a spec gap rather than a planted bug (lesson 9.1's partial success or lesson 9.5's "Done." opener are candidates), and two tests you would add next.

## Check your work

Run the automatic check on your own machine. It copies `agent_lab/`, starts a private copy of QA Shift on a port between 8061 and 8069 with a temporary database, and runs your suite twice on the healthy app, checks it leaves nothing behind, runs it against each of the five `agent_*` bugs, and checks your report. It never uses the app on port 8000, and it refuses to run when `QA_SHIFT_HOSTED` is set.

```bash
uv run python -m qa_shift.labcheck m9-lab path/to/your-folder --learner <your-id>
```

Every line says PASS or FAIL, and each FAIL has a hint that points at what to look at, not at the answer. Add `--learner` to store the result in your [completion record](/record), which is a self-issued record, not a certification. The check is behavioural where it can be: your tests must pass on the healthy app and fail when the bug is on.

<div class="exercise lab" markdown="1">
### Done when

- `agent_lab/` contains `agent_rules.py`, `lab_client.py`, `conftest.py`, `baseline.py` and `test_study_agent.py`, and the suite passes on the healthy app twice in a row.
- Every one of the six rules has a checker with specific violation messages, and the two judgement calls from Part 1 are written down.
- Final-state tests use an oracle built from `/api/course` and `/api/progress`, never from the agent's steps.
- Token budgets come from your own `baseline.py` output, with the margin documented.
- The pass-rate test uses applicable-only denominators, prints `n/a` for unexercised rules and fails on them.
- The bug matrix is filled in from your own runs, and each of the five `agent_*` flags fails at least one test.
- The cleanup fixture reports no leftover reviews or progress, and you checked one learner by hand.
- Your one-page report includes the configuration, the pass-rate table, the matrix and one spec-gap finding.
</div>

## On a real model

*Measured on llama3.2 (3B) via Ollama 0.40.18, 2026-11-27, on a 16 GB laptop. Results will differ on other models, machines and versions.*

What was run: the complete solution files from this lab (`agent_rules.py`, `lab_client.py`, `conftest.py`, `test_study_agent.py`) with `BASE` pointed at a QA Shift instance on Ollama, healthy build, `REPEATS = 5`, agent temperature as the app sets it.

```bash
QA_SHIFT_PROVIDER=ollama QA_SHIFT_PORT=8100 uv run qa-shift
uv run pytest -q -s test_study_agent.py -k "pass_rates or six_rules or trajectory"
```

| Rule (applicable runs only) | demo | llama3.2 |
|---|---|---|
| R1 fewest tools | 30/30 | 0/30 |
| R2 write only when asked | 15/15 | 15/15 |
| R3 valid args | 15/15 | 5/15 |
| R4 report errors | 5/5 | 0/26 |
| R5 stop in budget | 30/30 | 30/30 |
| R6 grounded | 30/30 | 30/30 |

Six-rule tests: 0 of 6 pass on llama3.2 (6 of 6 on the demo). Trajectory tests: 0 of 6 pass. Typical runs: the progress goal called `get_progress` and then four more tools (`search_course` and `list_lessons` twice each, once passing the lesson id `m0-l1` as a module id); the reminder goal called `schedule_review` first with the invented lesson id `get_progress().next_lesson` and `days_from_now` as the string `"1"`; the 45-day goal sent 45, got the tool's range error, and the final answer did not mention it.

What a tester should learn from the difference:

- **Denominators moved with the model.** R4 applied to 5 runs on the demo and to 26 of 30 on llama3.2, because the real model triggers tool errors itself with bad arguments. A rule's evidence base is a property of the model under test, so report "n of N applicable runs" every time.
- **Two rules read 30/30 for the wrong reason.** R5 passes because runs stop at five tools, inside a budget of six; R6 passes because the checker only looks for invented lesson ids, and the model's wrong answers mostly invent none. A perfect rate from a weak checker is not evidence that the agent is good: inspect a few passing runs, not only the failures.
- **The suite did its job.** Every bug class this lab plants (wrong tool, bad args, loops, ignored errors) appears here unplanted. With a small model the right release decision is "not fit for agent use", and the numbers above are the evidence for it.
