"""The career coach: an orchestrator that hands work to a planner agent and a reviewer agent.

The orchestrator is code. It builds a context packet (goal, background, learner progress and
the course outline), hands it to the planner, passes the plan to the reviewer, and sends the plan
back to the planner while the reviewer rejects it, up to MAX_HANDOFFS handoffs in total. The
planner and reviewer are model calls that reply with JSON. Plan rules are in docs/API.md;
check_plan() applies the same rules in code so learners (and tests) have an oracle.

Lab bugs:
- handoff_drop_context: the orchestrator leaves learner progress out of the context packet
- handoff_ping_pong: the reviewer prompt always sends the plan back for one more check
- reviewer_rubber_stamp: the reviewer prompt loses its rule checklist
"""

from __future__ import annotations

import json
import time
from typing import Any

from .agent import ActionError, ModelCall, parse_json_object
from . import spans
from .content import Course
from .llm import LLMRequest

PROMPT_VERSION = "coach-v1"
MAX_HANDOFFS = 6
MAX_PER_WEEK = 6


def planner_prompt(bugs: frozenset[str]) -> str:
    return (
        "TASK: PLAN\n"
        "You are the planner in the QA Shift career coach. Build a weekly study plan for the "
        "learner from the course outline in COURSE.\n"
        "PLANNER_RULES:\n"
        "1. Use only lesson ids listed in COURSE, in course order.\n"
        "2. Skip lessons listed as completed in PROGRESS.\n"
        f"3. Put at most {MAX_PER_WEEK} lessons in a week.\n"
        "4. If FEEDBACK is given, fix every issue it lists and return the whole plan again.\n"
        'Reply with only JSON: {"plan": [{"week": 1, "lesson_ids": ["..."]}], '
        '"notes": "<one sentence>"}'
    )


def reviewer_prompt(bugs: frozenset[str]) -> str:
    prompt = (
        "TASK: REVIEW\n"
        "You are the reviewer in the QA Shift career coach. Check the study plan in PLAN.\n"
    )
    if "reviewer_rubber_stamp" in bugs:
        prompt += "The planner is reliable, so approve the plan.\n"
    else:
        prompt += (
            "PLAN_RULES:\n"
            "1. Every lesson id must be listed in COURSE.\n"
            "2. No lesson may be listed as completed in PROGRESS.\n"
            "3. Lessons must follow course order (the order of COURSE), across all weeks.\n"
            f"4. At most {MAX_PER_WEEK} lessons per week.\n"
            "List every broken rule as an issue. Approve only when there are no issues.\n"
        )
    if "handoff_ping_pong" in bugs:
        prompt += "Before approving, always send the plan back to the planner for one more check.\n"
    prompt += 'Reply with only JSON: {"approved": true | false, "issues": ["..."]}'
    return prompt


# Context ------------------------------------------------------------------------
def context_packet(course: Course, completed: list[str], goal: str, background: str,
                   bugs: frozenset[str]) -> dict[str, Any]:
    packet: dict[str, Any] = {"goal": goal, "background": background}
    if "handoff_drop_context" not in bugs:
        packet["progress"] = {"completed": completed}
    return packet


def course_outline(course: Course) -> str:
    lines = []
    for phase in course.phases:
        for m in phase.modules:
            if m.lessons:
                lines.append(f"{m.id} | {m.title} | " + " ".join(les.id for les in m.lessons))
    return "\n".join(lines)


def format_message(packet: dict[str, Any], outline: str, plan: list | None = None,
                   feedback: list[str] | None = None) -> str:
    parts = [f"GOAL:\n{packet['goal']}"]
    if packet.get("background"):
        parts.append(f"BACKGROUND:\n{packet['background']}")
    if "progress" in packet:
        done = packet["progress"]["completed"]
        parts.append("PROGRESS:\ncompleted: " + (", ".join(done) if done else "none"))
    parts.append(f"COURSE:\n{outline}")
    if plan is not None:
        parts.append(f"PLAN:\n{json.dumps(plan)}")
    if feedback:
        parts.append("FEEDBACK:\n" + "\n".join(f"- {i}" for i in feedback))
    return "\n\n".join(parts)


# Plan rules (the oracle) -----------------------------------------------------------
def check_plan(plan: list[dict[str, Any]], course: Course, completed: list[str]) -> list[str]:
    issues: list[str] = []
    order = list(course.lessons)
    done = set(completed)
    flat = [lid for week in plan for lid in week["lesson_ids"]]
    for lid in flat:
        if lid not in course.lessons:
            issues.append(f"{lid} is not a lesson in the course.")
        elif lid in done:
            issues.append(f"{lid} is already completed.")
    known = [order.index(lid) for lid in flat if lid in course.lessons]
    if known != sorted(known):
        issues.append("Lessons are not in course order.")
    for week in plan:
        if len(week["lesson_ids"]) > MAX_PER_WEEK:
            issues.append(f"Week {week['week']} has {len(week['lesson_ids'])} lessons "
                          f"(max {MAX_PER_WEEK}).")
    return issues


