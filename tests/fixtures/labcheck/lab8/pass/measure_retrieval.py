import json
from collections import defaultdict
from pathlib import Path

import httpx

from retrieval_metrics import (dedupe, hit_rate_at_k, ndcg_at_k, precision_at_k,
                               recall_at_k, reciprocal_rank)

BASE = "http://127.0.0.1:8000"
K = 5


def load_golden(path: str = "retrieval_golden.jsonl") -> list[dict]:
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def slices(row: dict) -> list[str]:
    area = row["relevant_lessons"][0].split("-")[0]           # "m1b-l13" -> "m1b"
    style = "paraphrase" if row["id"].startswith("para-") else "direct"
    return [f"area={area}", f"style={style}"]


def score_query(client: httpx.Client, row: dict) -> dict:
    body = client.post("/api/search", json={"query": row["query"], "k": K}).json()
    chunk_lessons = [r["lesson_id"] for r in body["results"]]   # one entry per chunk
    ranking = dedupe(chunk_lessons)                              # one entry per lesson
    relevant = set(row["relevant_lessons"])
    return {
        "id": row["id"],
        "slices": slices(row),
        "p@5": precision_at_k(chunk_lessons, relevant, K),       # share of the 5 chunks
        "r@5": recall_at_k(ranking, relevant, K),
        "hit@5": hit_rate_at_k(ranking, relevant, K),
        "rr": reciprocal_rank(ranking, relevant),
        "ndcg@5": ndcg_at_k(ranking, relevant, K),
        "top": ranking[:3],
        "index": body["index"],
    }


def mean(rows: list[dict], key: str) -> float:
    return sum(r[key] for r in rows) / len(rows)


def report(rows: list[dict]) -> None:
    keys = ["p@5", "r@5", "hit@5", "rr", "ndcg@5"]
    for r in rows:
        flag = "" if r["hit@5"] else "  <-- MISS"
        print(f"{r['id']:24} " + " ".join(f"{r[k]:.2f}" for k in keys) + f"  {r['top']}{flag}")
    print(f"\n{'ALL':18} n={len(rows):2} " + " ".join(f"{k}={mean(rows, k):.3f}" for k in keys))
    groups: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        for s in r["slices"]:
            groups[s].append(r)
    for name in sorted(groups):
        g = groups[name]
        print(f"{name:18} n={len(g):2} " + " ".join(f"{k}={mean(g, k):.3f}" for k in keys))
    print("index:", rows[0]["index"])


def main(client: httpx.Client) -> list[dict]:
    golden = load_golden()
    rows = [score_query(client, g) for g in golden if g["relevant_lessons"]]
    report(rows)
    return rows


if __name__ == "__main__":
    with httpx.Client(base_url=BASE, timeout=30) as c:
        main(c)
