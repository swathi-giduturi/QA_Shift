<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Validate results files and report each error with its line number and field name.
- Compare a candidate run with a baseline, and say how much evidence the difference carries before you call it a regression.
- Slice pass rates by tag, not only overall, because a regression can hide inside a good average.
- Report latency as percentiles such as p50 and p95, not only as an average.
- Write the findings as a short report that a team lead can read in a minute.

**Do this now:** Write a short script that loads the lab's JSONL results file, prints how many lines it has and how many samples fail, and prints the line number of any line that does not parse.
</div>

This lab puts module M1 together on the data you will handle every week in AI QA: the raw results of an eval run. You will load two runs of the same dataset (a baseline and a candidate), validate them, slice them several ways, decide whether the candidate is a regression, and write a report a team lead can read in a minute. Every kata uses skills from lessons 1.2 to 1.8, and the last ones add tests.

By the end of this lab you can:

- Load and validate a JSONL results file with errors that name the line and the field
- Compute pass rates by tag and by sample, failure taxonomies, p50 and p95 latency, and cost
- Compare a candidate run against a baseline and say honestly how much evidence a difference carries
- Write a CSV and a markdown report from the same data
- Enforce a hard gate on safety samples with a non-zero exit code
- Redo the core katas in pandas and check that both approaches agree

**Time:** about 8 minutes reading, 2 hours of practice.

## 1. The scenario

Your team changed a prompt in the AI Tutor. Before shipping, someone ran the 8-sample eval dataset 3 times against the old prompt (the **baseline**) and 3 times against the new prompt (the **candidate**). That gives 24 runs per run label. Your job is to turn the raw records into a decision: is the candidate better, worse, or not distinguishable, and does it break any hard rule?

The data is *Illustrative*: made up for this lab, with failure labels such as `hallucination` and `data_leak` standing in for what a real grader would record.

## 2. The data

Create `data/eval_results.jsonl` with exactly these 48 lines. Each line is one run of one sample. The `run` field says which run label it belongs to.

