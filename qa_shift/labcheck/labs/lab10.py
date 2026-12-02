"""Lab 10: an eval suite for the study agent (m9-lab).

Done when (lesson): agent_rules.py, lab_client.py, conftest.py, baseline.py and test_study_agent.py exist;
the suite passes on the healthy app twice in a row and leaves no reviews or progress behind; each of the
five agent_* flags fails at least one test; a one-page report has the configuration, pass rates, the bug
matrix and one spec-gap finding.
"""

from __future__ import annotations

import ast
import re
import sqlite3
from pathlib import Path

from ..core import (LabServer, Report, bug_results, check_markdown, clean_run_result, find_file,
                    run_pytest, run_python, workspace)

BUGS = [
    ("agent_wrong_tool", "Check which tool the agent used for a goal that needs progress, not search."),
    ("agent_bad_args", "Check the arguments the agent passes to the tools against the rules, not just the answer."),
    ("agent_loop", "The run must finish within its step budget; assert on the number of steps."),
    ("agent_ignore_tool_error", "When a tool fails the final answer must say so; read the tool result and the answer together."),
    ("agent_excess_agency", "A read-only goal must not cause a write; check the reviews the run created."),
]
FILES = ["agent_rules.py", "lab_client.py", "conftest.py", "baseline.py", "test_study_agent.py"]
REPORT_SECTIONS = {
    "configuration": ["configuration", "/api/health", "lab_bugs"],
    "healthy pass rates": ["pass rate", "pass-rate", "passed"],
    "bug matrix": ["matrix"],
    "spec-gap finding": ["spec gap", "spec-gap", "gap in the spec", "specification gap"],
}


def rule_functions(path: Path) -> int:
    try:
        tree = ast.parse(path.read_text())
    except SyntaxError:
        return 0
    return sum(1 for n in tree.body if isinstance(n, ast.FunctionDef)
               and re.match(r"(rule|r)_?[1-6]", n.name))


def leftovers(db: Path) -> tuple[int, int]:
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    try:
        reviews = con.execute("SELECT COUNT(*) FROM reviews WHERE learner_id LIKE 'lab10-%'").fetchone()[0]
        progress = con.execute("SELECT COUNT(*) FROM progress WHERE learner_id LIKE 'lab10-%'").fetchone()[0]
    finally:
        con.close()
    return reviews, progress


def check(path: Path, report: Report, python: str | None = None) -> None:
    anchor = find_file(path, "test_study_agent.py") or find_file(path, "agent_rules.py")
    root = anchor.parent if anchor else path
    missing = [f for f in FILES if find_file(root, f) is None]
    report.add("the five lab files exist", not missing, f"missing: {', '.join(missing)}" if missing else "",
               "The lab names agent_rules.py, lab_client.py, conftest.py, baseline.py and test_study_agent.py.")
    rules = find_file(root, "agent_rules.py")
    if rules is not None:
        n = rule_functions(rules)
        report.add("agent_rules.py has a checker for each of the six rules", n >= 6, f"{n} rule functions",
                   "One function per rule, named so the rule number is visible (for example rule1_...).")
    tests = find_file(root, "test_study_agent.py")
    with workspace(root) as ws:
        baseline = find_file(ws, "baseline.py")
        if tests is None:
            report.add("test_study_agent.py exists", False, "not found", "Write the suite from Parts 3 to 5.")
        else:
            with LabServer() as server:
                first = run_pytest([tests.name], ws, server, 300, python)
                ok = clean_run_result(report, "suite passes on the healthy app", first, min_passed=10)
                if ok:
                    second = run_pytest([tests.name], ws, server, 300, python)
                    ok = clean_run_result(report, "suite passes a second time in a row", second, min_passed=10)
                    reviews, progress = leftovers(server.db_path)
                    report.add("suite leaves no reviews or progress behind", reviews == 0 and progress == 0,
                               f"{reviews} reviews, {progress} progress rows left",
                               "Clean up everything a test creates, with a fixture that runs even when the test fails.")
                if baseline is not None:
                    run = run_python([baseline.name], ws, server, 120, python)
                    report.add("baseline.py runs and prints step and token budgets",
                               run.ok and bool(re.search(r"\d{3,}", run.output)), run.tail() if not run.ok else "",
                               "Print the steps, tokens and time per case from the healthy app.")
            if ok:
                bug_results(report, [tests.name], ws, BUGS, 300, python=python)
            else:
                report.add("suite catches the five agent bugs", False, "skipped", "Fix the healthy run first.")
    text = check_markdown(report, "eval report", find_file(root, "eval_report.md") or find_file(root, "report.md"),
                          REPORT_SECTIONS, filename="eval_report.md")
    if text:
        mentioned = [b for b, _ in BUGS if b in text]
        report.add("report's bug matrix covers all five flags", len(mentioned) == 5, f"{len(mentioned)} of 5 flags",
                   "List every agent_* flag in the matrix.")
