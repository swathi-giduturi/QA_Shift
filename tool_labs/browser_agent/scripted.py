"""The scripted baseline for the study-agent page: fixed steps, explicit assertions."""

from __future__ import annotations

from playwright.sync_api import Page, expect


def study_agent_default_run(page: Page, base: str) -> dict[str, str]:
    page.goto(f"{base}/agent")
    page.get_by_test_id("agent-run").click()
    expect(page.get_by_test_id("stop-reason")).to_have_text("final")
    expect(page.get_by_test_id("step-tool").first).to_have_text("get_progress")
    return {"answer": page.get_by_test_id("agent-answer").inner_text().split("\n")[0],
            "stop": page.get_by_test_id("stop-reason").inner_text(),
            "run": page.get_by_test_id("run-id").inner_text()}
