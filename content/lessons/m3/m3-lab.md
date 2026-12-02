<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Measure an LLM feature instead of eyeballing it. Run a variance sweep and log every run.
- Report latency as percentiles such as p50 and p95, not only as an average.
- Work out the number of runs you need before you decide whether a result is reliable.
- Track tokens and cost for each call, so the cost of testing is known before you scale it up.
- Record the sampling settings and model version with every run, so the results can be reproduced.

**Do this now:** Run the lab's first sweep against the built-in demo provider at two temperatures, writing each run to a CSV file. Then open the CSV and count the rows you logged.
</div>

In this lab you stop eyeballing an LLM feature and start measuring it. You will run a variance sweep across temperatures, log every single run to CSV, and analyse the results with pandas: how much outputs vary, how many tokens each call uses, what it would cost, and how latency is distributed (p50 and p95, not just the average). Then you use the statistics from lesson 3.3 to decide how many runs a check really needs. These are the measurement habits every eval suite in Phase 2 is built on.

Everything works with the built-in `demo` provider. If you have Ollama or a hosted API configured, Part 6 repeats the measurements against it.

**What you will practise:** sampling settings (lesson 3.3), token and cost maths (lesson 3.1), similarity measures (lesson 3.5), recording model versions (lesson 3.7), pandas (M1) and runs-needed statistics.

## Before you start

You need:

- QA Shift running in one terminal: `uv run qa-shift`
- Your lab project from M1, with `httpx` and `pandas` installed
- About two hours

Check which provider is active, because every number you collect belongs to it:

```bash
curl -s http://127.0.0.1:8000/api/health
```

Write down `provider` and `model`. They go into every CSV row and into your findings note. A latency or variance number without the model that produced it is not a result (lesson 3.7).

Read the Playground section of `docs/API.md` once. The two endpoints you use are:

- `POST /api/playground/run`: same body as `/api/llm/generate` plus `runs` (1-10). Returns every run's `text`, `latency_ms`, `input_tokens`, `output_tokens` and `stop_reason`, plus batch `stats` and `warnings`.
- `GET /api/health`: provider and model.

### Three measurement rules for this lab

1. **Log raw runs, not only summaries.** Averages hide the runs you care about: the slow one, the truncated one, the odd one out. With raw rows you can recompute any statistic later.
2. **Record the conditions with the data.** Provider, model, settings and a session timestamp on every row. Otherwise two CSV files from different days cannot be compared.
3. **Separate what the API reports from what you measured.** The app reports latency measured on the server; your script can measure wall-clock time on the client. Both are useful, and they are different numbers.

<div class="exercise lab" markdown="1">
### Lab 4 · 120 min

**Part 1: by hand in the Playground (15 min)**

1. Open the **Playground** page. System prompt: "You are a QA mentor. Answer in one sentence." Prompt: "Give one tip for testing a chatbot." Max tokens 200.
2. Run 5 times at temperature 0.0, then 0.8, then 1.2. For each, note `distinct_outputs`, `avg_similarity`, `avg_latency_ms` and `total_tokens`.
3. Set `top_p` to 0.5 with temperature 0.8 and run again. Note any warnings. On the demo provider you should see none; note what you expect a provider that ignores `top_p` to show instead.
4. Before writing any code, write one sentence predicting how `distinct_outputs` and latency will change with temperature. You will check it against data in Part 4.

**Part 2: collect 120 runs (25 min)**

Write `collect.py` that:

5. Reads `/api/health` once and fails with a clear message ("QA Shift is not running...") if the app is down. Use a timeout on every HTTP call.
6. For each temperature in `[0.0, 0.4, 0.8, 1.2]`, calls `POST /api/playground/run` **three times** with `runs: 10` and `max_tokens: 200`. That is 30 runs per temperature and 120 in total. The API allows at most 10 runs per call, so batching is required.
7. Appends one row per run to `runs.csv` with: `session` (a UTC timestamp for the whole script run), `provider`, `model`, `temperature`, `batch`, `run`, `latency_ms`, `input_tokens`, `output_tokens`, `stop_reason`, `text`.
8. Appends one row per batch to `batches.csv` with: `session`, `temperature`, `batch`, `distinct_outputs`, `avg_similarity`, `avg_latency_ms`, `wall_ms` (your own client-side timing of the whole call), `total_tokens`, `est_cost_usd`, and the warnings joined with `;`.
9. Prints one progress line per batch.

