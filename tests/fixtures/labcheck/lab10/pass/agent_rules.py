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
