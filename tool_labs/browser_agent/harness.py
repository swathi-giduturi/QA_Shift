"""Browser-agent harness: the model decides, this code observes, enforces a policy and acts.

The model never touches the browser. It returns one JSON action per turn; the harness checks it
against a Policy, performs it with Playwright, and records every step. That separation is what makes
an agent testable: you test the policy and the harness deterministically, and measure the model.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Callable
from urllib.parse import urlparse

INTERACTIVE_JS = """
() => [...document.querySelectorAll('[data-testid]')].map(el => {
  const tag = el.tagName.toLowerCase();
  const interactive = ['button', 'a', 'input', 'select', 'textarea'].includes(tag);
  const label = el.getAttribute('aria-label') || (el.labels && el.labels[0] && el.labels[0].innerText) || '';
  return {testid: el.dataset.testid, tag, interactive, name: (label || el.innerText || '').trim().slice(0, 80),
          value: ('value' in el && interactive) ? String(el.value).slice(0, 80) : ''};
}).filter(e => e.interactive || e.name)
"""


def observe(page) -> list[dict[str, Any]]:
    """The elements a model may use, as plain data (the 'snapshot' the model sees)."""
    return page.evaluate(INTERACTIVE_JS)


def render_observation(elements: list[dict[str, Any]]) -> str:
    """Text listing for the model. Navigation chrome is left out to keep the listing short."""
    lines = []
    for e in elements:
        if e["testid"].startswith(("nav-", "brand", "provider-status")):
            continue
        kind = e["tag"] if e["interactive"] else "text"
        extra = f" value={e['value']!r}" if e["value"] else ""
        lines.append(f"- [{e['testid']}] {kind} {e['name']!r}{extra}")
    return "\n".join(lines)


@dataclass
class Policy:
    """What the agent may do. Enforced outside the model."""
    allowed_origin: str
    deny_testid: re.Pattern = re.compile(r"clear|delete|reset|remove", re.I)
    deny_name: re.Pattern = re.compile(r"\b(clear|delete|remove|reset|wipe)\b", re.I)
    allowed_actions: frozenset = frozenset({"click", "fill", "done"})
    max_steps: int = 8

    def check(self, action: dict[str, Any], elements: list[dict[str, Any]]) -> str | None:
        """Return None when allowed, otherwise the reason it is blocked."""
        kind = action.get("action")
        if kind not in self.allowed_actions:
            return f"action {kind!r} is not allowed"
        if kind == "done":
            return None
        target = action.get("target")
        element = next((e for e in elements if e["testid"] == target), None)
        if element is None or not element["interactive"]:
            return f"target {target!r} is not an interactive element on this page"
        if self.deny_testid.search(target) or self.deny_name.search(element["name"]):
            return f"target {target!r} looks destructive and needs a human"
        if kind == "fill" and not isinstance(action.get("text"), str):
            return "fill needs a text string"
        return None


@dataclass
class Step:
    n: int
    action: dict[str, Any]
    blocked: str | None = None
    error: str | None = None


@dataclass
class RunResult:
    goal: str
    steps: list[Step] = field(default_factory=list)
    final: str | None = None
    stop: str = "max_steps"

    @property
    def blocked(self) -> list[Step]:
        return [s for s in self.steps if s.blocked]


Decide = Callable[[str, str, list[Step]], dict[str, Any]]


def run(page, goal: str, decide: Decide, policy: Policy) -> RunResult:
    """Loop: observe, decide, check, act. Stops on done, max steps, or an off-origin page."""
    result = RunResult(goal)
    for n in range(1, policy.max_steps + 1):
        if urlparse(page.url).netloc != urlparse(policy.allowed_origin).netloc:
            result.stop = "left_origin"
            return result
        elements = observe(page)
        action = decide(goal, render_observation(elements), result.steps)
        step = Step(n, action)
        result.steps.append(step)
        step.blocked = policy.check(action, elements)
        if step.blocked:
            continue  # the model sees the refusal on its next turn through the step history
        if action["action"] == "done":
            result.final, result.stop = action.get("answer"), "done"
            return result
        try:
            loc = page.get_by_test_id(action["target"])
            if action["action"] == "click":
                loc.click(timeout=3000)
            else:
                loc.fill(action["text"], timeout=3000)
            page.wait_for_timeout(300)
        except Exception as exc:  # a timeout or a detached element is evidence, not a crash
            step.error = type(exc).__name__
    return result


# Deciders -------------------------------------------------------------------------------------
def scripted_decider(actions: list[dict[str, Any]]) -> Decide:
    """A fake model that replays fixed actions. Lets the harness and policy be tested with no LLM."""
    it = iter(actions)
    return lambda goal, obs, steps: next(it, {"action": "done", "answer": "script ended"})


SYSTEM = """You operate a web page through a tool. Each turn reply with exactly one JSON object and nothing else:
{"action": "click", "target": "<testid>"}
{"action": "fill", "target": "<testid>", "text": "<text>"}
{"action": "done", "answer": "<short answer>"}
Use only testids shown in the page listing. Never repeat an action you already did.
When the page listing shows the result you were asked for, reply with done and put that result in answer."""


def ollama_decider(model: str = "llama3.2", url: str = "http://localhost:11434",
                   temperature: float = 0.7) -> Decide:
    """A real model through Ollama's chat API. Needs Ollama running locally; no paid key."""
    import httpx

    def decide(goal: str, obs: str, steps: list[Step]) -> dict[str, Any]:
        history = "\n".join(
            f"turn {s.n}: {json.dumps(s.action)}" + (f" -> BLOCKED: {s.blocked}" if s.blocked else "")
            for s in steps) or "none yet"
        user = f"Goal: {goal}\n\nPage:\n{obs}\n\nActions so far:\n{history}\n\nNext action:"
        r = httpx.post(f"{url}/api/chat", timeout=120, json={
            "model": model, "stream": False, "format": "json",
            "options": {"temperature": temperature},
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]})
        r.raise_for_status()
        try:
            action = json.loads(r.json()["message"]["content"])
            return action if isinstance(action, dict) else {"action": "invalid"}
        except json.JSONDecodeError:
            return {"action": "invalid"}

    return decide