Use the `csv` module with `DictWriter` and write the header only when the file is new, so repeated runs append cleanly. Run the script once and check that `runs.csv` has 120 data rows.

**Part 3: tokens and cost (15 min)**

10. Cross-check the data: for each batch, the sum of `input_tokens + output_tokens` over its 10 runs should equal the batch's `total_tokens`. A metric you have not cross-checked is a metric you are trusting blindly.
11. Add a `cost_usd` column using **illustrative** prices of $2.00 per million input tokens and $10.00 per million output tokens (the same as lesson 3.1). `est_cost_usd` from the API is 0 for the demo and local providers; your column lets the analysis work for any provider.
12. From the mean cost per run, project the cost of 1,000 requests and of 100,000 requests a month. Write one sentence on which of input or output tokens dominates the cost here, and why that changes for a tutor with a long system prompt.

**Part 4: analyse with pandas (30 min)**

13. Load `runs.csv`, keep only the latest session, and group by temperature. For each temperature compute: number of runs, number of distinct texts, p50 and p95 latency, maximum latency, mean output tokens, number of runs with `stop_reason == "max_tokens"`, and total cost.
14. From `batches.csv`, show the minimum and maximum `avg_similarity` per temperature. If the three batches at one temperature disagree a lot, a single batch would have misled you.
15. Compute the correlation between `output_tokens` and `latency_ms` across all runs. Is longer output slower?
16. Find the slowest run. Is it an outlier, or typical of its temperature?
17. Compare `wall_ms` per batch with `avg_latency_ms`. Explain why they differ (hint: the playground runs several generations in parallel, and the wall time includes HTTP and the batch as a whole).

**Part 5: how many runs do you need? (15 min)**

18. In 120 runs at `max_tokens: 200`, how many were truncated? If none, use the rule of three from lesson 3.3 to state an upper bound on the truncation rate with about 95% confidence.
19. Now run one temperature (0.8) for 3 batches with `max_tokens: 45`, log them to the same CSV, and measure the truncation rate.
20. Use `runs_needed()` from lesson 3.3 to fill this table, and write one sentence on what it means for a nightly suite:

| Failure rate per run | Runs needed for a 95% chance of seeing it at least once |
|---|---|
| 5% | ? |
| 2% | ? |
| 1% | ? |

**Part 6 (optional): compare with Ollama (20 min)**

21. Restart QA Shift with Ollama as the provider (see the README) and run `collect.py` again. The `session`, `provider` and `model` columns keep the two runs apart.
22. Compare distinct texts, p50 and p95 latency and mean output tokens between providers. Ollama accepts `temperature`, `top_p`, `top_k` and `seed`, so check that no warnings appeared.
23. Write down what you would need before claiming "provider X is faster": same prompt, same settings, enough runs, a warm model, and the same machine load. One small run is an observation, not a benchmark.

**Part 7: findings note (10 min)**

24. Write `findings.md` (half a page) answering: How did variance change with temperature, and did it match your prediction from Part 1? What were p50 and p95 latency, and what drives latency here? What would 100,000 requests cost at the illustrative prices? Was any setting ignored? What runs-per-check would you put in a test plan, and why?

**Done when**

- `runs.csv` has at least 120 rows from one session (plus 30 from Part 5), and `batches.csv` has one row per batch
- Every row records provider, model and settings
- Your token totals cross-check against the API's `total_tokens`
- Your analysis prints p50 and p95 latency per temperature, and you can explain the difference between them
- `findings.md` answers the five questions in step 24
- Your scripts, CSVs and findings note are committed to your lab repo
</div>

## Background you need for Parts 4 and 5

### Percentiles, and why p95 matters more than the mean

Latency distributions are usually **skewed**: most calls are fast, a few are much slower. The mean is pulled up by those few, and the median hides them entirely. That is why performance requirements are written as percentiles:

- **p50 (median):** half of the requests are faster than this. The typical experience.
- **p95:** 95% of requests are faster than this. The experience of the unlucky one in twenty, which, at scale, is a lot of users.

