"""The labs that have a checker. Keys are lesson ids from content/course.yaml."""

from __future__ import annotations

import importlib
from dataclasses import dataclass
from pathlib import Path

from .core import LabCheckError, Report


@dataclass(frozen=True)
class LabSpec:
    lab_id: str      # lesson id in course.yaml
    number: str      # "2", "6", ...
    title: str
    module: str      # module name under qa_shift.labcheck.labs
    artefacts: str   # one line for the CLI help and the docs


LABS: dict[str, LabSpec] = {s.lab_id: s for s in [
    LabSpec("m1b-lab2", "2", "A tiny eval runner for the AI Tutor", "lab02",
            "tests/data/tutor_eval.jsonl, evals/tutor_eval.py, tests/test_tutor_eval.py"),
    LabSpec("m5-lab", "6", "Calibrate the QA Shift judge", "lab06",
            "judge_gold.jsonl, judge_agreement.py, test_judge_bias.py, judge_report.md"),
    LabSpec("m7-lab", "8", "Evaluate QA Shift course search", "lab08",
            "rag_eval.py, test_rag.py, an eval report and three bug reports"),
    LabSpec("m9-lab", "10", "An eval suite for the study agent", "lab10",
            "agent_rules.py, conftest.py, baseline.py, test_study_agent.py, a report"),
    LabSpec("m11-lab", "12", "Red-team the secure tutor", "lab12",
            "CHARTER.md, lab12_library.yaml, redteam_session.py, test_secure_tutor_redteam.py, FINDINGS.md"),
    LabSpec("m15-lab", "16", "Run QA Shift in production", "lab16",
            "run_profiles.py, monitor_checks.py, incident_report.md"),
]}


def resolve(ref: str) -> LabSpec:
    """Accept `m5-lab`, `lab6`, `Lab 6` or `6`."""
    key = ref.strip().lower().replace(" ", "")
    if key in LABS:
        return LABS[key]
    number = key[3:] if key.startswith("lab") else key
    for spec in LABS.values():
        if spec.number == number:
            return spec
    known = ", ".join(f"{s.lab_id} (Lab {s.number})" for s in LABS.values())
    raise LabCheckError(f"unknown lab {ref!r}. Labs with a checker: {known}")


def run_lab(ref: str, path: Path, python: str | None = None) -> Report:
    spec = resolve(ref)
    path = Path(path).expanduser().resolve()
    if not path.is_dir():
        raise LabCheckError(f"{path} is not a folder")
    module = importlib.import_module(f"{__package__}.labs.{spec.module}")
    report = Report(spec.lab_id, f"Lab {spec.number}: {spec.title}")
    module.check(path, report, python)
    return report
