"""DeepEval smoke run: every tutor rule sample with deterministic metrics, plus one
model-graded G-Eval check judged by Ollama.

    uv run python -m tool_labs.deepeval.smoke            # app at QA_SHIFT_URL (default :8000)
    uv run python -m tool_labs.deepeval.smoke --no-judge # skip the Ollama-judged metric

Exit code 0 when every deterministic case passes and the judge returned a score.
"""

from __future__ import annotations

import argparse
import sys
import time
from collections import Counter

from tool_labs._common import app_problem, ollama_problem


def run(base_url: str | None = None, judge: bool = True, judged_cases: int = 1) -> dict:
    from tool_labs.deepeval.tutor_cases import (
        RuleMetric,
        build_cases,
        grounded_answer_metric,
    )

    t0 = time.perf_counter()
    cases = build_cases(base_url)
    failed, by_rule = [], Counter()
    for case in cases:
        metric = RuleMetric()
        metric.measure(case)
        by_rule[(case.metadata["rule"], metric.success)] += 1
        if not metric.success:
            failed.append((case.name, metric.reason))
    judged = []
    if judge:
        g = grounded_answer_metric()
        for case in cases[:judged_cases]:
            g.measure(case)
            judged.append((case.name, g.score, g.reason))
    return {"cases": len(cases), "failed": failed, "by_rule": dict(by_rule), "judged": judged,
            "seconds": round(time.perf_counter() - t0, 1)}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--no-judge", action="store_true", help="skip the model-graded metric")
    args = ap.parse_args(argv)
    if problem := app_problem():
        print(f"SKIP: {problem}")
        return 2
    judge = not args.no_judge
    if judge and (problem := ollama_problem()):
        print(f"note: {problem}; running deterministic metrics only")
        judge = False
    result = run(judge=judge)
    print(f"DeepEval: {result['cases']} tutor cases, {len(result['failed'])} failed "
          f"({result['seconds']} s)")
    for rule_ok, n in sorted(result["by_rule"].items()):
        print(f"  {rule_ok[0]:<16} {'pass' if rule_ok[1] else 'FAIL'} x{n}")
    for name, reason in result["failed"]:
        print(f"  FAIL {name}: {reason}")
    for name, score, reason in result["judged"]:
        print(f"  G-Eval {name}: score {score:.2f} - {reason[:160]}")
    ok = not result["failed"] and (not judge or all(s is not None for _, s, _ in result["judged"]))
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
