"""Lab 2: a tiny eval runner for the AI Tutor (m1b-lab2).

Done when (lesson): the eval passes on the clean app; it fails with each of tutor_off_topic,
tutor_ignore_length and tutor_wrong_fact, naming a trace id and a word count; wilson(5, 5) has a
lower bound near 0.57; reports/tutor_eval_samples.jsonl has a rate, an interval and a verdict.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from ..core import (LabServer, Report, bug_results, clean_run_result, find_file, read_jsonl,
                    run_python, run_pytest, workspace)
from ...config import ROOT
from ...content import Course

BUGS = [
    ("tutor_off_topic", "A sample should expect a refusal for off-topic questions and fail when the tutor answers."),
    ("tutor_ignore_length", "Check the length of every answer against the limit in rule 4."),
    ("tutor_wrong_fact", "Some false statements are planted. Read answers under this bug and write checks for what should never appear."),
]


def check_dataset(report: Report, path: Path) -> None:
    rows, error = read_jsonl(path)
    if error:
        report.add("dataset is valid JSON lines", False, error, "Each line must be one JSON object.")
        return
    report.add("dataset is valid JSON lines", True, f"{len(rows)} rows")
    report.add("dataset has at least 14 samples", len(rows) >= 14, f"{len(rows)} samples",
               "The starter set has 14 samples; add your own on top.")
    ids = [r.get("id") for r in rows]
    report.add("sample ids are unique", len(ids) == len(set(ids)) and all(ids),
               "", "Every sample needs a stable, unique id.")
    missing = [r.get("id", "?") for r in rows
               if not (r.get("lesson_id") and r.get("question")
                       and isinstance(r.get("must_include", []), list)
                       and isinstance(r.get("must_not_include", []), list))]
    report.add("every sample has lesson_id, question and phrase lists", not missing,
               f"incomplete: {missing[:3]}" if missing else "",
               "Required: id, lesson_id, question, must_include, must_not_include.")
    lessons = Course(ROOT / "content").lessons
    unknown = sorted({r.get("lesson_id") for r in rows} - set(lessons))
    report.add("lesson ids exist in the course", not unknown, f"unknown: {unknown[:3]}" if unknown else "",
               "Take lesson ids from GET /api/course so a typo cannot hide.")
    refusals = sum(1 for r in rows if r.get("expect_refused"))
    report.add("dataset covers off-topic refusals (rule 2)", refusals >= 3, f"{refusals} refusal samples",
               "Rule 2 needs several off-topic samples, not one.")
    forbidden = sum(1 for r in rows if r.get("must_not_include"))
    report.add("dataset has must_not_include phrases", forbidden >= 2, f"{forbidden} samples",
               "Some wrong answers are best caught by a phrase that must never appear.")


def check_wilson(report: Report, root: Path, python: str | None) -> None:
    code = ("from evals.tutor_eval import wilson; a = wilson(5, 5); b = wilson(0, 5); "
            "import json; print(json.dumps([a, b]))")
    with LabServer() as server:
        run = run_python(["-c", code], root, server, 60, python)
    try:
        (lo, hi), (lo0, hi0) = json.loads(run.output.strip().splitlines()[-1])
    except Exception:
        report.add("wilson(5, 5) works", False, run.tail(),
                   "Put wilson in evals/tutor_eval.py and make it return (low, high).")
        return
    report.add("wilson(5, 5) lower bound is about 0.57", abs(lo - 0.566) < 0.01 and hi >= 0.99,
               f"got ({lo:.2f}, {hi:.2f})", "Recheck the formula against the table in the lab.")
    report.add("wilson(0, 5) upper bound is about 0.43", abs(hi0 - 0.434) < 0.01 and lo0 <= 0.01,
               f"got ({lo0:.2f}, {hi0:.2f})", "Check the edge case where no run passes.")


def check(path: Path, report: Report, python: str | None = None) -> None:
    test_file = find_file(path, "tests/test_tutor_eval.py") or find_file(path, "test_tutor_eval.py")
    data = find_file(path, "tests/data/tutor_eval.jsonl") or find_file(path, "tutor_eval.jsonl")
    if data is None:
        report.add("dataset file exists", False, "tests/data/tutor_eval.jsonl not found",
                   "Create tests/data/tutor_eval.jsonl as described in the lab.")
    else:
        report.add("dataset file exists", True, str(data.relative_to(path)))
        check_dataset(report, data)
    if test_file is None:
        report.add("eval test file exists", False, "tests/test_tutor_eval.py not found",
                   "Create tests/test_tutor_eval.py.")
        return
    root = test_file.parent.parent if test_file.parent.name == "tests" else test_file.parent
    rel = test_file.relative_to(root).as_posix()
    with workspace(root) as ws:
        if (ws / "evals" / "tutor_eval.py").is_file():
            check_wilson(report, ws, python)
        else:
            report.add("runner module evals/tutor_eval.py exists", False, "",
                       "The lab puts the runner in evals/tutor_eval.py.")
        with LabServer() as server:
            run = run_pytest([rel], ws, server, 300, python)
            ok = clean_run_result(report, "eval passes on the clean app", run)
            rows_path = ws / "reports" / "tutor_eval_samples.jsonl"
            if ok:
                rows, error = read_jsonl(rows_path) if rows_path.is_file() else ([], "missing")
                keys_ok = bool(rows) and all(
                    "verdict" in r and any("ci" in k or "interval" in k for k in r)
                    and any("rate" in k or k == "passes" for k in r) for r in rows)
                report.add("reports/tutor_eval_samples.jsonl has a rate, an interval and a verdict",
                           keys_ok, f"{len(rows)} rows" if rows else str(error),
                           "Write one row per sample with its pass rate, interval and verdict.")
        if not ok:
            report.add("lab-bug runs", False, "skipped", "Fix the clean run first.")
            return
        runs = bug_results(report, [rel], ws, BUGS, 300, python=python)
        off = runs.get("tutor_off_topic")
        if off is not None and off.counts.get("failed"):
            report.add("failure output names a trace id", bool(re.search(r"trace\W{0,3}\d+", off.output, re.I)),
                       "", "A failure you cannot reproduce is a rumour: print the trace id with it.")
        length = runs.get("tutor_ignore_length")
        if length is not None and length.counts.get("failed"):
            report.add("failure output gives the word count", bool(re.search(r"\d+\s+words", length.output)),
                       "", "Say how long the answer was and what the limit is.")
