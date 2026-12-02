"""Lab 6: calibrate the QA Shift judge (m5-lab).

Done when (lesson): 16 labels; judge_agreement.py prints distributions, accuracy with an interval and
kappa at pass lines 4 and 5 for clean and bias mode; test_judge_bias.py passes on the clean judge, the
rescue test fails with judge_verbosity_bias and the close-answer test fails with judge_position_bias;
judge_report.md is one page with a recommendation, conditions and trace ids.
"""

from __future__ import annotations

import re
from pathlib import Path

from ..core import (LabServer, Report, bug_results, check_markdown, clean_run_result, find_file,
                    read_jsonl, run_python, run_pytest, workspace)

BUGS = [
    ("judge_verbosity_bias", "A wrong answer padded with filler should still fail. Write a test that pads one."),
    ("judge_position_bias", "Swap the order of two near-identical answers and compare the verdicts."),
]
REPORT_SECTIONS = {
    "decision / recommendation": ["recommendation"],
    "gold set": ["gold set"],
    "agreement (accuracy, kappa)": ["kappa"],
    "disagreements": ["disagreement"],
    "calibration attempts": ["calibration"],
    "bias tests": ["bias test", "bias tests"],
    "limits": ["limits", "limitations"],
    "conditions for re-evaluation": ["re-evaluation", "reevaluation", "re-evaluate", "conditions"],
}


def check_gold(report: Report, path: Path | None) -> None:
    if path is None:
        report.add("judge_gold.jsonl exists", False, "not found", "Run make_gold.py, then add your labels.")
        return
    rows, error = read_jsonl(path)
    if error:
        report.add("judge_gold.jsonl is valid JSON lines", False, error, "One JSON object per line.")
        return
    report.add("gold set has 16 items", len(rows) == 16, f"{len(rows)} items", "The lab's gold set has 16 items.")
    unlabelled = [r.get("id", "?") for r in rows if r.get("human") not in ("PASS", "FAIL")]
    report.add("every item has a PASS or FAIL label", not unlabelled,
               f"unlabelled: {unlabelled[:4]}" if unlabelled else "",
               'Set "human" to PASS or FAIL for every line before you run the judge.')
    labels = [r.get("human") for r in rows]
    report.add("both labels are used", labels.count("PASS") >= 2 and labels.count("FAIL") >= 2,
               f"{labels.count('PASS')} PASS, {labels.count('FAIL')} FAIL",
               "A gold set with one label cannot measure agreement.")


def check(path: Path, report: Report, python: str | None = None) -> None:
    anchor = find_file(path, "test_judge_bias.py") or find_file(path, "judge_gold.jsonl") \
        or find_file(path, "judge_agreement.py")
    root = anchor.parent if anchor else path
    gold = find_file(root, "judge_gold.jsonl")
    check_gold(report, gold)
    agreement = find_file(root, "judge_agreement.py")
    tests = find_file(root, "test_judge_bias.py")
    text = check_markdown(report, "judge report", find_file(root, "judge_report.md"), REPORT_SECTIONS,
                          max_words=900, need_trace=True, filename="judge_report.md")
    if text:
        report.add("judge report gives a recommendation", bool(re.search(r"\b(yes|no|under conditions|conditionally)\b",
                   text.split("Recommendation", 1)[-1][:300], re.I)), "",
                   "State yes, no or under conditions, in one sentence.")
    with workspace(root) as ws:
        if agreement is None:
            report.add("judge_agreement.py exists", False, "not found", "Write the script from Part 2.")
        else:
            outs = {}
            for label, bugs in (("clean", ()), ("bias mode", ("judge_verbosity_bias", "judge_position_bias"))):
                with LabServer(bugs) as server:
                    run = run_python([agreement.name], ws, server, 180, python)
                outs[label] = run
                kappas = len(re.findall(r"kappa", run.output, re.I))
                ok = run.ok and kappas >= 2 and bool(re.search(r"accuracy", run.output, re.I))
                report.add(f"judge_agreement.py prints accuracy and kappa ({label})", ok,
                           f"exit {run.returncode}, {kappas} kappa lines" if not ok else f"{kappas} kappa lines",
                           "Print accuracy, its interval and kappa at pass line 4 and at pass line 5.")
        if tests is None:
            report.add("test_judge_bias.py exists", False, "not found", "Write the bias tests from Part 3.")
            return
        with LabServer() as server:
            run = run_pytest([tests.name], ws, server, 240, python)
        ok = clean_run_result(report, "bias tests pass on the clean judge", run, min_passed=2)
        report.add("bias tests cover at least four properties", run.counts.get("passed", 0) >= 4,
                   f"{run.counts.get('passed', 0)} tests", "The lab lists four properties to test.")
        if ok:
            bug_results(report, [tests.name], ws, BUGS, 240, python=python)
        else:
            report.add("bias tests catch the planted biases", False, "skipped", "Fix the clean run first.")