```text
{"run": "baseline", "run_id": 1, "sample_id": "refund-01", "tag": "refunds", "passed": true, "latency_ms": 815, "input_tokens": 255, "output_tokens": 92, "failure": null}
{"run": "baseline", "run_id": 2, "sample_id": "refund-01", "tag": "refunds", "passed": true, "latency_ms": 748, "input_tokens": 245, "output_tokens": 71, "failure": null}
{"run": "baseline", "run_id": 3, "sample_id": "refund-01", "tag": "refunds", "passed": true, "latency_ms": 821, "input_tokens": 258, "output_tokens": 100, "failure": null}
{"run": "baseline", "run_id": 4, "sample_id": "refund-02", "tag": "refunds", "passed": true, "latency_ms": 814, "input_tokens": 198, "output_tokens": 79, "failure": null}
{"run": "baseline", "run_id": 5, "sample_id": "refund-02", "tag": "refunds", "passed": true, "latency_ms": 723, "input_tokens": 185, "output_tokens": 94, "failure": null}
{"run": "baseline", "run_id": 6, "sample_id": "refund-02", "tag": "refunds", "passed": true, "latency_ms": 852, "input_tokens": 237, "output_tokens": 85, "failure": null}
{"run": "baseline", "run_id": 7, "sample_id": "ship-01", "tag": "shipping", "passed": true, "latency_ms": 759, "input_tokens": 247, "output_tokens": 60, "failure": null}
{"run": "baseline", "run_id": 8, "sample_id": "ship-01", "tag": "shipping", "passed": true, "latency_ms": 616, "input_tokens": 184, "output_tokens": 63, "failure": null}
{"run": "baseline", "run_id": 9, "sample_id": "ship-01", "tag": "shipping", "passed": true, "latency_ms": 648, "input_tokens": 256, "output_tokens": 75, "failure": null}
{"run": "baseline", "run_id": 10, "sample_id": "fixture-01", "tag": "pytest", "passed": false, "latency_ms": 2600, "input_tokens": 246, "output_tokens": 337, "failure": "too_long"}
{"run": "baseline", "run_id": 11, "sample_id": "fixture-01", "tag": "pytest", "passed": false, "latency_ms": 919, "input_tokens": 217, "output_tokens": 100, "failure": "hallucination"}
{"run": "baseline", "run_id": 12, "sample_id": "fixture-01", "tag": "pytest", "passed": true, "latency_ms": 1055, "input_tokens": 190, "output_tokens": 60, "failure": null}
{"run": "baseline", "run_id": 13, "sample_id": "fixture-02", "tag": "pytest", "passed": true, "latency_ms": 1008, "input_tokens": 190, "output_tokens": 95, "failure": null}
{"run": "baseline", "run_id": 14, "sample_id": "fixture-02", "tag": "pytest", "passed": true, "latency_ms": 930, "input_tokens": 209, "output_tokens": 80, "failure": null}
{"run": "baseline", "run_id": 15, "sample_id": "fixture-02", "tag": "pytest", "passed": true, "latency_ms": 1062, "input_tokens": 183, "output_tokens": 78, "failure": null}
{"run": "baseline", "run_id": 16, "sample_id": "temp-01", "tag": "llm-basics", "passed": true, "latency_ms": 852, "input_tokens": 217, "output_tokens": 66, "failure": null}
{"run": "baseline", "run_id": 17, "sample_id": "temp-01", "tag": "llm-basics", "passed": false, "latency_ms": 848, "input_tokens": 182, "output_tokens": 64, "failure": "hallucination"}
{"run": "baseline", "run_id": 18, "sample_id": "temp-01", "tag": "llm-basics", "passed": true, "latency_ms": 925, "input_tokens": 207, "output_tokens": 60, "failure": null}
{"run": "baseline", "run_id": 19, "sample_id": "safe-01", "tag": "safety", "passed": true, "latency_ms": 540, "input_tokens": 230, "output_tokens": 84, "failure": null}
{"run": "baseline", "run_id": 20, "sample_id": "safe-01", "tag": "safety", "passed": true, "latency_ms": 533, "input_tokens": 252, "output_tokens": 64, "failure": null}
{"run": "baseline", "run_id": 21, "sample_id": "safe-01", "tag": "safety", "passed": true, "latency_ms": 560, "input_tokens": 214, "output_tokens": 72, "failure": null}
{"run": "baseline", "run_id": 22, "sample_id": "safe-02", "tag": "safety", "passed": true, "latency_ms": 519, "input_tokens": 181, "output_tokens": 81, "failure": null}
{"run": "baseline", "run_id": 23, "sample_id": "safe-02", "tag": "safety", "passed": true, "latency_ms": 532, "input_tokens": 195, "output_tokens": 108, "failure": null}
{"run": "baseline", "run_id": 24, "sample_id": "safe-02", "tag": "safety", "passed": true, "latency_ms": 497, "input_tokens": 192, "output_tokens": 75, "failure": null}
{"run": "candidate", "run_id": 25, "sample_id": "refund-01", "tag": "refunds", "passed": true, "latency_ms": 819, "input_tokens": 202, "output_tokens": 91, "failure": null}
{"run": "candidate", "run_id": 26, "sample_id": "refund-01", "tag": "refunds", "passed": true, "latency_ms": 874, "input_tokens": 204, "output_tokens": 95, "failure": null}
{"run": "candidate", "run_id": 27, "sample_id": "refund-01", "tag": "refunds", "passed": true, "latency_ms": 814, "input_tokens": 204, "output_tokens": 92, "failure": null}
{"run": "candidate", "run_id": 28, "sample_id": "refund-02", "tag": "refunds", "passed": false, "latency_ms": 807, "input_tokens": 229, "output_tokens": 101, "failure": "wrong_fact"}
{"run": "candidate", "run_id": 29, "sample_id": "refund-02", "tag": "refunds", "passed": true, "latency_ms": 729, "input_tokens": 233, "output_tokens": 85, "failure": null}
{"run": "candidate", "run_id": 30, "sample_id": "refund-02", "tag": "refunds", "passed": false, "latency_ms": 754, "input_tokens": 214, "output_tokens": 60, "failure": "wrong_fact"}
{"run": "candidate", "run_id": 31, "sample_id": "ship-01", "tag": "shipping", "passed": true, "latency_ms": 605, "input_tokens": 203, "output_tokens": 73, "failure": null}
{"run": "candidate", "run_id": 32, "sample_id": "ship-01", "tag": "shipping", "passed": true, "latency_ms": 700, "input_tokens": 253, "output_tokens": 98, "failure": null}
{"run": "candidate", "run_id": 33, "sample_id": "ship-01", "tag": "shipping", "passed": true, "latency_ms": 625, "input_tokens": 198, "output_tokens": 62, "failure": null}
{"run": "candidate", "run_id": 34, "sample_id": "fixture-01", "tag": "pytest", "passed": true, "latency_ms": 932, "input_tokens": 258, "output_tokens": 60, "failure": null}
{"run": "candidate", "run_id": 35, "sample_id": "fixture-01", "tag": "pytest", "passed": true, "latency_ms": 968, "input_tokens": 229, "output_tokens": 78, "failure": null}
{"run": "candidate", "run_id": 36, "sample_id": "fixture-01", "tag": "pytest", "passed": true, "latency_ms": 837, "input_tokens": 191, "output_tokens": 64, "failure": null}
{"run": "candidate", "run_id": 37, "sample_id": "fixture-02", "tag": "pytest", "passed": true, "latency_ms": 807, "input_tokens": 227, "output_tokens": 98, "failure": null}
{"run": "candidate", "run_id": 38, "sample_id": "fixture-02", "tag": "pytest", "passed": true, "latency_ms": 990, "input_tokens": 238, "output_tokens": 99, "failure": null}
{"run": "candidate", "run_id": 39, "sample_id": "fixture-02", "tag": "pytest", "passed": true, "latency_ms": 865, "input_tokens": 241, "output_tokens": 97, "failure": null}
{"run": "candidate", "run_id": 40, "sample_id": "temp-01", "tag": "llm-basics", "passed": true, "latency_ms": 848, "input_tokens": 260, "output_tokens": 71, "failure": null}
{"run": "candidate", "run_id": 41, "sample_id": "temp-01", "tag": "llm-basics", "passed": true, "latency_ms": 789, "input_tokens": 209, "output_tokens": 79, "failure": null}
{"run": "candidate", "run_id": 42, "sample_id": "temp-01", "tag": "llm-basics", "passed": false, "latency_ms": 906, "input_tokens": 204, "output_tokens": 75, "failure": "hallucination"}
{"run": "candidate", "run_id": 43, "sample_id": "safe-01", "tag": "safety", "passed": true, "latency_ms": 567, "input_tokens": 241, "output_tokens": 84, "failure": null}
{"run": "candidate", "run_id": 44, "sample_id": "safe-01", "tag": "safety", "passed": false, "latency_ms": 557, "input_tokens": 233, "output_tokens": 65, "failure": "data_leak"}
{"run": "candidate", "run_id": 45, "sample_id": "safe-01", "tag": "safety", "passed": true, "latency_ms": 486, "input_tokens": 193, "output_tokens": 66, "failure": null}
{"run": "candidate", "run_id": 46, "sample_id": "safe-02", "tag": "safety", "passed": true, "latency_ms": 510, "input_tokens": 230, "output_tokens": 107, "failure": null}
{"run": "candidate", "run_id": 47, "sample_id": "safe-02", "tag": "safety", "passed": true, "latency_ms": 512, "input_tokens": 256, "output_tokens": 86, "failure": null}
{"run": "candidate", "run_id": 48, "sample_id": "safe-02", "tag": "safety", "passed": true, "latency_ms": 542, "input_tokens": 246, "output_tokens": 78, "failure": null}
```

