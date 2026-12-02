In this lab you measure an LLM feature instead of eyeballing it: how much the output varies, how similar runs are, how long calls take and how many tokens they use, across sampling settings. You will log every run to a CSV so the numbers can be compared later, which is the habit every eval suite in Phase 2 builds on.

Everything works with the built-in `demo` provider. If you have Ollama or a hosted API configured, run the lab a second time against it and compare.

## Setup

Start QA Shift in one terminal:

```bash
uv run qa-shift
```

Check which provider is active:

```bash
curl -s http://127.0.0.1:8000/api/health
```

Note `provider` and `model`. They go in your results.

<div class="exercise lab" markdown="1">
### Lab 4 · 120 min

**Part 1: by hand in the Playground (20 min)**

1. Open the Playground page. System prompt: "You are a QA mentor. Answer in one sentence." Prompt: "Give one tip for testing a chatbot."
2. Run 5 times at temperature 0.0, then 0.7, then 1.2. Note `distinct_outputs`, `avg_similarity` and `avg_latency_ms` each time.
3. Write down any warnings the Playground shows.

**Part 2: script it (50 min)**

4. Create `variance_lab.py`. For each temperature in `[0.0, 0.7, 1.2]`, call `POST /api/playground/run` with `runs: 10`. That is 30 runs in total; a sample of at least 20 is enough to see patterns.
5. Append one CSV row per run to `runs.csv` with: timestamp, provider, model, temperature, run number, latency_ms, input_tokens, output_tokens, output text.
6. Append one row per batch to `batches.csv` with: temperature, distinct_outputs, avg_similarity, avg_latency_ms, total_tokens, and the warnings joined by `;`.
7. Use a timeout on every HTTP call and fail with a clear message if the app is not running.

**Part 3: analyse (30 min)**

8. Load `runs.csv` with pandas. Group by temperature and show mean and max latency, mean output tokens and the number of unique outputs.
9. Find the run with the highest latency. Is it an outlier or typical?
10. Write a short findings note: how variance changed with temperature, whether any setting was ignored (check the warnings), and what you would put in a test plan.

**Part 4 (optional): compare providers (20 min)**

11. Restart QA Shift with another provider (see the README) and rerun the script. Compare the two `batches.csv` files. Do not draw conclusions about a provider from one small run; note what you would need to measure properly.

**Done when**

- `runs.csv` has at least 20 rows and `batches.csv` has one row per temperature.
- Your findings note answers the three questions in step 10.
- Your script and CSVs are committed to your lab repo.
</div>

## Hints

- The response body is described in `docs/API.md` under Playground.
- `avg_similarity` close to 1.0 means the runs said nearly the same words.
- `est_cost_usd` is 0 for the demo and local providers; record it anyway so your script works for hosted APIs too.

<details markdown="1">
<summary>Show a solution</summary>

```python
# variance_lab.py
import csv
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests

BASE = "http://127.0.0.1:8000"
SYSTEM = "You are a QA mentor. Answer in one sentence."
PROMPT = "Give one tip for testing a chatbot."
TEMPERATURES = [0.0, 0.7, 1.2]
RUNS = 10


def post(path: str, body: dict) -> dict:
    try:
        r = requests.post(f"{BASE}{path}", json=body, timeout=120)
    except requests.ConnectionError:
        sys.exit("QA Shift is not running. Start it with: uv run qa-shift")
    r.raise_for_status()
    return r.json()


def append(path: str, row: dict) -> None:
    file = Path(path)
    new = not file.exists()
    with file.open("a", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(row))
        if new:
            writer.writeheader()
        writer.writerow(row)


def main() -> None:
    health = requests.get(f"{BASE}/api/health", timeout=10).json()
    for temp in TEMPERATURES:
        result = post("/api/playground/run", {
            "system": SYSTEM, "prompt": PROMPT, "temperature": temp,
            "top_p": None, "max_tokens": 120, "seed": None, "runs": RUNS,
        })
        now = datetime.now(timezone.utc).isoformat()
        for i, run in enumerate(result["runs"], start=1):
            append("runs.csv", {
                "timestamp": now, "provider": health["provider"], "model": health["model"],
                "temperature": temp, "run": i, "latency_ms": run["latency_ms"],
                "input_tokens": run["input_tokens"], "output_tokens": run["output_tokens"],
                "text": run["text"],
            })
        stats = result["stats"]
        append("batches.csv", {
            "temperature": temp, "distinct_outputs": stats["distinct_outputs"],
            "avg_similarity": stats["avg_similarity"], "avg_latency_ms": stats["avg_latency_ms"],
            "total_tokens": stats["total_tokens"], "warnings": ";".join(result["warnings"]),
        })
        print(f"temp={temp}: {stats['distinct_outputs']} distinct, similarity {stats['avg_similarity']}")


if __name__ == "__main__":
    main()
```

```python
# analyse.py
import pandas as pd

runs = pd.read_csv("runs.csv")
summary = runs.groupby("temperature").agg(
    mean_latency=("latency_ms", "mean"),
    max_latency=("latency_ms", "max"),
    mean_output_tokens=("output_tokens", "mean"),
    unique_outputs=("text", "nunique"),
)
print(summary)
print(runs.loc[runs["latency_ms"].idxmax(), ["temperature", "run", "latency_ms"]])
```

</details>
