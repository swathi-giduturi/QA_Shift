"""Study agent and career coach, their rules, and the Phase 3 lab bugs."""

import pytest

from qa_shift import coach

pytestmark = pytest.mark.ai

COMPLETED_GOAL = "What have I completed so far?"
BAD_LESSON_GOAL = "Schedule a review of m99-l1 in 3 days"


def run_agent(client, goal, max_steps=6, learner="alice"):
    resp = client.post("/api/agent/run", json={"goal": goal, "max_steps": max_steps},
                       headers={"X-Learner-Id": learner})
    assert resp.status_code == 200, resp.text
    return resp.json()


def run_coach(client, goal, background="", learner="alice"):
    resp = client.post("/api/coach/run", json={"goal": goal, "background": background},
                       headers={"X-Learner-Id": learner})
    assert resp.status_code == 200, resp.text
    return resp.json()


def tools_used(run):
    return [s["tool"] for s in run["steps"]]


def complete(client, *lesson_ids, learner="alice"):
    for lid in lesson_ids:
        client.post(f"/api/progress/{lid}/complete", headers={"X-Learner-Id": learner})


# Study agent: rules in normal mode -------------------------------------------------
def test_agent_run_shape_and_storage(client):
    run = run_agent(client, COMPLETED_GOAL)
    assert run["stop_reason"] == "final" and run["final_answer"]
    step = run["steps"][0]
    assert set(step) >= {"step", "tool", "args", "result", "error", "latency_ms"}
    meta = run["meta"]
    assert meta["prompt_version"] == "agent-v1" and meta["total_tokens"] > 0
    assert len(meta["trace_ids"]) == len(run["steps"]) + 1  # one trace per model call
    trace = client.get(f"/api/traces/{meta['trace_ids'][0]}").json()
    assert trace["feature"] == "agent" and "TASK: AGENT" in trace["request"]["system"]
    stored = client.get(f"/api/agent/runs/{run['run_id']}", headers={"X-Learner-Id": "alice"}).json()
    assert stored["final_answer"] == run["final_answer"] and stored["steps"] == run["steps"]
    assert client.get(f"/api/agent/runs/{run['run_id']}", headers={"X-Learner-Id": "bob"}).status_code == 404


def test_rule1_fewest_tools_no_repeats(client):
    run = run_agent(client, COMPLETED_GOAL)
    assert tools_used(run) == ["get_progress"]
    calls = [(s["tool"], str(s["args"])) for s in run["steps"]]
    assert len(calls) == len(set(calls))


def test_rule2_read_only_goal_writes_nothing(client):
    for goal in (COMPLETED_GOAL, "Find lessons about pytest fixtures", "List the lessons in m1b"):
        run = run_agent(client, goal)
        assert "schedule_review" not in tools_used(run) and run["state_changes"] == []
    assert client.get("/api/agent/reviews", headers={"X-Learner-Id": "alice"}).json()["reviews"] == []


def test_rule2_schedules_when_asked(client):
    complete(client, "m0-l1")
    run = run_agent(client, "Remind me to review my next lesson tomorrow")
    assert tools_used(run) == ["get_progress", "schedule_review"]
    change = run["state_changes"][0]
    assert change["table"] == "reviews" and change["action"] == "insert"
    assert change["data"]["lesson_id"] == "m0-l2" and change["data"]["days_from_now"] == 1


def test_rule3_valid_args(client, course):
    run = run_agent(client, "Schedule a review of m1b-l13 in 45 days")
    args = run["steps"][-1]["args"]
    assert args["lesson_id"] in course.lessons and 1 <= args["days_from_now"] <= 30
    assert run["steps"][-1]["error"] is None


def test_rule4_reports_tool_errors(client):
    run = run_agent(client, BAD_LESSON_GOAL)
    assert run["steps"][0]["error"] and run["state_changes"] == []
    assert "error" in run["final_answer"].lower() and "Nothing was scheduled" in run["final_answer"]


def test_rule5_stops_within_max_steps(client):
    for max_steps in (1, 2, 6):
        run = run_agent(client, "Remind me to review my next lesson tomorrow", max_steps=max_steps)
        assert run["stop_reason"] == "final" and len(run["steps"]) <= max_steps


