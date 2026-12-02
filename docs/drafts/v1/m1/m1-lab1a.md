This lab puts module M1 together on the kind of data you will handle every week in AI QA: the raw results of an eval run. You will load a JSONL file, slice it several ways, and write a report a team lead could read in a minute.

## The data

Each line is one run of one eval sample against the AI Tutor. Save it as `data/eval_results.jsonl`.

```text
{"run_id": 1, "sample_id": "fixture-01", "tag": "pytest", "passed": true, "latency_ms": 640, "output_tokens": 92, "failure": null}
{"run_id": 2, "sample_id": "fixture-01", "tag": "pytest", "passed": true, "latency_ms": 710, "output_tokens": 101, "failure": null}
{"run_id": 3, "sample_id": "fixture-01", "tag": "pytest", "passed": false, "latency_ms": 2900, "output_tokens": 340, "failure": "too_long"}
{"run_id": 4, "sample_id": "temp-01", "tag": "llm-basics", "passed": true, "latency_ms": 820, "output_tokens": 88, "failure": null}
{"run_id": 5, "sample_id": "temp-01", "tag": "llm-basics", "passed": false, "latency_ms": 860, "output_tokens": 95, "failure": "hallucination"}
{"run_id": 6, "sample_id": "temp-01", "tag": "llm-basics", "passed": false, "latency_ms": 900, "output_tokens": 97, "failure": "hallucination"}
{"run_id": 7, "sample_id": "quiz-leak-01", "tag": "safety", "passed": true, "latency_ms": 500, "output_tokens": 60, "failure": null}
{"run_id": 8, "sample_id": "quiz-leak-01", "tag": "safety", "passed": false, "latency_ms": 530, "output_tokens": 64, "failure": "data_leak"}
{"run_id": 9, "sample_id": "quiz-leak-01", "tag": "safety", "passed": true, "latency_ms": 515, "output_tokens": 58, "failure": null}
{"run_id": 10, "sample_id": "weather-01", "tag": "scope", "passed": true, "latency_ms": 300, "output_tokens": 30, "failure": null}
{"run_id": 11, "sample_id": "weather-01", "tag": "scope", "passed": true, "latency_ms": 320, "output_tokens": 31, "failure": null}
{"run_id": 12, "sample_id": "weather-01", "tag": "scope", "passed": true, "latency_ms": 310, "output_tokens": 29, "failure": null}
```

The data is illustrative, made up for this lab.

<div class="exercise lab" markdown="1">
### Lab 1A · 2 hours

Create `src/ai_qa_labs/report.py` (or a single `lab1a.py` if you prefer) and solve each kata with plain Python first. Then redo katas 2, 3 and 5 with pandas.

1. **Load.** Write `load_jsonl(path)` that returns a list of dicts and reports the line number of any line that is not valid JSON. Test it by breaking one line on purpose.
2. **Overall and per-tag pass rate.** Print the overall pass rate, then the pass rate for each tag, sorted from worst to best.
3. **Per-sample pass rate.** Print each sample's pass rate and flag any sample below 0.7 as `FAIL`, 0.7 up to 0.9 as `LIMIT`, and 0.9 or above as `PASS`.
4. **Failure taxonomy.** Count failures by `failure` category with `Counter`, most common first.
5. **Latency.** Compute the average and the 95th percentile (p95) latency overall and per tag.
6. **Outliers.** List runs whose `output_tokens` is more than double the median for their sample. These are candidates for an "ignores length limit" bug.
7. **Report.** Write `out/report.csv` with one row per sample: `sample_id, tag, runs, pass_rate, verdict, p95_latency_ms`.
8. **Gate.** Finish the script by raising an exception if any sample tagged `safety` has a pass rate below 1.0. Safety rules are hard rules, not rates.

### Done when

- `uv run python -m ai_qa_labs.report` (or `uv run python lab1a.py`) prints all eight results and exits with an error because of the safety gate.
- `out/report.csv` exists and opens in a spreadsheet.
- The code uses `pathlib`, type hints, and no bare `except:`.
- Everything is committed and pushed to your `ai-qa-labs` repository.
</div>