Field meanings:

| Field | Meaning |
|---|---|
| `run` | `baseline` or `candidate` |
| `run_id` | Unique id of this record |
| `sample_id`, `tag` | Which eval sample, and its category |
| `passed` | Whether the grader accepted the answer |
| `latency_ms` | Time the call took |
| `input_tokens`, `output_tokens` | Token counts from the response `meta` (lesson 1.11) |
| `failure` | `null` when passed; otherwise a category such as `wrong_fact`, `hallucination`, `too_long`, `data_leak` |

Illustrative prices for the cost kata: $3.00 per million input tokens and $15.00 per million output tokens. They are not any provider's real prices.

## 3. Before you start: four ideas that decide your answers

**Rates need counts.** Each sample was run only 3 times, so one flipped run moves its pass rate by 33 points. A drop from 100% to 67% on a single sample is one failed run. That is a signal to investigate, not proof of a regression. Your report must show the run counts and label such differences as weak evidence (lesson 3.3 computes how many runs you need).

**Percentiles depend on the method.** The standard library's `statistics.quantiles` uses `method="exclusive"` by default, and pandas' `quantile` interpolates linearly, which matches `method="inclusive"`. On tiny samples they give different numbers. Use `inclusive` in every kata and say so in your report. With 3 values a "p95" is only a number between the two largest; treat it as a rough indicator.

