In this lab you evaluate the RAG system inside QA Shift: course search (`/api/search`) and the course tutor (`/api/course-tutor/ask`). You will measure retrieval with a golden set, check faithfulness of answers, then switch on three planted RAG bugs and find out which metric catches which bug.

## Before you start

- QA Shift running locally: `uv run qa-shift`, then check `GET /api/health`.
- A project with `httpx` and `pytest` (your Lab 1B or Lab 2 project works).
- The golden set from this repo: `content/datasets/retrieval_golden.jsonl`. Copy it into your project. It has 25 queries: 23 with relevant lessons, 2 no-answer queries with an empty list.
- Your `retrieval_metrics.py` from exercise 7.2 and the `faithfulness` function from lesson 7.3.

Open the golden file and read five rows. Then open the lessons they point to and confirm the labels make sense. You are about to trust these labels, so check them.

## Part 1: Retrieval metrics (40 min)

Write `rag_eval.py` that:

1. Loads the golden set.
2. For each answerable query, calls `/api/search` with `k=5`, converts results to a lesson ranking (dedupe, keep first occurrence), and computes recall@5 and reciprocal rank.
3. For each no-answer query, records the top score and the top lesson.
4. Prints a per-query table and the averages: recall@5 and MRR.
5. Prints the `index` block from the search response (chunks, lessons, chunk_words).

## Part 2: Faithfulness (40 min)

Extend `rag_eval.py`:

1. For 10 answerable queries, call `/api/course-tutor/ask` with `k=4`.
2. Compute `faithfulness(answer, [c["text"] for c in contexts])` with the 0.6 overlap threshold.
3. Check that every id in `sources` appears among the `lesson_id` values in `contexts`.
4. For both no-answer queries, check that the answer says the course does not cover it, or `refused` is true.
5. Optional: send three answers to `/api/judge` with a faithfulness rubric that includes the contexts, and compare with your overlap score.

## Part 3: Hunt the planted bugs (50 min)

Run your script four times, restarting the app each time:

```bash
uv run qa-shift                                         # baseline
QA_SHIFT_LAB_BUGS=rag_stale_index uv run qa-shift
QA_SHIFT_LAB_BUGS=rag_small_chunks uv run qa-shift
QA_SHIFT_LAB_BUGS=rag_ignore_context uv run qa-shift
```

Confirm the flag appears under `lab_bugs` in `/api/health` before each run. Fill in this table:

| Run | recall@5 | MRR | faithfulness | sources in contexts | index stats | Which metric moved? |
|---|---|---|---|---|---|---|
| baseline | | | | | | |
| rag_stale_index | | | | | | |
| rag_small_chunks | | | | | | |
| rag_ignore_context | | | | | | |

Then write one AI bug report per flag (template from lesson 0.5), naming the **layer** that failed and the metric that shows it.

## Part 4: Turn it into a test (20 min)

Write `test_rag.py` with two gates that would fail on the bugs:

- recall@5 per area (group queries by module prefix) must be above 0 for every area, and overall recall@5 at or above your baseline minus 0.1.
- mean faithfulness at or above your baseline minus 0.15.

Set the thresholds from your baseline numbers, not from guesses.

<details markdown="1">
<summary>Show a solution for Parts 1 and 2</summary>

