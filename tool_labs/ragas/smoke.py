"""RAGAS smoke run: retrieval metrics on every golden sample, faithfulness on one.

    uv run python -m tool_labs.ragas.smoke            # app at QA_SHIFT_URL (default :8000)
    uv run python -m tool_labs.ragas.smoke --no-judge # retrieval metrics only

Exit code 0 when every metric returned a number in [0, 1].
"""

from __future__ import annotations

import argparse
import asyncio
import math
import sys

from tool_labs._common import app_problem, ollama_problem


def run(base_url: str | None = None, judge: bool = True, limit: int | None = None) -> dict:
    from tool_labs.ragas.rag_eval import evaluate

    return asyncio.run(evaluate(base_url, limit=limit, faithfulness=1 if judge else 0))


def in_range(value) -> bool:
    return value is not None and not math.isnan(value) and 0.0 <= value <= 1.0


def main(argv: list[str] | None = None) -> int:
    from tool_labs.ragas.rag_eval import print_report

    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-judge", action="store_true", help="skip the model-graded metric")
    args = ap.parse_args(argv)
    if problem := app_problem():
        print(f"SKIP: {problem}")
        return 2
    judge = not args.no_judge
    if judge and (problem := ollama_problem()):
        print(f"note: {problem}; retrieval metrics only")
        judge = False
    result = run(judge=judge)
    print_report(result)
    ok = in_range(result["context_precision"]) and in_range(result["context_recall"])
    if judge:
        ok = ok and in_range(result["faithfulness"])
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
