# judge_agreement.py
import json
import math
import sys
from collections import Counter
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8000"


def cohens_kappa(a: list[str], b: list[str]) -> float:
    n = len(a)
    observed = sum(x == y for x, y in zip(a, b)) / n
    chance = sum((a.count(lab) / n) * (b.count(lab) / n) for lab in set(a) | set(b))
    return 1.0 if chance == 1 else (observed - chance) / (1 - chance)


def wilson_interval(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return max(0.0, centre - half), min(1.0, centre + half)


def run(client: httpx.Client, rows: list[dict], use_reference: bool = True) -> list[dict]:
    results = []
    for r in rows:
        body = {"question": r["question"], "answer": r["answer"], "rubric": r["rubric"]}
        if use_reference:
            body["reference"] = r["reference"]
        verdict = client.post("/api/judge", json=body).json()
        results.append({"id": r["id"], "human": r["human"], "score": verdict["score"],
                        "trace_id": verdict["meta"]["trace_id"]})
    return results


def report(results: list[dict], pass_line: int = 4) -> None:
    human = [r["human"] for r in results]
    judge = ["PASS" if r["score"] >= pass_line else "FAIL" for r in results]
    agree = sum(h == j for h, j in zip(human, judge))
    lo, hi = wilson_interval(agree, len(results))
    print(f"pass line {pass_line}: accuracy {agree}/{len(results)} = {agree / len(results):.0%} "
          f"(95% CI {lo:.0%} to {hi:.0%}), kappa {cohens_kappa(human, judge):+.2f}")
    for r, j in zip(results, judge):
        if j != r["human"]:
            print(f"   {r['id']}: human={r['human']} judge={j} score={r['score']} trace={r['trace_id']}")


def main(client: httpx.Client, path: str = "judge_gold.jsonl") -> None:
    rows = [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]
    unlabelled = [r["id"] for r in rows if r["human"] not in ("PASS", "FAIL")]
    if unlabelled:
        sys.exit(f"label these first: {unlabelled}")
    print("lab bugs:", client.get("/api/health").json()["lab_bugs"])
    results = run(client, rows)
    for label in ("PASS", "FAIL"):
        scores = Counter(r["score"] for r in results if r["human"] == label)
        print(f"judge scores for human {label}: {dict(sorted(scores.items()))}")
    report(results, pass_line=4)
    report(results, pass_line=5)


if __name__ == "__main__":
    with httpx.Client(base_url=BASE, timeout=60) as c:
        main(c)
