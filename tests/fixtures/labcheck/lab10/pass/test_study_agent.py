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