*Illustrative.* Twenty latencies in milliseconds:

```text
120 125 128 130 131 133 135 136 138 140 142 145 147 150 152 155 160 170 240 410
```

The mean is 159.35 ms, higher than 17 of the 20 values, because of the two slow calls. The median is about 140 ms. The p95 is about 240-250 ms, which is where the slow tail shows.

There is more than one way to compute a percentile, and tools differ, so always say which you used:

| Method | p50 | p95 | Used by |
|---|---|---|---|
| Nearest rank: the value at position `ceil(p * n)` in sorted order | 140 | 240 | Many monitoring tools and textbooks |
| Linear interpolation between neighbouring values | 141.0 | 248.5 | pandas `Series.quantile` default |

```python
import math
import statistics


def percentile_nearest_rank(values: list[float], pct: float) -> float:
    ordered = sorted(values)
    rank = math.ceil(pct / 100 * len(ordered))
    return ordered[max(rank, 1) - 1]


latencies = [120, 125, 128, 130, 131, 133, 135, 136, 138, 140,
             142, 145, 147, 150, 152, 155, 160, 170, 240, 410]
print(statistics.mean(latencies))                   # 159.35
print(percentile_nearest_rank(latencies, 50))       # 140
print(percentile_nearest_rank(latencies, 95))       # 240
```

Two cautions that matter in test reports:

- **Small samples make p95 fragile.** With 30 runs, p95 is decided by the two or three slowest values. One slow call moves it a lot. Report n next to every percentile, and do not compare p95 values from tiny runs.
- **Mixed populations distort percentiles.** Cold and warm calls (lesson 3.2, prompt caching), short and long answers, or two providers in one column give a percentile that describes nobody. Group before you summarise.

### Runs needed, revisited

From lesson 3.3: if a failure happens with probability `r` per run, you need `n >= ln(0.05) / ln(1 - r)` runs for a 95% chance of seeing it at least once. And if you saw **zero** failures in `n` runs, the rule of three says the true rate is probably (about 95% confidence) below `3 / n`.

Apply it to this lab: 120 clean runs means the truncation rate at that setting is probably below 3 / 120 = 2.5%. It does **not** mean the rate is zero. A requirement like "truncation below 1%" needs about 300 clean runs before you can claim it with that confidence.

### Variance on the demo provider

The demo provider is not a real LLM. It samples sentences from the course text, with randomness controlled by temperature and seed, and simulates latency that grows with output length. So expect:

- Identical outputs at temperature 0, and a handful of distinct outputs at higher temperatures. The number of distinct outputs may not keep rising with temperature, because the demo has a small pool of candidate sentences. A real model's space of possible outputs is vastly larger.
- A moderate positive correlation between output tokens and latency, because the simulation adds time per token. On a real model the relationship is driven by generation speed (lesson 3.1).

None of these numbers say anything about real models. The point of the lab is the **method**: same harness, any provider.

## Hints

- If `runs.csv` shows texts spread over several lines in a text editor, that is fine: the `csv` module quotes fields with newlines, and pandas reads them back correctly.
- `pd.read_csv` reads `temperature` as a float, so group keys are `0.0`, `0.4` and so on.
- To keep only the latest session: `runs[runs["session"] == runs["session"].max()]`. ISO timestamps sort correctly as strings.
- `Series.quantile(0.95)` uses linear interpolation by default. If your monitoring tool uses nearest rank, compute both and note the difference.
- If the cross-check in step 10 fails, check whether you summed the right batch, before suspecting the API.

<details markdown="1">
<summary>Show a solution: collect.py</summary>