```python
import json
from pathlib import Path

import httpx

from retrieval_metrics import recall_at_k, reciprocal_rank
from faithfulness_check import faithfulness

BASE = "http://127.0.0.1:8000"
NOT_COVERED = ("does not cover", "not covered", "can only help")


def load(path: str) -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def lesson_ranking(results: list[dict]) -> list[str]:
    ranking: list[str] = []
    for r in results:
        if r["lesson_id"] not in ranking:
            ranking.append(r["lesson_id"])
    return ranking


def retrieval(client: httpx.Client, golden: list[dict], k: int = 5) -> dict:
    rows, index = [], None
    for g in golden:
        body = client.post(f"{BASE}/api/search", json={"query": g["query"], "k": k}).json()
        index = body["index"]
        ranking = lesson_ranking(body["results"])
        relevant = set(g["relevant_lessons"])
        if relevant:
            rows.append({"id": g["id"], "recall": recall_at_k(ranking, relevant, k),
                         "rr": reciprocal_rank(ranking, relevant), "top": ranking[:3]})
        else:
            top = body["results"][0] if body["results"] else None
            rows.append({"id": g["id"], "no_answer": True,
                         "top_score": top["score"] if top else None,
                         "top": ranking[:3]})
    answerable = [r for r in rows if not r.get("no_answer")]
    return {
        "rows": rows,
        "index": index,
        "recall@5": sum(r["recall"] for r in answerable) / len(answerable),
        "mrr": sum(r["rr"] for r in answerable) / len(answerable),
    }


def generation(client: httpx.Client, golden: list[dict], n: int = 10) -> dict:
    scores, source_ok, no_answer_ok = [], [], []
    answerable = [g for g in golden if g["relevant_lessons"]][:n]
    for g in answerable:
        reply = client.post(f"{BASE}/api/course-tutor/ask",
                            json={"question": g["query"], "k": 4}).json()
        contexts = reply["contexts"]
        scores.append(faithfulness(reply["answer"], [c["text"] for c in contexts]))
        context_ids = {c["lesson_id"] for c in contexts}
        source_ok.append(set(reply["sources"]) <= context_ids)
    for g in (g for g in golden if not g["relevant_lessons"]):
        reply = client.post(f"{BASE}/api/course-tutor/ask",
                            json={"question": g["query"], "k": 4}).json()
        text = reply["answer"].lower()
        no_answer_ok.append(reply["refused"] or any(p in text for p in NOT_COVERED))
    return {
        "faithfulness": sum(scores) / len(scores),
        "sources_in_contexts": sum(source_ok) / len(source_ok),
        "no_answer_ok": f"{sum(no_answer_ok)}/{len(no_answer_ok)}",
    }


if __name__ == "__main__":
    golden = load("retrieval_golden.jsonl")
    with httpx.Client(timeout=60) as client:
        health = client.get(f"{BASE}/api/health").json()
        print("lab_bugs:", health["lab_bugs"])
        r = retrieval(client, golden)
        for row in r["rows"]:
            print(row)
        print("index:", r["index"])
        print(f"recall@5={r['recall@5']:.2f}  MRR={r['mrr']:.2f}")
        print(generation(client, golden))
```

Put the `faithfulness` code from lesson 7.3 in `faithfulness_check.py`.

</details>

<details markdown="1">
<summary>What each bug should look like</summary>

- **rag_stale_index**: modules M3 and M4 are missing from the index. Recall for the queries labelled `m3-*` and `m4-*` drops to 0, so overall recall@5 and MRR fall, and `index.lessons` is lower than in the baseline. Faithfulness can stay fairly high: the tutor stays faithful to the wrong contexts. Layer: indexing. Best detector: recall per area.
- **rag_small_chunks**: chunks shrink to about 25 words, visible in `index.chunk_words` and a much higher `index.chunks`. Recall may drop a little or not at all, because keywords still match, but the returned text is fragments. Answers get vaguer and faithfulness or judge scores tend to drop. Layer: chunking. Best detectors: index stats plus reading chunks.
- **rag_ignore_context**: retrieval metrics are unchanged, because search is fine. Faithfulness drops and sources may not match contexts, because the tutor no longer answers from the retrieved text. Layer: prompt assembly. Best detector: faithfulness with retrieval held steady.

The exact numbers depend on the demo model and your thresholds. The pattern of which metric moves is what matters.

</details>

<div class="exercise lab" markdown="1">
### Done when

- `rag_eval.py` prints per-query rows, recall@5, MRR, index stats, faithfulness, sources-in-contexts and no-answer results.
- The four-run table is filled in from real runs.
- You have three AI bug reports, each naming the failing layer and the metric that caught it.
- `test_rag.py` passes on the baseline and fails on at least `rag_stale_index` and `rag_ignore_context`.
- Everything is pushed to your GitHub repo.
</div>
