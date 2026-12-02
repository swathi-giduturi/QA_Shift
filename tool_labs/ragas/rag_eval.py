"""RAGAS metrics for the course tutor (/api/course-tutor/ask) on the retrieval golden set.

Two kinds of metric:

- Retrieval, deterministic (no model): RAGAS `IDBasedContextPrecision` and
  `IDBasedContextRecall`. The ids are lesson ids: what the app retrieved (`contexts[].lesson_id`)
  against `relevant_lessons` in content/datasets/retrieval_golden.jsonl.
- Faithfulness, model-graded: RAGAS `Faithfulness` splits the answer into statements and asks
  the judge whether each one is supported by the retrieved contexts. The judge is a local
  Ollama model reached through its OpenAI-compatible API, with JSON-schema constrained output
  (instructor's JSON_SCHEMA mode), which a 3B model needs to return valid structures.

    uv run python -m tool_labs.ragas.rag_eval --faithfulness 5
"""

from __future__ import annotations

import argparse
import asyncio
import math
import os
import statistics
import time
import warnings
from typing import Any

os.environ.setdefault("RAGAS_DO_NOT_TRACK", "true")  # no usage analytics

from tool_labs._common import judge_model, load_jsonl, ollama_openai_url, post


def ask(query: str, k: int = 4, base_url: str | None = None) -> dict[str, Any]:
    return post("/api/course-tutor/ask", {"question": query, "k": k}, base_url=base_url)


def local_judge():
    """A RAGAS LLM backed by Ollama's OpenAI-compatible endpoint (placeholder key)."""
    import instructor
    from openai import AsyncOpenAI
    from ragas.llms import llm_factory

    client = AsyncOpenAI(base_url=ollama_openai_url(), api_key="ollama")
    return llm_factory(judge_model(), client=client, mode=instructor.Mode.JSON_SCHEMA,
                       temperature=0)


async def score_retrieval(sample: dict[str, Any], reply: dict[str, Any]) -> dict[str, float]:
    """ID-based precision and recall; NaN for a no-answer sample (no relevant lessons)."""
    from ragas import SingleTurnSample
    from ragas.metrics import IDBasedContextPrecision, IDBasedContextRecall

    if not sample["relevant_lessons"]:
        return {"context_precision": math.nan, "context_recall": math.nan}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        s = SingleTurnSample(user_input=sample["query"], response=reply["answer"],
                             retrieved_context_ids=[c["lesson_id"] for c in reply["contexts"]],
                             reference_context_ids=sample["relevant_lessons"])
        precision = await IDBasedContextPrecision().single_turn_ascore(s)
        recall = await IDBasedContextRecall().single_turn_ascore(s)
    return {"context_precision": float(precision), "context_recall": float(recall)}


async def score_faithfulness(metric, sample: dict[str, Any], reply: dict[str, Any]) -> float:
    if reply.get("refused") or not reply.get("contexts"):
        return math.nan
    result = await metric.ascore(user_input=sample["query"], response=reply["answer"],
                                 retrieved_contexts=[c["text"] for c in reply["contexts"]])
    return float(result.value)


async def evaluate(base_url: str | None = None, limit: int | None = None,
                   faithfulness: int = 0, k: int = 4) -> dict[str, Any]:
    """Retrieval metrics on `limit` golden samples (all by default); faithfulness on the
    first `faithfulness` of them (0 = no model calls)."""
    t0 = time.perf_counter()
    golden = load_jsonl("retrieval_golden.jsonl")[:limit]
    faith_metric = None
    if faithfulness:
        from ragas.metrics.collections import Faithfulness

        faith_metric = Faithfulness(llm=local_judge())
    rows = []
    for i, sample in enumerate(golden):
        reply = ask(sample["query"], k, base_url)
        row = {"id": sample["id"], "retrieved": [c["lesson_id"] for c in reply["contexts"]],
               "relevant": sample["relevant_lessons"], **await score_retrieval(sample, reply)}
        if faith_metric is not None and i < faithfulness:
            row["faithfulness"] = await score_faithfulness(faith_metric, sample, reply)
        rows.append(row)

    def mean(key: str) -> float | None:
        vals = [r[key] for r in rows if key in r and not math.isnan(r[key])]
        return round(statistics.fmean(vals), 3) if vals else None

    return {"samples": len(rows), "rows": rows, "context_precision": mean("context_precision"),
            "context_recall": mean("context_recall"), "faithfulness": mean("faithfulness"),
            "seconds": round(time.perf_counter() - t0, 1)}


def print_report(result: dict[str, Any]) -> None:
    print(f"RAGAS on /api/course-tutor/ask: {result['samples']} golden samples "
          f"({result['seconds']} s)")
    print(f"  mean IDBasedContextPrecision {result['context_precision']}")
    print(f"  mean IDBasedContextRecall    {result['context_recall']}")
    if result["faithfulness"] is not None:
        print(f"  mean Faithfulness            {result['faithfulness']} "
              f"(on {sum('faithfulness' in r for r in result['rows'])} samples)")
    skipped = sum(math.isnan(r["context_recall"]) for r in result["rows"])
    if skipped:
        print(f"  ({skipped} no-answer samples have no relevant lessons and are left out of the means)")
    misses = [r for r in result["rows"] if r["context_recall"] < 1.0]
    for r in misses[:8]:
        print(f"  recall miss {r['id']}: wanted {r['relevant']}, got {r['retrieved']}")
    if len(misses) > 8:
        print(f"  ... {len(misses) - 8} more recall misses")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="RAGAS retrieval and faithfulness metrics for QA Shift")
    ap.add_argument("--limit", type=int, default=None, help="golden samples to use (default all)")
    ap.add_argument("--faithfulness", type=int, default=3,
                    help="samples to score for faithfulness with the Ollama judge (0 = none)")
    ap.add_argument("-k", type=int, default=4, help="contexts to retrieve per question")
    args = ap.parse_args(argv)
    print_report(asyncio.run(evaluate(limit=args.limit, faithfulness=args.faithfulness, k=args.k)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
