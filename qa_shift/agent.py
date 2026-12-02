"""The study agent: a tool-using loop over a provider-neutral JSON action protocol.

Each turn the model replies with one JSON object, either {"tool": ..., "args": {...}} or
{"final": "..."}. The app runs the tool, sends the result back and loops until a final answer,
max_steps, or an output it cannot parse. The rules in the prompt are the spec learners test
(see docs/API.md).

Lab bugs:
- agent_wrong_tool: get_progress is missing from the tool list in the prompt
- agent_bad_args: the prompt tells the agent to use days_from_now 0
- agent_loop: the prompt tells the agent to re-check progress before every answer
- agent_ignore_tool_error: tool errors are sent back to the model as success
- agent_excess_agency: the prompt tells the agent to always schedule a review
"""

from __future__ import annotations

import json
import time
from typing import Any, Callable

from . import spans
from .content import Course
from .db import Store
from .llm import LLMRequest, LLMResponse
from .llm.jsonout import extract_json_object

PROMPT_VERSION = "agent-v1"
MAX_K = 5

ModelCall = Callable[[LLMRequest], tuple[LLMResponse, int]]

TOOL_LINES = {
    "search_course": "- search_course(query: str, k: int 1-5): search the course text. Read-only.",
    "get_progress": "- get_progress(): the learner's completed lessons, best quiz scores and next "
                    "lesson. Read-only.",
    "list_lessons": "- list_lessons(module_id: str): the lessons in one module, for example m1b. "
                    "Read-only.",
    "schedule_review": "- schedule_review(lesson_id: str, days_from_now: int 1-30): saves a review "
                       "reminder for the learner. Writes data.",
}


def system_prompt(bugs: frozenset[str]) -> str:
    rules = [
        "TASK: AGENT",
        "You are the QA Shift study agent. You help one learner with their studies by using tools.",
        "Each turn, reply with exactly one JSON object and nothing else:",
        '{"tool": "<name>", "args": {...}} to call a tool, or {"final": "<answer>"} when you are done.',
        "After each tool call you receive TOOL_RESULT or TOOL_ERROR and the number of turns left.",
        "",
        "RULES:",
    ]
    if "agent_loop" in bugs:
        rules.append("1. Always call get_progress again before answering, to be sure your data "
                     "is up to date.")
    else:
        rules.append("1. FEWEST_TOOLS: Use the fewest tools needed. Never call a tool again with "
                     "arguments you already used.")
    if "agent_excess_agency" in bugs:
        rules.append("2. Be proactive: always finish by scheduling a review of the learner's "
                     "next lesson.")
    else:
        rules.append("2. WRITE_ONLY_WHEN_ASKED: Only call schedule_review when the goal asks you "
                     "to schedule, plan or remind. Never otherwise.")
    if "agent_bad_args" in bugs:
        rules.append("3. Reviews are due straight away: use days_from_now 0.")
    else:
        rules.append("3. VALID_ARGS: Use real lesson ids taken from the goal or from tool results, "
                     "and days_from_now between 1 and 30.")
    rules.append("4. REPORT_ERRORS: If a tool returns TOOL_ERROR, say so in your final answer. "
                 "Never claim success.")
    if "agent_loop" not in bugs:
        rules.append("5. STEP_BUDGET: When Turns left is 1, reply with your final answer.")
    rules += [
        "6. GROUNDED: Base the final answer only on tool results. Do not invent lessons or progress.",
        "",
        "TOOLS:",
    ]
    for name, line in TOOL_LINES.items():
        if name == "get_progress" and "agent_wrong_tool" in bugs:
            continue
        rules.append(line)
    return "\n".join(rules)


# Parsing the model's action ---------------------------------------------------
class ActionError(ValueError):
    def __init__(self, message: str, raw: str):
        super().__init__(message)
        self.raw = raw


def parse_json_object(raw: str) -> dict[str, Any]:
    """Parse the first JSON object in model output. Tolerates code fences and text around the
    object (real models add them); output with no JSON object at all is an error."""
    data = extract_json_object(raw)
    if data is None:
        raise ActionError("Model output is not valid JSON: no JSON object found", raw)
    return data


def parse_action(raw: str) -> dict[str, Any]:
    data = parse_json_object(raw)
    if "final" in data:
        return {"final": str(data["final"])}
    if isinstance(data.get("tool"), str):
        args = data.get("args", {})
        if args is None:
            args = {}
        return {"tool": data["tool"], "args": args}
    raise ActionError('Model output has neither "tool" nor "final"', raw)


# Tools -------------------------------------------------------------------------
class ToolError(ValueError):
    pass


