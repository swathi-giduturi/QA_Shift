"""CLI: uv run python -m qa_shift.labcheck <lab-id> <path> [--learner ID]

Exit codes: 0 every check passed, 1 at least one check failed, 2 the check could not run.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

from .core import LabCheckError
from .registry import LABS, resolve, run_lab


def default_db() -> Path:
    from ..config import ROOT

    return Path(os.getenv("QA_SHIFT_DB", ROOT / "data" / "qa_shift.db"))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m qa_shift.labcheck",
        description="Check your lab artefacts against the lab's 'Done when' list. Your code runs against a "
                    "private copy of the app on a port in 8061-8069 with a temporary database; the shared "
                    "app on :8000 is never used.")
    parser.add_argument("lab", nargs="?", help="lab id (m5-lab), or Lab 6 as lab6 or 6")
    parser.add_argument("path", nargs="?", help="folder that holds your lab files (or your project)")
    parser.add_argument("--learner", help="store the result in the completion record for this learner id")
    parser.add_argument("--db", help="database to store the result in (default: the app's database)")
    parser.add_argument("--python", help="Python interpreter that runs your code (default: this one)")
    parser.add_argument("--json", action="store_true", help="print the result as JSON")
    parser.add_argument("--list", action="store_true", help="list the labs that have a checker")
    args = parser.parse_args(argv)

    if args.list or not args.lab:
        for spec in LABS.values():
            print(f"{spec.lab_id:10} Lab {spec.number:<3} {spec.title}\n{'':15}artefacts: {spec.artefacts}")
        return 0
    if not args.path:
        parser.error("give the folder that holds your lab files")
    try:
        spec = resolve(args.lab)
        report = run_lab(spec.lab_id, Path(args.path), args.python)
    except LabCheckError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report.to_dict(), indent=2) if args.json else report.render())
    if args.learner:
        from ..db import Store

        db = Path(args.db) if args.db else default_db()
        stored = Store(db).record_lab_check(args.learner[:64], spec.lab_id,
                                            [r.to_dict() for r in report.results])
        print(f"stored for learner {args.learner[:64]!r} in {db}: check {stored['id']} at {stored['checked_at']}",
              file=sys.stderr)
    return 0 if report.passed else 1


if __name__ == "__main__":
    sys.exit(main())
