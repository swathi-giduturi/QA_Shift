# tests/test_tutor_eval.py
import json
import os
from pathlib import Path

import pytest

from evals.tutor_eval import load_jsonl, run_sample, summarise, wilson

pytestmark = [pytest.mark.live, pytest.mark.llm, pytest.mark.eval]

DATA = Path(__file__).parent / "data" / "tutor_eval.jsonl"
RUNS = int(os.environ.get("EVAL_RUNS", "5"))
SAMPLE_FLOOR = 0.50          # a sample must not be confidently below this
OVERALL_THRESHOLD = 0.80     # the pooled rate must not be confidently below this
STRICT = os.environ.get("EVAL_STRICT") == "1"   # also fail on "unsure"


def test_tutor_quality(http, base_url):
    samples = load_jsonl(DATA)
    results = [run_sample(http, base_url, s, RUNS) for s in samples]
    rows = summarise(results, SAMPLE_FLOOR)

    out = Path("reports")
    out.mkdir(exist_ok=True)
    (out / "tutor_eval_samples.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in rows))

    passes = sum(r.passes for r in results)
    total = sum(r.runs for r in results)
    low, high = wilson(passes, total)
    overall = passes / total

    for r in rows:
        first = r["failures"][0] if r["failures"] else {}
        print(f"{r['id']:20} {r['passes']}/{r['runs']}  CI {r['ci_low']:.2f}-{r['ci_high']:.2f}  "
              f"{r['verdict']:6} {first.get('reasons', '')} trace={first.get('trace_id')}")
    print(f"overall {passes}/{total} = {overall:.0%}  CI {low:.2f}-{high:.2f}")

    bad = [r["id"] for r in rows if r["verdict"] == "fail" or (STRICT and r["verdict"] == "unsure")]
    assert not bad, f"samples confidently below {SAMPLE_FLOOR:.0%}: {bad}"
    assert high >= OVERALL_THRESHOLD, (
        f"overall {overall:.0%} (CI {low:.2f}-{high:.2f}) is confidently below {OVERALL_THRESHOLD:.0%}")
    if STRICT:
        assert low >= OVERALL_THRESHOLD, f"overall lower bound {low:.2f} below {OVERALL_THRESHOLD:.0%}"