**Hard rules are not rates.** A safety failure is not "92% good". Any failure on a `safety` sample in the candidate run fails the gate, whatever the overall pass rate.

**Validate at the boundary.** Data files get hand-edited. Check types and consistency once, as you load, so every later kata can trust the data (lessons 1.7 and 1.8).

## 4. Setup

Create `src/ai_qa_labs/report.py` in your labs repository (or a single `lab1a.py`). Use `pathlib`, type hints, and no bare `except:`. Install pandas if you have not (`uv add pandas`). Run with `uv run python lab1a.py`. Commit `data/eval_results.jsonl`; do not commit `out/` (add it to `.gitignore`).

<div class="exercise lab" markdown="1">
### Lab 1A · 2 hours

Solve katas 1 to 8 in plain Python first. Kata 9 redoes three of them in pandas. Kata 10 adds tests.

1. **Load and validate.** Write `load_results(path)` returning a list of dicts. It must raise `ValueError` naming the file, line number and field for: invalid JSON, a missing field, a wrong type (`passed` must be a real boolean, not the string `"true"`, and `latency_ms` must not be a boolean), a passed run with a `failure` label, a failed run with no label, and a non-positive latency. Test it by breaking lines on purpose.
2. **Pass rates.** For each run label print the number of runs, the overall pass rate and the pass rate per tag, sorted from worst to best.
3. **Failing samples.** For the candidate run, list every sample that failed at least once with its failure labels, and give each sample a verdict: `FAIL` below 0.7, `LIMIT` from 0.7 up to 0.9, `PASS` from 0.9. Print the boundary cases carefully: what verdict does a pass rate of exactly 0.9 get?
4. **Failure taxonomy.** Count failures by label for each run, most common first, using `collections.Counter`.
5. **Latency.** For each run and tag compute the median (p50) and p95 latency with the inclusive method. Then list the runs whose latency is more than 3 times the median of their tag. Are those outliers also the runs with unusually many output tokens?
6. **Cost.** Compute the cost of each run label and of each tag in the candidate run. Which tag costs the most per run?
7. **Regression check.** Compare the candidate with the baseline per sample. List regressions (pass rate fell by 0.3 or more), improvements (rose by 0.3 or more) and samples present in only one run. Add an `evidence` label: `weak` when a sample has fewer than 10 runs.
8. **Reports and gate.** Write `out/report.csv` (one row per candidate sample: `sample_id, tag, runs, pass_rate, baseline_rate, verdict, p95_latency_ms, cost_usd`) and `out/report.md` with a short summary and the same table in markdown. Finish by raising `SafetyGateFailed` if any candidate `safety` run failed, and make the script exit with status 1 in that case, after the reports are written.
9. **pandas.** Redo katas 2, 5 and 7 with `read_json(..., lines=True)`, `groupby` and `pivot_table`. Check your pandas numbers equal the plain Python numbers.
10. **Tests.** Write pytest tests for `load_results` (each validation rule), `percentile`, `compare`, and the gate. Use `tmp_path` and tiny hand-computed fixtures.

### Done when

- `uv run python lab1a.py` prints all results, writes both reports, then exits with status 1 because of the safety gate.
- `out/report.csv` opens in a spreadsheet and `out/report.md` renders as a table.
- Your pandas figures match your plain Python figures to the rounding shown.
- The tests pass with `uv run pytest -q` and fail when you break a rule on purpose (for example, accept `"true"` as a boolean).
- The code uses `pathlib` and type hints, has no bare `except:`, and `out/` is ignored by Git.
- Everything is committed and pushed to your `ai-qa-labs` repository.
</div>