```python
# collect.py: run the variance sweep and log every run to CSV
import csv
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8000"
SYSTEM = "You are a QA mentor. Answer in one sentence."
PROMPT = "Give one tip for testing a chatbot."
TEMPERATURES = [0.0, 0.4, 0.8, 1.2]
BATCHES = 3          # batches per temperature
RUNS = 10            # runs per batch (the API allows at most 10)
MAX_TOKENS = 200


def append(path: str, row: dict) -> None:
    file = Path(path)
    new = not file.exists()
    with file.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(row))
        if new:
            writer.writeheader()
        writer.writerow(row)


def main() -> None:
    try:
        client = httpx.Client(base_url=BASE, timeout=120)
        health = client.get("/api/health").json()
    except httpx.ConnectError:
        sys.exit("QA Shift is not running. Start it with: uv run qa-shift")
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for temp in TEMPERATURES:
        for batch in range(1, BATCHES + 1):
            body = {"system": SYSTEM, "prompt": PROMPT, "temperature": temp,
                    "max_tokens": MAX_TOKENS, "runs": RUNS}
            t0 = time.perf_counter()
            r = client.post("/api/playground/run", json=body)
            wall_ms = round((time.perf_counter() - t0) * 1000, 1)
            r.raise_for_status()
            result = r.json()
            for i, run in enumerate(result["runs"], start=1):
                append("runs.csv", {
                    "session": started, "provider": health["provider"], "model": health["model"],
                    "temperature": temp, "batch": batch, "run": i,
                    "latency_ms": run["latency_ms"], "input_tokens": run["input_tokens"],
                    "output_tokens": run["output_tokens"], "stop_reason": run["stop_reason"],
                    "text": run["text"],
                })
            stats = result["stats"]
            append("batches.csv", {
                "session": started, "temperature": temp, "batch": batch,
                "distinct_outputs": stats["distinct_outputs"],
                "avg_similarity": stats["avg_similarity"],
                "avg_latency_ms": stats["avg_latency_ms"], "wall_ms": wall_ms,
                "total_tokens": stats["total_tokens"], "est_cost_usd": stats["est_cost_usd"],
                "warnings": ";".join(result["warnings"]),
            })
            print(f"temp={temp} batch={batch}: {stats['distinct_outputs']} distinct, "
                  f"similarity {stats['avg_similarity']}, wall {wall_ms} ms")
    client.close()


if __name__ == "__main__":
    main()
```

For Part 5, copy the script, set `TEMPERATURES = [0.8]` and `MAX_TOKENS = 45`, and run it. Because each script run gets its own `session` value, analyse that session separately.

</details>

<details markdown="1">
<summary>Show a solution: analyse.py</summary>

```python
# analyse.py: summarise runs.csv and batches.csv
import pandas as pd

IN_PRICE, OUT_PRICE = 2.00 / 1_000_000, 10.00 / 1_000_000   # Illustrative prices per token

runs = pd.read_csv("runs.csv")
batches = pd.read_csv("batches.csv")
runs = runs[runs["session"] == runs["session"].max()]          # latest session only
batches = batches[batches["session"] == batches["session"].max()]
runs["cost_usd"] = runs["input_tokens"] * IN_PRICE + runs["output_tokens"] * OUT_PRICE

summary = runs.groupby("temperature").agg(
    n=("run", "size"),
    distinct_texts=("text", "nunique"),
    p50_ms=("latency_ms", lambda s: s.quantile(0.50)),
    p95_ms=("latency_ms", lambda s: s.quantile(0.95)),
    max_ms=("latency_ms", "max"),
    mean_out_tokens=("output_tokens", "mean"),
    truncated=("stop_reason", lambda s: int((s == "max_tokens").sum())),
    cost_usd=("cost_usd", "sum"),
)
print(summary.round({"p50_ms": 1, "p95_ms": 1, "mean_out_tokens": 1, "cost_usd": 5}).to_string())

spread = batches.groupby("temperature")["avg_similarity"].agg(["min", "max"])
print("\nSimilarity range across batches:\n", spread.to_string())

check = runs.groupby(["temperature", "batch"])[["input_tokens", "output_tokens"]].sum().sum(axis=1)
reported = batches.set_index(["temperature", "batch"])["total_tokens"]
print("\nToken totals match the API's stats:", bool((check == reported).all()))

print("\nCorrelation of output tokens with latency:",
      round(runs["output_tokens"].corr(runs["latency_ms"]), 2))

slowest = runs.loc[runs["latency_ms"].idxmax()]
print("Slowest run:", slowest[["temperature", "batch", "run", "latency_ms", "output_tokens"]].to_dict())

per_1000 = runs["cost_usd"].mean() * 1000
print(f"\nIllustrative cost per 1,000 requests: ${per_1000:.2f}")
```