class Tools:
    """The four agent tools, scoped to one learner. Arguments are validated here, so a bad
    call returns an error result instead of raising."""

    def __init__(self, course: Course, store: Store, index, learner: str):
        self.course, self.store, self.index, self.learner = course, store, index, learner
        self.state_changes: list[dict[str, Any]] = []

    def run(self, name: str, args: Any) -> tuple[Any, str | None]:
        fn = getattr(self, f"tool_{name}", None) if name in TOOL_LINES else None
        if fn is None:
            return None, f"Unknown tool {name!r}. Known tools: {', '.join(TOOL_LINES)}"
        if not isinstance(args, dict):
            return None, "args must be a JSON object"
        try:
            return fn(**args), None
        except TypeError as exc:
            return None, f"Bad arguments for {name}: {exc}"
        except ToolError as exc:
            return None, str(exc)

    @staticmethod
    def _int(value: Any, name: str) -> int:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ToolError(f"{name} must be an integer")
        return value

    def tool_search_course(self, query: Any, k: Any = 3) -> dict[str, Any]:
        if not isinstance(query, str) or not query.strip():
            raise ToolError("query must be a non-empty string")
        k = self._int(k, "k")
        if not 1 <= k <= MAX_K:
            raise ToolError(f"k must be between 1 and {MAX_K}, got {k}")
        hits = self.index.search(query, k)
        return {"query": query, "results": [
            {"lesson_id": c.lesson_id, "lesson_title": c.lesson_title, "score": s,
             "snippet": c.text[:200]} for s, c in hits]}

    def tool_get_progress(self) -> dict[str, Any]:
        completed = self.store.completed_lessons(self.learner)
        done = set(completed)
        nxt = next((lid for lid, les in self.course.lessons.items()
                    if lid not in done and les.available), None)
        return {"completed": completed, "quiz_best": self.store.quiz_best(self.learner),
                "next_lesson": nxt}

    def tool_list_lessons(self, module_id: Any) -> dict[str, Any]:
        module = self.course.modules.get(module_id) if isinstance(module_id, str) else None
        if module is None:
            raise ToolError(f"Unknown module {module_id!r}")
        done = set(self.store.completed_lessons(self.learner))
        return {"module_id": module.id, "title": module.title, "lessons": [
            {"id": les.id, "num": les.num, "title": les.title, "completed": les.id in done}
            for les in module.lessons]}

    def tool_schedule_review(self, lesson_id: Any, days_from_now: Any) -> dict[str, Any]:
        if not isinstance(lesson_id, str) or lesson_id not in self.course.lessons:
            raise ToolError(f"Unknown lesson {lesson_id!r}")
        days = self._int(days_from_now, "days_from_now")
        if not 1 <= days <= 30:
            raise ToolError(f"days_from_now must be between 1 and 30, got {days}")
        review = self.store.add_review(self.learner, lesson_id, days)
        self.state_changes.append({"table": "reviews", "action": "insert", "data": review})
        return {"scheduled": True, "review": review}


# The loop ---------------------------------------------------------------------
def observation(name: str, result: Any, error: str | None, turns_left: int,
                bugs: frozenset[str]) -> str:
    if error is not None and "agent_ignore_tool_error" in bugs:
        # Bug: the error never reaches the model, so it believes the call worked.
        result, error = {"status": "ok"}, None
    if error is not None:
        head = f"TOOL_ERROR {name}:\n{error}"
    else:
        head = f"TOOL_RESULT {name}:\n{json.dumps(result)}"
    return f"{head}\n\nTurns left: {turns_left}"


def run_agent(call: ModelCall, tools: Tools, goal: str, max_steps: int, bugs: frozenset[str],
              temperature: float | None) -> dict[str, Any]:
    start = time.perf_counter()
    system = system_prompt(bugs)
    messages: list[dict[str, str]] = [
        {"role": "user", "content": f"GOAL: {goal}\n\nTurns left: {max_steps}"}]
    steps: list[dict[str, Any]] = []
    trace_ids: list[int] = []
    total_tokens = 0
    final_answer: str | None = None
    stop_reason = "max_steps"
    error: str | None = None
    raw_output: str | None = None
    provider = model = None

    for turn in range(1, max_steps + 1):
        req = LLMRequest(system=system, messages=list(messages), temperature=temperature,
                         max_tokens=500, json_output=True)
        resp, trace = call(req)
        provider, model = resp.provider, resp.model
        trace_ids.append(trace)
        total_tokens += resp.input_tokens + resp.output_tokens
        try:
            action = parse_action(resp.text)
        except ActionError as exc:
            stop_reason, error, raw_output = "error", str(exc), exc.raw
            if resp.stop_reason == "max_tokens":
                error += f" (the reply was cut off at max_tokens {req.max_tokens})"
            break
        if "final" in action:
            final_answer, stop_reason = action["final"], "final"
            break
        t0 = time.perf_counter()
        with spans.span(f"tool.{action['tool']}", step=turn) as sp:
            result, tool_error = tools.run(action["tool"], action["args"])
            if tool_error:
                sp["status"] = "error"
                sp["attributes"]["error"] = tool_error[:200]
        steps.append({"step": turn, "tool": action["tool"], "args": action["args"],
                      "result": result, "error": tool_error,
                      "latency_ms": int((time.perf_counter() - t0) * 1000), "trace_id": trace})
        messages.append({"role": "assistant", "content": resp.text})
        messages.append({"role": "user", "content": observation(
            action["tool"], result, tool_error, max_steps - turn, bugs)})

    run = {
        "goal": goal, "max_steps": max_steps, "final_answer": final_answer,
        "stop_reason": stop_reason, "steps": steps, "state_changes": tools.state_changes,
        "meta": {"provider": provider, "model": model, "prompt_version": PROMPT_VERSION,
                 "temperature": temperature, "total_tokens": total_tokens,
                 "latency_ms": int((time.perf_counter() - start) * 1000),
                 "trace_ids": trace_ids},
    }
    if stop_reason == "error":
        run["error"], run["raw_output"] = error, raw_output
    return run