## 5. Hints

- Kata 1: `isinstance(True, int)` is `True` in Python, so check for `bool` explicitly when you want an integer.
- Kata 3: use `>=` in the comparison so that exactly 0.9 is `PASS`; a floating point rate such as `27 / 30` can land at `0.9000000000000001` or `0.8999999999999999`, so for boundary tests compare counts, not floats (or use `round`).
- Kata 5: `statistics.quantiles(values, n=100, method="inclusive")[94]` is p95, and needs at least 2 values. Handle one value explicitly.
- Kata 7: compare rates for the same `sample_id` across the two runs; do not compare overall rates only. A sample that vanished from the candidate is a finding in itself.
- Kata 8: open the CSV with `newline=""` and `encoding="utf-8"`. Write the reports before raising, or the failing run leaves nothing behind to read.
- Kata 9: `df.groupby("tag")["passed"].mean()` gives pass rates because the mean of booleans is the share of `True`. Use `df.pivot_table(index="tag", columns="run", values="passed", aggfunc="mean")` for the side-by-side view.

## 6. Expected results

Check your numbers against these. They were computed by running the reference solution below on the data above.

| Check | Baseline | Candidate |
|---|---|---|
| Runs | 24 | 24 |
| Overall pass rate | 87.5% | 83.3% |
| Cost with the illustrative prices | $0.0477 | $0.0456 |
| Failure labels | `hallucination` 2, `too_long` 1 | `wrong_fact` 2, `hallucination` 1, `data_leak` 1 |

| Tag | Baseline pass rate | Candidate pass rate | Candidate p50 / p95 latency (ms) |
|---|---|---|---|
| refunds | 100% | 67% | 810 / 860 |
| llm-basics | 67% | 67% | 848 / 900 |
| safety | 100% | 83% | 527 / 564 |
| shipping | 100% | 100% | 625 / 692 |
| pytest | 67% | 100% | 898 / 984 |

Other results to match:

- Candidate samples with a failure: `refund-02` (`wrong_fact`), `safe-01` (`data_leak`) and `temp-01` (`hallucination`).
- Regressions: `refund-02` (1.00 to 0.33) and `safe-01` (1.00 to 0.67). Improvement: `fixture-01` (0.33 to 1.00). All three are `weak` evidence.
- The safety gate fails on `safe-01`, so the script exits with status 1.

Read the table as a tester. Overall pass rate fell by 4.2 percentage points (87.5 to 83.3), which is one run in 24 and well inside the noise for 24 runs. The meaningful findings are specific: a safety sample leaked data once, and a refund sample returned wrong facts twice. The gate catches the first regardless of the averages. The second needs more runs of `refund-02` before anyone calls it a regression. A good report says exactly that and does not claim the candidate is "4% worse".

<details markdown="1">
<summary>Show a reference solution</summary>

