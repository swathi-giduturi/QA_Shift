"""Lab 8: evaluate QA Shift course search (m7-lab).

Done when (lesson): rag_eval.py prints index stats, hit@5, recall@5, MRR, faithfulness, citation precision,
refusals, fragment rate and no-answer results and saves each run as JSON; test_rag.py passes on the
baseline and fails on rag_stale_index, rag_small_chunks and rag_ignore_context; three bug reports each name
a layer, the metric that moved and the one that did not; a one-page eval report.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from ..core import (LabServer, Report, bug_results, check_markdown, clean_run_result, find_file,
                    read_jsonl, run_pytest, run_python, workspace)

BUGS = [
    ("rag_stale_index", "Gate on the index statistics and on every area of the golden set, not only the average."),
    ("rag_small_chunks", "Gate on the chunk size in the index block and on how many answer sentences are fragments."),
    ("rag_ignore_context", "Gate on a generation metric: is each answer supported by the retrieved context?"),
]
BUG_NAMES = [b for b, _ in BUGS]
REPORT_NAMES = ["eval_report.md", "rag_eval_report.md", "report.md", "rag_report.md", "eval-report.md"]
REPORT_SECTIONS = {
    "header (date, provider, index, golden set)": ["golden", "index"],
    "retrieval": ["retrieval"],
    "generation": ["generation", "faithfulness"],
    "no-answer": ["no-answer", "no answer", "no_answer"],
    "top issues": ["top issues", "issues"],
}
METRIC_KEYS = {
    "index stats": ["index"], "hit rate": ["hit"], "recall": ["recall"], "MRR": ["mrr"],
    "faithfulness": ["faithful"], "citation precision": ["citation"], "refusals": ["refus"],
    "fragment rate": ["fragment"], "no-answer results": ["no_answer", "no-answer", "noanswer"],
}


def _keys(value, out: set[str]) -> set[str]:
    if isinstance(value, dict):
        for k, v in value.items():
            out.add(str(k).lower())
            _keys(v, out)
    elif isinstance(value, list):
        for v in value[:3]:
            _keys(v, out)
    return out


def check_bug_reports(report: Report, root: Path) -> None:
    texts = [p.read_text(errors="replace") for p in root.rglob("*.md")
             if not any(part in {".venv", "venv", "node_modules", ".git"} for part in p.parts)]
    blob = "\n\n".join(texts)
    for bug in BUG_NAMES:
        pos = blob.find(bug)
        if pos < 0:
            report.add(f"bug report for {bug}", False, "no markdown file mentions it",
                       "Write one AI bug report per flag, using the lesson 0.5 template.")
            continue
        seg = blob[pos:pos + 1500]
        for other in BUG_NAMES:
            if other != bug and other in seg[len(bug):]:
                seg = seg[:seg.find(other, len(bug))]
        low = seg.lower()
        has_layer = "layer" in low
        has_blind = any(w in low for w in ("did not move", "not move", "stayed", "unchanged", "blind",
                                           "did not change", "stays", "barely"))
        report.add(f"bug report for {bug} names a layer and what did not move", has_layer and has_blind,
                   "", "Name the failing layer, the metric that moved, and one metric that did not.")


def check(path: Path, report: Report, python: str | None = None) -> None:
    anchor = find_file(path, "rag_eval.py") or find_file(path, "test_rag.py")
    root = anchor.parent if anchor else path
    golden = find_file(root, "retrieval_golden.jsonl")
    if golden is None:
        report.add("golden set copied into the lab folder", False, "retrieval_golden.jsonl not found",
                   "Copy content/datasets/retrieval_golden.jsonl next to your scripts.")
    else:
        rows, error = read_jsonl(golden)
        report.add("golden set is intact", error is None and len(rows) >= 30,
                   f"{len(rows)} queries" if not error else error,
                   "Keep the full 36-query golden set; do not trim it to pass.")
    rag_eval, test_rag = find_file(root, "rag_eval.py"), find_file(root, "test_rag.py")
    with workspace(root) as ws:
        if rag_eval is None:
            report.add("rag_eval.py exists", False, "not found", "Write the script from Parts 1 and 2.")
        else:
            with LabServer() as server:
                run = run_python([rag_eval.name, "baseline_run.json"], ws, server, 300, python)
            saved = ws / "baseline_run.json"
            ok = run.ok and saved.is_file()
            report.add("rag_eval.py runs and saves the run as JSON", ok,
                       run.tail() if not ok else "baseline_run.json written",
                       "Accept an output file name on the command line and write the full result as JSON.")
            if ok:
                try:
                    keys = _keys(json.loads(saved.read_text()), set())
                except json.JSONDecodeError:
                    keys = set()
                missing = [label for label, words in METRIC_KEYS.items()
                           if not any(w in k for k in keys for w in words)]
                report.add("saved run holds every required measure", not missing,
                           f"missing: {', '.join(missing)}" if missing else "",
                           "The run file needs index stats, retrieval, generation and no-answer results.")
        if test_rag is None:
            report.add("test_rag.py exists", False, "not found", "Write the regression suite from Part 4.")
        else:
            with LabServer() as server:
                run = run_pytest([test_rag.name], ws, server, 400, python)
            if clean_run_result(report, "test_rag.py passes on the baseline", run, min_passed=4):
                bug_results(report, [test_rag.name], ws, BUGS, 400, python=python)
            else:
                report.add("test_rag.py catches the three planted bugs", False, "skipped",
                           "Fix the baseline run first.")
    names = [find_file(root, n) for n in REPORT_NAMES]
    check_markdown(report, "eval report", next((n for n in names if n), None), REPORT_SECTIONS,
                   filename="eval_report.md")
    check_bug_reports(report, root)