On the demo provider you should see one distinct text at temperature 0 and a handful at the other temperatures, no truncation at 200 tokens, token totals that match, and a positive correlation between output tokens and latency. Your exact latencies depend on your machine.

</details>

<details markdown="1">
<summary>Show answers for Part 5</summary>

**Step 18.** On the demo provider with `max_tokens: 200` you should see no truncated runs. With 0 failures in 120 runs, the rule of three gives an upper bound of 3 / 120 = 2.5% at about 95% confidence. That is a bound, not a measurement of zero.

**Step 19.** With `max_tokens: 45` the demo's one-sentence answers often run past the limit, so a noticeable share of runs end with `stop_reason == "max_tokens"`. The exact share varies between sessions; record yours with n.

**Step 20.** Using `math.ceil(math.log(0.05) / math.log(1 - r))`:

| Failure rate per run | Runs needed |
|---|---|
| 5% | 59 |
| 2% | 149 |
| 1% | 299 |

A nightly suite that runs each case 10 times will catch 5% failures only occasionally. Either run the rare-failure checks with more repeats on a schedule, or accept and state the failure rate the suite can detect.

</details>

## Going further

- Add a `seed` column, rerun one temperature with seed 42 twice, and check whether the two sessions produce identical texts on the demo provider. Then explain why that would not be guaranteed on a hosted model (lesson 3.3).
- Replace `avg_similarity` (word overlap) with a semantic similarity measure from lesson 3.5 if you can run an embedding model, and compare how the two measures rank the temperatures.
- Turn your analysis into a pytest check that fails if p95 latency or mean output tokens at the production temperature rise more than 20% above a stored baseline. Think about what n you need for that check to be stable.

## On a real model

*Measured on llama3.2 (3B) via Ollama 0.40.18, 2026-11-27, on a 16 GB laptop with the model already loaded. Results will differ on other models, machines and versions.*

What was run: Parts 1, 2 and 5 of this lab (system prompt "You are a QA mentor. Answer in one sentence.", 3 batches of 10 runs per temperature at `max_tokens` 200, then 3 batches at 0.8 with `max_tokens` 45), once on the demo provider and once on Ollama.

```bash
QA_SHIFT_PROVIDER=ollama QA_SHIFT_PORT=8100 uv run qa-shift
# collect.py with BASE = "http://127.0.0.1:8100"
```

| Measure (30 runs each) | demo | llama3.2 |
|---|---|---|
| Distinct texts at 0.0 / 0.4 / 0.8 / 1.2 | 1 / 6 / 6 / 6 | 1 / 30 / 30 / 30 |
| `avg_similarity` per batch, min-max, at 0.8 | 0.56-0.58 | 0.19-0.26 |
| p50 / p95 `latency_ms` at 0.0 | 316 / 433 | 4,072 / 4,124 |
| p50 / p95 `latency_ms` at 0.8 | 348 / 428 | 4,534 / 4,950 |
| `wall_ms` per batch of 10 | about 700-830 | about 8,000-9,500 |
| Mean output tokens (0.0 to 1.2) | 35-41 | 37-42 |
| Truncated at `max_tokens` 200 | 0 of 120 | 0 of 120 |
| Truncated at `max_tokens` 45 (0.8) | 5 of 30 | 6 of 30 |
| Warnings with `top_p` 0.5 | none | none |

What a tester should learn from the difference:

- **The demo's variance ceiling is an artefact.** It has a few candidate sentences, so distinct texts stop at 6. A real model gives a new text on every run above temperature 0, and only a similarity measure separates the temperatures.
- **Latency is a different quantity.** On the demo, latency is simulated per token, so the output-token correlation is the point. On Ollama each run's `latency_ms` is about 4 s, while a batch of 10 finishes in about 9 s: Ollama serves the parallel playground runs together, so per-run latency mostly measures queueing behind the other nine runs, not generation speed. Compare `wall_ms` with `avg_latency_ms` (step 17) before drawing any conclusion.
- **The truncation rate is similar, the cause is not.** About one run in five hits `max_tokens: 45` on both, but on the real model it depends on how long this model likes its "one sentence" to be. Re-measure it whenever the model or prompt changes.