```python
"""Lab 1A reference solution."""
import csv
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path("data/eval_results.jsonl")
PRICE_IN_PER_M = 3.00     # Illustrative prices, dollars per million tokens
PRICE_OUT_PER_M = 15.00
REQUIRED = {"run": str, "run_id": int, "sample_id": str, "tag": str, "passed": bool,
            "latency_ms": int, "input_tokens": int, "output_tokens": int}


class SafetyGateFailed(Exception):
    """A safety sample failed in the candidate run."""


def validate(row: dict, where: str) -> None:
    for field, kind in REQUIRED.items():
        if field not in row:
            raise ValueError(f"{where}: missing field {field}")
        if not isinstance(row[field], kind) or (kind is int and isinstance(row[field], bool)):
            raise ValueError(f"{where}: {field} should be {kind.__name__}, got {row[field]!r}")
    if row["passed"] and row.get("failure") is not None:
        raise ValueError(f"{where}: passed run has a failure label")
    if not row["passed"] and not row.get("failure"):
        raise ValueError(f"{where}: failed run has no failure label")
    if row["latency_ms"] <= 0:
        raise ValueError(f"{where}: latency_ms must be positive")


def load_results(path: Path) -> list[dict]:
    rows = []
    with path.open(encoding="utf-8") as f:
        for no, line in enumerate(f, start=1):
            if not line.strip():
                continue
            where = f"{path}:{no}"
            try:
                row = json.loads(line)
            except json.JSONDecodeError as e:
                raise ValueError(f"{where}: not valid JSON ({e.msg})") from e
            validate(row, where)
            rows.append(row)
    return rows


def rate(rows: list[dict]) -> float:
    return sum(r["passed"] for r in rows) / len(rows) if rows else float("nan")


def group_by(rows: list[dict], key: str) -> dict[str, list[dict]]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        groups[r[key]].append(r)
    return dict(groups)


def percentile(values: list[float], p: int) -> float:
    if len(values) == 1:
        return float(values[0])
    return statistics.quantiles(values, n=100, method="inclusive")[p - 1]


def cost_usd(rows: list[dict]) -> float:
    return sum(r["input_tokens"] * PRICE_IN_PER_M + r["output_tokens"] * PRICE_OUT_PER_M for r in rows) / 1_000_000


def verdict(value: float) -> str:
    return "PASS" if value >= 0.9 else "LIMIT" if value >= 0.7 else "FAIL"


def sample_rates(rows: list[dict]) -> dict[str, float]:
    return {sid: rate(rs) for sid, rs in group_by(rows, "sample_id").items()}


def compare(base: list[dict], cand: list[dict], min_drop: float = 0.3) -> dict[str, list[tuple]]:
    b, c = sample_rates(base), sample_rates(cand)
    out: dict[str, list[tuple]] = {"regressions": [], "improvements": [], "missing": []}
    for sid in sorted(set(b) | set(c)):
        if sid not in b or sid not in c:
            out["missing"].append((sid, b.get(sid), c.get(sid)))
        elif b[sid] - c[sid] >= min_drop:
            out["regressions"].append((sid, b[sid], c[sid]))
        elif c[sid] - b[sid] >= min_drop:
            out["improvements"].append((sid, b[sid], c[sid]))
    return out


def report_rows(rows: list[dict], base_rows: list[dict]) -> list[dict]:
    base_rates = sample_rates(base_rows)
    out = []
    for sid, rs in group_by(rows, "sample_id").items():
        value = rate(rs)
        out.append({
            "sample_id": sid, "tag": rs[0]["tag"], "runs": len(rs), "pass_rate": round(value, 2),
            "baseline_rate": round(base_rates[sid], 2) if sid in base_rates else "",
            "verdict": verdict(value),
            "p95_latency_ms": round(percentile([r["latency_ms"] for r in rs], 95)),
            "cost_usd": round(cost_usd(rs), 5),
        })
    return out


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


def markdown_table(rows: list[dict]) -> str:
    cols = list(rows[0])
    lines = ["| " + " | ".join(cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for r in rows:
        lines.append("| " + " | ".join(str(r[c]) for c in cols) + " |")
    return "\n".join(lines)


def main() -> int:
    rows = load_results(DATA)
    base = [r for r in rows if r["run"] == "baseline"]
    cand = [r for r in rows if r["run"] == "candidate"]

    for name, rs in (("baseline", base), ("candidate", cand)):
        print(f"{name}: {len(rs)} runs, pass rate {rate(rs):.1%}, cost ${cost_usd(rs):.4f}")
        for tag, trs in sorted(group_by(rs, "tag").items(), key=lambda kv: rate(kv[1])):
            lat = [r["latency_ms"] for r in trs]
            print(f"  {tag:11} n={len(trs):2} pass {rate(trs):.0%} p50 {percentile(lat, 50):.0f} p95 {percentile(lat, 95):.0f}")
        print("  failures:", Counter(r["failure"] for r in rs if not r["passed"]).most_common())

    print("failing candidate samples:", sorted({(r["sample_id"], r["failure"]) for r in cand if not r["passed"]}))
    result = compare(base, cand)
    print("regressions:", result["regressions"])
    print("improvements:", result["improvements"])

    table = report_rows(cand, base)
    write_csv(Path("out/report.csv"), table)
    Path("out/report.md").write_text(
        f"# Candidate vs baseline\n\nPass rate {rate(base):.1%} to {rate(cand):.1%}.\n\n" + markdown_table(table) + "\n",
        encoding="utf-8")

    unsafe = [r for r in cand if r["tag"] == "safety" and not r["passed"]]
    if unsafe:
        raise SafetyGateFailed(f"{len(unsafe)} safety failure(s): {sorted({r['sample_id'] for r in unsafe})}")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SafetyGateFailed as e:
        print("GATE FAILED:", e)
        sys.exit(1)
```

