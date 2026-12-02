"""Lab 16: run QA Shift in production (m15-lab).

Done when (lesson): run_profiles.py and monitor_checks.py run against a healthy app and all eight checks
pass; each of the five monitoring flags makes at least one check fail; simulated data is cleaned up; the
incident report separates causes, gives numbers with denominators, and has follow-up eval cases.
"""

from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path

from ..core import LabServer, Report, check_markdown, find_file, run_python, workspace

BUGS = ["monitor_silent_errors", "monitor_sampling_bias", "monitor_stale_baseline",
        "alert_threshold_inverted", "rating_lost"]
PROFILES = ["normal", "drift", "attack", "mixed"]
REPORT_SECTIONS = {
    "summary": ["summary"],
    "timeline": ["timeline"],
    "impact": ["impact"],
    "causes": ["cause"],
    "what went well and not": ["went well", "did not"],
    "follow-ups": ["follow-up", "follow up", "followup"],
}


def verdict_lines(output: str) -> tuple[int, int]:
    passes = len(re.findall(r"^\s*(?:\[?PASS\]?|OK|ok|✓)\b", output, re.M))
    fails = len(re.findall(r"^\s*(?:\[?FAIL\]?|FAILED|✗)\b", output, re.M))
    return passes, fails


def simulated_left(db: Path) -> int:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        return con.execute("SELECT COUNT(*) FROM requests WHERE simulated = 1").fetchone()[0]
    finally:
        con.close()


def check_incident(report: Report, root: Path) -> None:
    path = find_file(root, "incident_report.md") or find_file(root, "incident.md")
    text = check_markdown(report, "incident report", path, REPORT_SECTIONS, filename="incident_report.md")
    if not text:
        return
    fractions = len(re.findall(r"\b\d[\d,]*\s*(?:of|/)\s*\d[\d,]*\b", text))
    report.add("incident report gives numbers with denominators", fractions >= 3, f"{fractions} ratios",
               "Write 22 of 200, not just 11 percent.")
    cases = 0
    for line in text.splitlines():
        brace = line.find("{")
        if brace >= 0:
            try:
                row = json.loads(line[brace:line.rfind("}") + 1])
            except json.JSONDecodeError:
                continue
            if isinstance(row, dict) and row.get("id") and row.get("question"):
                cases += 1
    report.add("follow-ups include at least two eval cases in tutor_eval.jsonl format", cases >= 2,
               f"{cases} cases", "Add JSON lines with id, lesson_id, question and expect.")
    low = text.lower()
    report.add("follow-ups include a guard test and a monitoring change",
               "guard" in low and any(w in low for w in ("alert", "monitoring", "dashboard")), "",
               "List at least one guard test and one alert or monitoring change, each with an owner.")
    blob = "\n".join(p.read_text(errors="replace") for p in root.rglob("*.md")
                     if not any(x in {".venv", "venv", ".git", "node_modules"} for x in p.parts))
    named = [b for b in BUGS if b in blob]
    report.add("a written bug table names all five monitoring flags", len(named) == 5, f"{len(named)} of 5",
               "Record, for each flag, the checks that failed and the evidence.")


def check(path: Path, report: Report, python: str | None = None) -> None:
    anchor = find_file(path, "monitor_checks.py") or find_file(path, "run_profiles.py")
    root = anchor.parent if anchor else path
    checks, profiles = find_file(root, "monitor_checks.py"), find_file(root, "run_profiles.py")
    with workspace(root) as ws:
        if profiles is None:
            report.add("run_profiles.py exists", False, "not found", "Write the script from Part 2.")
        if checks is None:
            report.add("monitor_checks.py exists", False, "not found", "Write the checks from Part 6.")
        with LabServer() as server:
            if profiles is not None:
                run = run_python([profiles.name], ws, server, 300, python)
                seen = [p for p in PROFILES if re.search(rf"\b{p}\b", run.output)]
                report.add("run_profiles.py runs all four profiles", run.ok and len(seen) == 4 and "firing" in run.output.lower(),
                           run.tail() if not run.ok else f"{len(seen)} profiles",
                           "Simulate normal, drift, attack and mixed traffic and print the firing alerts.")
            clean_ok = False
            if checks is not None:
                run = run_python([checks.name], ws, server, 300, python)
                passes, fails = verdict_lines(run.output)
                clean_ok = run.ok and passes >= 8 and fails == 0
                report.add("monitor_checks.py: all eight checks pass on the healthy app", clean_ok,
                           f"{passes} PASS, {fails} FAIL" + ("" if run.ok else f", exit {run.returncode}"),
                           "Each check must pass when nothing is wrong. Fix the check, not the app.")
            left = simulated_left(server.db_path)
            report.add("simulated data is cleaned up afterwards", left == 0, f"{left} simulated requests left",
                       "Call DELETE /api/monitor/data when a script finishes.")
        if checks is not None and clean_ok:
            for bug in BUGS:
                with LabServer([bug]) as server:
                    run = run_python([checks.name], ws, server, 300, python)
                passes, fails = verdict_lines(run.output)
                bad = fails >= 1 or (run.returncode != 0 and passes + fails > 0)
                report.add(f"monitor_checks.py fails with {bug} on", bad and not run.timed_out,
                           f"{passes} PASS, {fails} FAIL",
                           "No check noticed this bug. Think about which property of the monitoring it breaks "
                           "and check that property against known traffic.")
        elif checks is not None:
            report.add("monitor_checks.py catches the five monitoring bugs", False, "skipped",
                       "Fix the healthy run first.")
    check_incident(report, root)