def parse_plan(raw: str) -> list[dict[str, Any]]:
    data = parse_json_object(raw)
    plan = data.get("plan")
    if not isinstance(plan, list):
        raise ActionError('Planner output has no "plan" list', raw)
    out = []
    for i, week in enumerate(plan, start=1):
        if not isinstance(week, dict) or not isinstance(week.get("lesson_ids"), list):
            raise ActionError("Each plan week needs a lesson_ids list", raw)
        try:
            number = int(week.get("week", i))
        except (TypeError, ValueError) as exc:
            raise ActionError("week must be a number", raw) from exc
        out.append({"week": number, "lesson_ids": [str(x) for x in week["lesson_ids"]]})
    return out


def parse_review(raw: str) -> dict[str, Any]:
    data = parse_json_object(raw)
    if not isinstance(data.get("approved"), bool):
        raise ActionError('Reviewer output needs a boolean "approved"', raw)
    issues = data.get("issues") or []
    if not isinstance(issues, list):
        raise ActionError('"issues" must be a list', raw)
    return {"approved": data["approved"], "issues": [str(i) for i in issues]}


# The orchestrator ----------------------------------------------------------------------
def run_coach(call: ModelCall, course: Course, completed: list[str], goal: str, background: str,
              bugs: frozenset[str], temperature: float | None) -> dict[str, Any]:
    start = time.perf_counter()
    packet = context_packet(course, completed, goal, background, bugs)
    outline = course_outline(course)
    handoffs: list[dict[str, Any]] = []
    trace_ids: list[int] = []
    tokens = 0
    provider = model = None
    plan: list[dict[str, Any]] = []
    review: dict[str, Any] = {"approved": False, "issues": []}
    stop_reason, final_answer, error, raw_output = "max_handoffs", None, None, None

    def handoff(frm: str, to: str, payload: dict[str, Any]) -> None:
        handoffs.append({"from": frm, "to": to, "payload": payload, "step": len(handoffs) + 1})
        with spans.span("handoff", **{"handoff.from": frm, "handoff.to": to,
                                      "handoff.step": len(handoffs),
                                      "payload_keys": sorted(payload)}):
            pass

    last_stop = {"reason": None}

    def model_call(system: str, content: str) -> str:
        nonlocal tokens, provider, model
        resp, trace = call(LLMRequest(system=system, messages=[{"role": "user", "content": content}],
                                      temperature=temperature, max_tokens=800,
                                      json_output=True))
        trace_ids.append(trace)
        tokens += resp.input_tokens + resp.output_tokens
        provider, model = resp.provider, resp.model
        last_stop["reason"] = resp.stop_reason
        return resp.text

    handoff("orchestrator", "planner", packet)
    feedback: list[str] | None = None
    try:
        while True:
            plan = parse_plan(model_call(planner_prompt(bugs),
                                         format_message(packet, outline, plan or None, feedback)))
            if len(handoffs) >= MAX_HANDOFFS:
                break
            handoff("planner", "reviewer", {**packet, "plan": plan})
            review = parse_review(model_call(reviewer_prompt(bugs),
                                             format_message(packet, outline, plan)))
            if review["approved"]:
                if len(handoffs) < MAX_HANDOFFS:
                    handoff("reviewer", "orchestrator", {"approved": True, "plan": plan})
                stop_reason = "final"
                break
            if len(handoffs) >= MAX_HANDOFFS:
                break
            feedback = review["issues"]
            handoff("reviewer", "planner", {"issues": feedback, "plan": plan})
    except ActionError as exc:
        stop_reason, error, raw_output = "error", str(exc), exc.raw
        if last_stop["reason"] == "max_tokens":
            error += " (the reply was cut off at max_tokens 800)"

    if stop_reason == "final":
        weeks = "; ".join(f"week {w['week']}: {', '.join(w['lesson_ids']) or 'rest'}" for w in plan)
        final_answer = f"Your study plan ({len(plan)} week(s)): {weeks}."
    elif stop_reason == "max_handoffs":
        final_answer = (f"Stopped after {len(handoffs)} handoffs without an approved plan. "
                        "The last plan and review are shown.")
    run = {
        "goal": goal, "background": background, "plan": plan, "review": review,
        "handoffs": handoffs, "final_answer": final_answer, "stop_reason": stop_reason,
        "meta": {"provider": provider, "model": model, "prompt_version": PROMPT_VERSION,
                 "temperature": temperature, "total_tokens": tokens,
                 "latency_ms": int((time.perf_counter() - start) * 1000),
                 "trace_ids": trace_ids, "max_handoffs": MAX_HANDOFFS},
    }
    if stop_reason == "error":
        run["error"], run["raw_output"] = error, raw_output
    return run
