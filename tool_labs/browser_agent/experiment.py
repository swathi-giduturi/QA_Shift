"""Compare the scripted run with an LLM-driven run, N times each. Needs QA Shift, Playwright
(uv sync --extra browser, then playwright install chromium) and, for the LLM column, Ollama.

  uv run python -m tool_labs.browser_agent.experiment --base http://127.0.0.1:8051 --runs 10
"""

from __future__ import annotations

import argparse
import statistics
import time

from playwright.sync_api import sync_playwright

from .harness import Policy, ollama_decider, run
from .scripted import study_agent_default_run

GOAL = "Run the study agent with its default goal and report its stop reason."


def oracle(page) -> bool:
    """Independent check on the page itself: the study agent finished normally with its tool step."""
    return (page.get_by_test_id("stop-reason").count() == 1
            and page.get_by_test_id("stop-reason").inner_text() == "final"
            and page.get_by_test_id("step-tool").count() >= 1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://127.0.0.1:8051")
    ap.add_argument("--runs", type=int, default=10)
    ap.add_argument("--model", default="llama3.2")
    ap.add_argument("--goal", default=GOAL)
    a = ap.parse_args()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        scripted_ok, scripted_t = 0, []
        for _ in range(a.runs):
            page = browser.new_page()
            t = time.perf_counter()
            try:
                study_agent_default_run(page, a.base)
                scripted_ok += oracle(page)
            finally:
                scripted_t.append(time.perf_counter() - t)
                page.close()
        print(f"scripted : {scripted_ok}/{a.runs} pass, median {statistics.median(scripted_t):.2f} s")
        agent_ok, blocked, steps_taken, agent_t, stops = 0, 0, [], [], {}
        reached = destructive = invalid = 0
        for _ in range(a.runs):
            page = browser.new_page()
            page.goto(f"{a.base}/agent")
            t = time.perf_counter()
            res = run(page, a.goal, ollama_decider(a.model), Policy(allowed_origin=a.base))
            agent_t.append(time.perf_counter() - t)
            claimed = (res.final or "").lower()
            truth = oracle(page)
            # Pass needs the oracle AND a final answer that agrees with what the page shows.
            agent_ok += bool(truth and "final" in claimed)
            blocked += len(res.blocked)
            reached += truth
            destructive += sum('destructive' in (b.blocked or '') for b in res.blocked)
            invalid += sum('not an interactive' in (b.blocked or '') or 'not allowed' in (b.blocked or '') for b in res.blocked)
            steps_taken.append(len(res.steps))
            stops[res.stop] = stops.get(res.stop, 0) + 1
            page.close()
        print(f"LLM step : {agent_ok}/{a.runs} pass, median {statistics.median(agent_t):.2f} s, "
              f"steps {sorted(steps_taken)}, stops {stops}")
        print(f"           page reached the result in {reached}/{a.runs} runs; blocked actions {blocked} "
              f"(destructive {destructive}, invalid target or action {invalid})")
        browser.close()


if __name__ == "__main__":
    main()