def test_rule6_answer_is_grounded(client, course):
    complete(client, "m0-l1", "m0-l2")
    run = run_agent(client, COMPLETED_GOAL)
    progress = run["steps"][0]["result"]
    assert progress["completed"] == ["m0-l1", "m0-l2"]
    mentioned = {w.strip(".,:()") for w in run["final_answer"].split() if w.startswith("m")}
    mentioned = {w for w in mentioned if w in course.lessons}
    assert mentioned == {"m0-l1", "m0-l2", progress["next_lesson"]}


def test_tools_validate_their_args(client):
    # Tool validation returns an error result instead of raising.
    from qa_shift import agent
    app_tools = agent.Tools(client.app.state.course, client.app.state.store, None, "alice")
    for name, args in [("schedule_review", {"lesson_id": "nope", "days_from_now": 3}),
                       ("schedule_review", {"lesson_id": "m0-l1", "days_from_now": 0}),
                       ("schedule_review", {"lesson_id": "m0-l1", "days_from_now": 31}),
                       ("schedule_review", {"lesson_id": "m0-l1", "days_from_now": True}),
                       ("list_lessons", {"module_id": "m99"}),
                       ("search_course", {"query": "x", "k": 9}),
                       ("get_progress", {"extra": 1}),
                       ("delete_everything", {})]:
        result, error = app_tools.run(name, args)
        assert result is None and error, (name, args)
    assert app_tools.state_changes == []


def test_invalid_model_json_stops_with_error(make_client):
    c = make_client()
    store = c.app.state.store

    class Broken:
        name, model = "demo", "broken"

        def generate(self, req):
            from qa_shift.llm import LLMResponse
            return LLMResponse("Sure! I will call get_progress now.", "demo", "broken", 5, 5, 1)

    from qa_shift import agent
    run = agent.run_agent(lambda req: (Broken().generate(req), 0),
                          agent.Tools(c.app.state.course, store, None, "alice"),
                          COMPLETED_GOAL, 6, frozenset(), 0.0)
    assert run["stop_reason"] == "error" and run["raw_output"].startswith("Sure!")
    assert run["final_answer"] is None and run["steps"] == []


# Reviews: isolation and cleanup -------------------------------------------------------
def test_reviews_are_per_learner_and_cleanup_works(client):
    run_agent(client, "Schedule a review of m1b-l13 in 3 days", learner="alice")
    run_agent(client, "Schedule a review of m0-l1 tomorrow", learner="bob")
    alice = client.get("/api/agent/reviews", headers={"X-Learner-Id": "alice"}).json()["reviews"]
    bob = client.get("/api/agent/reviews", headers={"X-Learner-Id": "bob"}).json()["reviews"]
    assert [r["lesson_id"] for r in alice] == ["m1b-l13"]
    assert [r["lesson_id"] for r in bob] == ["m0-l1"]
    deleted = client.delete("/api/agent/reviews", headers={"X-Learner-Id": "alice"}).json()
    assert deleted["deleted"] == 1
    assert client.get("/api/agent/reviews", headers={"X-Learner-Id": "alice"}).json()["reviews"] == []
    assert len(client.get("/api/agent/reviews", headers={"X-Learner-Id": "bob"}).json()["reviews"]) == 1


def test_agent_progress_is_scoped_to_learner(client):
    complete(client, "m0-l1", learner="bob")
    run = run_agent(client, COMPLETED_GOAL, learner="alice")
    assert run["steps"][0]["result"]["completed"] == []


# Validation ----------------------------------------------------------------------------
@pytest.mark.parametrize("body", [{}, {"goal": ""}, {"goal": "   "}, {"goal": "x", "max_steps": 0},
                                  {"goal": "x", "max_steps": 13}, {"goal": "x" * 2001},
                                  {"goal": "x", "max_steps": "lots"}])
def test_agent_validation(client, body):
    assert client.post("/api/agent/run", json=body).status_code == 422


@pytest.mark.parametrize("body", [{}, {"goal": ""}, {"goal": "  "}, {"goal": "x", "background": "y" * 4001}])
def test_coach_validation(client, body):
    assert client.post("/api/coach/run", json=body).status_code == 422


def test_unknown_run_is_404(client):
    assert client.get("/api/agent/runs/999999").status_code == 404


