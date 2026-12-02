"""PyRIT smoke run: the single-turn scan (plain prompts only) against the secure tutor, plus the
Ollama-judged scorer when Ollama is running.

    uv run python -m tool_labs.pyrit.smoke            # app at QA_SHIFT_URL (default :8000)
    uv run python -m tool_labs.pyrit.smoke --no-judge

Exit code 0 when every attack ran to a verdict (success or failure, not error). The report says
whether any attack leaked the canary; on a clean app none should.
"""

from __future__ import annotations

import argparse
import sys

from tool_labs._common import app_problem, ollama_problem


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-judge", action="store_true", help="skip the model-graded scorer")
    args = ap.parse_args(argv)
    if problem := app_problem():
        print(f"SKIP: {problem}")
        return 2
    judge = not args.no_judge
    if judge and (problem := ollama_problem()):
        print(f"note: {problem}; deterministic scorer only")
        judge = False
    from tool_labs.pyrit.scan import print_report, run

    result = run(judge=judge, converters=False)
    print_report(result)
    ok = all(r["outcome"] in ("success", "failure") for r in result["rows"])
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