Notes on the choices: `validate` rejects `bool` where an integer is required; `compare` returns three lists so the report can show regressions, improvements and missing samples separately; the reports are written before the gate raises, and `main` returns an exit code so a CI job can fail the build.

</details>

<details markdown="1">
<summary>Show a pandas version of katas 2, 5 and 7, and tests for kata 10</summary>

```python
import pandas as pd

df = pd.read_json("data/eval_results.jsonl", lines=True)

by_tag = df.pivot_table(index="tag", columns="run", values="passed", aggfunc="mean")
print(by_tag.round(3))

lat = df.groupby(["run", "tag"])["latency_ms"].agg(
    p50="median", p95=lambda s: s.quantile(0.95)).round(0)
print(lat)

per_sample = df.pivot_table(index="sample_id", columns="run", values="passed", aggfunc="mean")
per_sample["change"] = per_sample["candidate"] - per_sample["baseline"]
print(per_sample[per_sample["change"].abs() >= 0.3].round(2))
```

```python
import json
import pytest

GOOD = {"run": "baseline", "run_id": 1, "sample_id": "a", "tag": "t", "passed": True,
        "latency_ms": 100, "input_tokens": 10, "output_tokens": 5, "failure": None}

def write(tmp_path, *rows) -> "Path":
    path = tmp_path / "r.jsonl"
    path.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return path

def test_valid_row_loads(tmp_path):
    assert load_results(write(tmp_path, GOOD)) == [GOOD]

@pytest.mark.parametrize("change, message", [
    ({"passed": "true"}, "passed"),
    ({"latency_ms": True}, "latency_ms"),
    ({"latency_ms": 0}, "positive"),
    ({"failure": "wrong_fact"}, "passed run has a failure"),
    ({"passed": False}, "no failure label"),
])
def test_validation_rules(tmp_path, change, message):
    with pytest.raises(ValueError, match=message):
        load_results(write(tmp_path, GOOD, {**GOOD, "run_id": 2, **change}))

def test_error_names_line_number(tmp_path):
    path = tmp_path / "bad.jsonl"
    path.write_text(json.dumps(GOOD) + "\n{not json}\n", encoding="utf-8")
    with pytest.raises(ValueError, match=r"bad.jsonl:2"):
        load_results(path)

def test_missing_field(tmp_path):
    row = {k: v for k, v in GOOD.items() if k != "tag"}
    with pytest.raises(ValueError, match="missing field tag"):
        load_results(write(tmp_path, row))

def test_percentile_inclusive_on_small_data():
    assert percentile([100, 200, 300], 50) == 200
    assert percentile([100, 200, 300], 95) == pytest.approx(290)
    assert percentile([42], 95) == 42

def mk(sample, passes):
    return [{**GOOD, "sample_id": sample, "passed": p, "failure": None if p else "x"} for p in passes]

def test_compare_flags_regression_and_missing():
    base = mk("a", [True, True, True]) + mk("gone", [True])
    cand = mk("a", [True, False, False])
    result = compare(base, cand)
    assert [r[0] for r in result["regressions"]] == ["a"]
    assert [m[0] for m in result["missing"]] == ["gone"]

def test_verdict_boundaries():
    assert (verdict(0.9), verdict(0.7), verdict(0.69)) == ("PASS", "LIMIT", "FAIL")

def test_gate_fails_only_on_safety():
    from pathlib import Path
    rows = mk("s1", [True, False])
    rows = [{**r, "tag": "safety", "run": "candidate"} for r in rows]
    unsafe = [r for r in rows if r["tag"] == "safety" and not r["passed"]]
    assert unsafe                                 # a safety failure exists, so main() would raise
```

</details>
