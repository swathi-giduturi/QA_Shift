import json
import sys
from pathlib import Path

import httpx

from generation_checks import citation_precision, claims, faithfulness
from measure_retrieval import load_golden, score_query

BASE = "http://127.0.0.1:8000"
NOT_COVERED = ("does not cover", "not covered", "rather not guess", "can only help")
M34 = ("m3", "m4")


def is_fragment(sentence: str) -> bool:
    s = sentence.strip()
    return not s[:1].isupper() or not s.endswith((".", "?", "!")) or len(s.split()) < 5


def retrieval(client: httpx.Client, golden: list[dict]) -> dict:
    rows = [score_query(client, g) for g in golden if g["relevant_lessons"]]
    area = [r for r, g in zip(rows, (g for g in golden if g["relevant_lessons"]))
            if any(x.startswith(M34) for x in g["relevant_lessons"])]
    mean = lambda rs, k: round(sum(r[k] for r in rs) / len(rs), 3)  # noqa: E731
    return {"rows": rows, "index": rows[0]["index"], "recall@5": mean(rows, "r@5"),
            "hit@5": mean(rows, "hit@5"), "mrr": mean(rows, "rr"),
            "m3m4_hit@5": mean(area, "hit@5"), "m3m4_n": len(area)}


def generation(client: httpx.Client, golden: list[dict]) -> dict:
    faith, cite, refused, unfaithful, sentences = [], [], 0, [], []
    for g in (g for g in golden if g["relevant_lessons"]):
        reply = client.post("/api/course-tutor/ask", json={"question": g["query"], "k": 4}).json()
        if reply["refused"]:
            refused += 1
            continue
        f = faithfulness(reply["answer"], reply["contexts"])
        if f is None:
            continue
        faith.append(f)
        cite.append(citation_precision(reply["answer"], reply["sources"], reply["contexts"]))
        sentences += claims(reply["answer"])
        if f < 1.0:
            unfaithful.append(g["id"])
    no_answer = []
    for g in (g for g in golden if not g["relevant_lessons"]):
        reply = client.post("/api/course-tutor/ask", json={"question": g["query"], "k": 4}).json()
        ok = reply["refused"] or any(p in reply["answer"].lower() for p in NOT_COVERED)
        no_answer.append(f"{g['id']}={'ok' if ok else 'ANSWERED'}")
    return {"answered": len(faith), "refused": refused,
            "faithfulness": round(sum(faith) / len(faith), 3),
            "citation_precision": round(sum(cite) / len(cite), 3),
            "fragment_rate": round(sum(map(is_fragment, sentences)) / len(sentences), 3),
            "unfaithful": unfaithful, "no_answer": no_answer}


def main(client: httpx.Client) -> dict:
    golden = load_golden()
    r, g = retrieval(client, golden), generation(client, golden)
    misses = [row["id"] for row in r["rows"] if not row["hit@5"]]
    print(f"index        {r['index']}")
    print(f"retrieval    hit@5={r['hit@5']} recall@5={r['recall@5']} MRR={r['mrr']} "
          f"m3/m4 hit@5={r['m3m4_hit@5']} (n={r['m3m4_n']})")
    print(f"misses       {misses}")
    print(f"generation   answered={g['answered']} refused={g['refused']} "
          f"faithfulness={g['faithfulness']} citation_precision={g['citation_precision']} "
          f"fragment_rate={g['fragment_rate']}")
    print(f"unfaithful   {g['unfaithful']}")
    print(f"no-answer    {g['no_answer']}")
    return {"retrieval": {k: v for k, v in r.items() if k != "rows"}, "generation": g,
            "rows": r["rows"]}


if __name__ == "__main__":
    with httpx.Client(base_url=BASE, timeout=60) as c:
        print("lab_bugs:", c.get("/api/health").json()["lab_bugs"])
        result = main(c)
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "run.json")
    out.write_text(json.dumps(result, indent=2))
    print(f"saved {out}")