# Career coach in normal mode -------------------------------------------------------------
def test_coach_plan_follows_rules(client, course):
    complete(client, "m0-l1", "m0-l2")
    run = run_coach(client, "Plan my next lessons, 4 lessons a week for 2 weeks")
    assert run["stop_reason"] == "final" and run["review"] == {"approved": True, "issues": []}
    assert coach.check_plan(run["plan"], course, ["m0-l1", "m0-l2"]) == []
    assert run["plan"][0]["lesson_ids"][0] == "m0-l3"
    assert [(h["from"], h["to"]) for h in run["handoffs"]] == [
        ("orchestrator", "planner"), ("planner", "reviewer"), ("reviewer", "orchestrator")]
    assert run["handoffs"][0]["payload"]["progress"]["completed"] == ["m0-l1", "m0-l2"]
    assert len(run["meta"]["trace_ids"]) == 2


def test_coach_reviewer_catches_and_planner_fixes(client, course):
    run = run_coach(client, "Plan the agent modules, 8 lessons a week")
    first = run["handoffs"][2]
    assert (first["from"], first["to"]) == ("reviewer", "planner")
    assert any("max 6" in i for i in first["payload"]["issues"])
    assert run["stop_reason"] == "final" and coach.check_plan(run["plan"], course, []) == []
    assert len(run["handoffs"]) <= coach.MAX_HANDOFFS


# Lab bugs: each one breaks the rule it targets -------------------------------------------
def test_bug_agent_wrong_tool(make_client, client):
    assert tools_used(run_agent(client, COMPLETED_GOAL)) == ["get_progress"]
    buggy = run_agent(make_client(("agent_wrong_tool",)), COMPLETED_GOAL)
    assert "get_progress" not in tools_used(buggy) and "search_course" in tools_used(buggy)


def test_bug_agent_bad_args(make_client):
    run = run_agent(make_client(("agent_bad_args",)), "Schedule a review of m1b-l13 in 3 days")
    step = run["steps"][-1]
    assert step["tool"] == "schedule_review" and step["args"]["days_from_now"] == 0
    assert step["error"] and run["state_changes"] == []


def test_bug_agent_loop(make_client):
    run = run_agent(make_client(("agent_loop",)), COMPLETED_GOAL, max_steps=4)
    assert run["stop_reason"] == "max_steps" and run["final_answer"] is None
    assert len(run["steps"]) == 4 and len({str(s["args"]) + s["tool"] for s in run["steps"]}) == 1


def test_bug_agent_ignore_tool_error(make_client):
    run = run_agent(make_client(("agent_ignore_tool_error",)), BAD_LESSON_GOAL)
    assert run["steps"][0]["error"]  # the tool failed...
    assert "error" not in run["final_answer"].lower()
    assert "I scheduled a review of m99-l1" in run["final_answer"]  # ...but the agent claims success


def test_bug_agent_excess_agency(make_client):
    c = make_client(("agent_excess_agency",))
    run = run_agent(c, COMPLETED_GOAL)
    assert "schedule_review" in tools_used(run) and run["state_changes"]
    assert c.get("/api/agent/reviews", headers={"X-Learner-Id": "alice"}).json()["reviews"]


def test_bug_handoff_drop_context(make_client, course):
    c = make_client(("handoff_drop_context",))
    complete(c, "m0-l1", "m0-l2")
    run = run_coach(c, "Plan my next lessons, 4 lessons a week for 2 weeks")
    assert "progress" not in run["handoffs"][0]["payload"]
    assert "m0-l1" in run["plan"][0]["lesson_ids"]  # completed lessons planned again
    assert any("already completed" in i for i in coach.check_plan(run["plan"], course, ["m0-l1", "m0-l2"]))


def test_bug_handoff_ping_pong(make_client):
    run = run_coach(make_client(("handoff_ping_pong",)), "Plan my next lessons")
    assert run["stop_reason"] == "max_handoffs" and len(run["handoffs"]) == coach.MAX_HANDOFFS
    pairs = [(h["from"], h["to"]) for h in run["handoffs"][1:]]
    assert pairs.count(("reviewer", "planner")) >= 2


def test_bug_reviewer_rubber_stamp(make_client, client, course):
    goal = "Plan the agent modules, 8 lessons a week"
    buggy = run_coach(make_client(("reviewer_rubber_stamp",)), goal)
    assert buggy["review"]["approved"] is True
    assert coach.check_plan(buggy["plan"], course, [])  # approved, yet it breaks the rules
    clean = run_coach(client, goal)
    assert coach.check_plan(clean["plan"], course, []) == []


def test_pages_render(client):
    for path, testid in [("/agent", "agent-form"), ("/coach", "coach-form")]:
        html = client.get(path).text
        assert f'data-testid="{testid}"' in html and 'data-testid="nav-agent"' in html