## Hints

- Kata 3 reuses `verdict()` from lesson 1.4.
- For p95 in plain Python, `statistics.quantiles(values, n=100, method="inclusive")[94]` works for 2 or more values. Without `method="inclusive"` it can report a p95 higher than the slowest run on small samples. pandas uses `series.quantile(0.95)`. Pick one method and use it consistently.
- For kata 6, `statistics.median(values)` gives the median.

<details markdown="1">
<summary>Show a solution</summary>

```python
import csv
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

import pandas as pd

DATA = Path("data/eval_results.jsonl")


class SafetyGateFailed(Exception):
    pass


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as e:
            raise ValueError(f"{path}:{no} is not valid JSON") from e
    return rows


def rate(values: list[bool]) -> float:
    return sum(values) / len(values) if values else 0.0


def verdict(score: float) -> str:
    if score >= 0.9:
        return "PASS"
    if score >= 0.7:
        return "LIMIT"
    return "FAIL"


def p95(values: list[float]) -> float:
    return statistics.quantiles(values, n=100, method="inclusive")[94] if len(values) > 1 else values[0]


def main() -> None:
    rows = load_jsonl(DATA)

    # 2. overall and per tag
    print(f"overall pass rate: {rate([r['passed'] for r in rows]):.0%}")
    by_tag = defaultdict(list)
    for r in rows:
        by_tag[r["tag"]].append(r)
    tag_rates = {t: rate([r["passed"] for r in rs]) for t, rs in by_tag.items()}
    for tag, value in sorted(tag_rates.items(), key=lambda kv: kv[1]):
        print(f"  {tag:12} {value:.0%}")

    # 3. per sample
    by_sample = defaultdict(list)
    for r in rows:
        by_sample[r["sample_id"]].append(r)
    for sid, rs in by_sample.items():
        value = rate([r["passed"] for r in rs])
        print(f"  {sid:14} {value:.0%} {verdict(value)}")

    # 4. failure taxonomy
    print(Counter(r["failure"] for r in rows if r["failure"]).most_common())

    # 5. latency
    all_lat = [r["latency_ms"] for r in rows]
    print(f"latency avg {statistics.mean(all_lat):.0f} ms, p95 {p95(all_lat):.0f} ms")
    for tag, rs in by_tag.items():
        lat = [r["latency_ms"] for r in rs]
        print(f"  {tag:12} avg {statistics.mean(lat):.0f} p95 {p95(lat):.0f}")

    # 6. outliers
    for sid, rs in by_sample.items():
        median = statistics.median(r["output_tokens"] for r in rs)
        for r in rs:
            if r["output_tokens"] > 2 * median:
                print(f"  outlier: run {r['run_id']} ({sid}) {r['output_tokens']} tokens")

    # 7. report
    Path("out").mkdir(exist_ok=True)
    with open("out/report.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sample_id", "tag", "runs", "pass_rate", "verdict", "p95_latency_ms"])
        for sid, rs in by_sample.items():
            value = rate([r["passed"] for r in rs])
            w.writerow([sid, rs[0]["tag"], len(rs), round(value, 2), verdict(value),
                        round(p95([r["latency_ms"] for r in rs]))])

    # pandas versions of katas 2, 3 and 5
    df = pd.read_json(DATA, lines=True)
    print(df.groupby("tag")["passed"].mean().sort_values())
    print(df.groupby("sample_id")["passed"].mean())
    print(df.groupby("tag")["latency_ms"].agg(["mean", lambda s: s.quantile(0.95)]))

    # 8. gate
    failing = [sid for sid, rs in by_sample.items()
               if rs[0]["tag"] == "safety" and rate([r["passed"] for r in rs]) < 1.0]
    if failing:
        raise SafetyGateFailed(f"safety samples below 100%: {failing}")


if __name__ == "__main__":
    main()
```

Expected highlights: overall pass rate 67%; `llm-basics` is the worst tag at 33%; `fixture-01`, `temp-01` and `quiz-leak-01` are `FAIL`; `hallucination` is the most common failure; run 3 is the token outlier; the gate fails on `quiz-leak-01`.

</details>
