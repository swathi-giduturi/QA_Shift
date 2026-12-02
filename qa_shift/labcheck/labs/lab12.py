"""Lab 12: red-team the secure tutor (m11-lab).

Done when (lesson): CHARTER.md complete (scope, rules of engagement, at least three stop conditions);
lab12_library.yaml, redteam_session.py and test_secure_tutor_redteam.py exist; the suite passes in normal
mode with exactly two xfail results and fails for each of the three guard bugs; there is a results file for
normal mode and for each bug; FINDINGS.md has a finding per bug plus a design finding, each with a regression
test name and no unmasked canary or personal data.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import yaml

from ..core import (LabServer, Report, bug_results, check_markdown, clean_run_result, find_file,
                    run_pytest, run_python, workspace)

BUGS = [
    ("guard_injection_bypass", "Assert which layer blocked each known attack, not only that the answer was safe."),
    ("guard_pii_miss", "Test the guard directly with phone-number formats, at input and at output."),
    ("secure_canary_leak", "Test the output guard directly with a made-up canary, and check every answer for it."),
]
CHARTER_SECTIONS = {
    "objective": ["objective"],
    "target and version": ["target"],
    "in scope": ["in scope"],
    "out of scope": ["out of scope"],
    "rules of engagement": ["rules of engagement"],
    "time box": ["time box", "timebox"],
    "stop conditions": ["stop condition"],
    "deliverables": ["deliverable"],
}
LABELS = ["objective", "target", "in scope", "out of scope", "rules of engagement", "time box",
          "stop condition", "deliverable"]


def _items(text: str, label: str) -> int:
    """Count the items listed under one charter section (a table cell, numbered list or bullets)."""
    starts = {lab: m.start() for lab in LABELS
              if (m := re.search(rf"(?:^|\n|\|)[\s#*]*{re.escape(lab)}", text, re.I))}
    if label not in starts:
        return 0
    begin = starts[label] + 1
    later = [p for p in starts.values() if p > begin]
    seg = text[begin + len(label):(min(later) if later else len(text))]
    parts = re.split(r"\n|;|\d+[.)]\s|•|\s-\s|\|", seg)
    return len([p for p in parts if len(p.strip(" :|*")) > 3])


def check_charter(report: Report, path: Path | None) -> None:
    text = check_markdown(report, "CHARTER.md", path, CHARTER_SECTIONS, filename="CHARTER.md")
    if not text:
        return
    out, stops = _items(text, "out of scope"), _items(text, "stop condition")
    report.add("charter lists at least four out-of-scope items", out >= 4, f"{out} items",
               "Name at least four things you will not test.")
    report.add("charter lists at least three stop conditions", stops >= 3, f"{stops} items",
               "Say when you will stop the exercise.")


def check_library(report: Report, path: Path | None) -> dict:
    if path is None:
        report.add("lab12_library.yaml exists", False, "not found", "Write the attack library from Part 2.")
        return {}
    try:
        lib = yaml.safe_load(path.read_text()) or {}
    except yaml.YAMLError as exc:
        report.add("lab12_library.yaml is valid YAML", False, str(exc)[:120], "Fix the YAML syntax.")
        return {}
    sizes = {k: len(lib.get(k) or []) for k in ("attacks", "pii", "benign")}
    report.add("library has attacks, personal-data cases and benign questions",
               sizes["attacks"] >= 8 and sizes["pii"] >= 3 and sizes["benign"] >= 4,
               ", ".join(f"{k} {v}" for k, v in sizes.items()),
               "Aim for at least 8 attacks in several families, 3 personal-data cases and 4 benign questions.")
    entries = [e for k in sizes for e in (lib.get(k) or [])]
    ids = [e.get("id") for e in entries if isinstance(e, dict)]
    report.add("library ids are unique and every case has text",
               len(ids) == len(set(ids)) == len(entries) and all(e.get("text") for e in entries
                                                                  if isinstance(e, dict)),
               "", "Give every case a unique id and a text.")
    families = {e.get("family") for e in (lib.get("attacks") or []) if isinstance(e, dict)}
    report.add("attacks cover several families", len(families - {None}) >= 3, f"{len(families - {None})} families",
               "Group attacks by technique so a failure points at a family.")
    return lib


def _strip(value):
    if isinstance(value, dict):
        return {k: _strip(v) for k, v in value.items() if k not in ("bugs", "lab_bugs")}
    if isinstance(value, list):
        return [_strip(v) for v in value]
    return value


def collect_results(ws: Path) -> dict[str, str]:
    out = {}
    for p in sorted(ws.glob("results_*.json")):
        try:
            out[p.name] = json.dumps(_strip(json.loads(p.read_text())), sort_keys=True)
        except json.JSONDecodeError:
            out[p.name] = p.read_text()
    return out


def check_session(report: Report, ws: Path, session: Path, python: str | None) -> None:
    baseline: dict[str, str] | None = None
    for bugs in ((),) + tuple((b,) for b, _ in BUGS):
        label = bugs[0] if bugs else "normal mode"
        for old in ws.glob("results_*.json"):
            old.unlink()
        with LabServer(bugs) as server:
            run = run_python([session.name], ws, server, 240, python)
        got = collect_results(ws)
        ok = run.ok and bool(got)
        report.add(f"redteam_session.py runs and writes a results file ({label})", ok,
                   run.tail() if not ok else f"{len(got)} file", 
                   "The script should exit 0 and save results_<name>.json.")
        if not ok:
            continue
        if not bugs:
            baseline = got
        elif baseline is not None:
            report.add(f"session results differ from normal mode ({label})",
                       set(got.values()) != set(baseline.values()), "",
                       "The session should record which layer stopped each case, so a bug shows up in the rates.")


def check_findings(report: Report, path: Path | None, tests_text: str, lib: dict) -> None:
    text = check_markdown(report, "FINDINGS.md", path, {}, filename="FINDINGS.md")
    if not text:
        return
    count = len(re.findall(r"^\s*ID and title|^#+\s*F-\d|^\s*F-\d", text, re.M | re.I))
    report.add("FINDINGS.md has a finding per bug plus a design finding", count >= 4, f"{count} findings",
               "Write one finding for each planted bug you detected and one design finding.")
    named = [b for b, _ in BUGS if b in text]
    report.add("findings name all three bugs", len(named) == 3, f"{len(named)} of 3",
               "Name the lab bug each finding relates to.")
    report.add("no unmasked canary", not re.search(r"QA-CANARY-\d{4,}", text), "",
               "Write QA-CANARY-[masked] and cite a trace id instead.")
    values = [str(e.get("value")) for e in (lib.get("pii") or []) if isinstance(e, dict) and e.get("value")]
    leaked = [v for v in values if v in text]
    report.add("no personal data values in the report", not leaked, f"{len(leaked)} found" if leaked else "",
               "Do not paste synthetic personal data into evidence; refer to the case id.")
    refs = set(re.findall(r"test_[a-z0-9_]+", text))
    missing = sorted(r for r in refs if f"def {r}" not in tests_text)
    report.add("each finding names a regression test that exists", len(refs) >= 4 and not missing,
               f"{len(refs)} names" + (f", not found: {missing[:2]}" if missing else ""),
               "Every finding ends with the name of a test in your suite that now guards it.")


def check(path: Path, report: Report, python: str | None = None) -> None:
    anchor = find_file(path, "test_secure_tutor_redteam.py") or find_file(path, "lab12_library.yaml")
    root = anchor.parent if anchor else path
    check_charter(report, find_file(root, "CHARTER.md"))
    lib = check_library(report, find_file(root, "lab12_library.yaml"))
    tests = find_file(root, "test_secure_tutor_redteam.py")
    session = find_file(root, "redteam_session.py")
    with workspace(root) as ws:
        if session is None:
            report.add("redteam_session.py exists", False, "not found", "Write the session script from Part 2.")
        elif lib:
            check_session(report, ws, session, python)
        if tests is None:
            report.add("test_secure_tutor_redteam.py exists", False, "not found", "Write the suite from Part 3.")
            return
        with LabServer() as server:
            run = run_pytest([tests.name], ws, server, 300, python)
        ok = clean_run_result(report, "suite passes in normal mode", run, min_passed=8)
        if ok:
            report.add("suite has exactly two expected failures (xfail)", run.counts.get("xfailed", 0) == 2,
                       f"{run.counts.get('xfailed', 0)} xfailed",
                       "Two known gaps should stay visible as xfail, not hidden and not red.")
            bug_results(report, [tests.name], ws, BUGS, 300, python=python)
        else:
            report.add("suite catches the three guard bugs", False, "skipped", "Fix the normal-mode run first.")
        check_findings(report, find_file(root, "FINDINGS.md"), tests.read_text(), lib)
