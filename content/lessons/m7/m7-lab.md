<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Evaluate a RAG system from both ends: first the retrieval component, then the full tutor pipeline. Measure a healthy baseline before you change anything.
- Attribute each failure to a layer with the metric that proves it. A bug report should name the failing layer, the metric that moved and the metric that did not.
- Check a set of no-answer queries, because a RAG tutor should not invent an answer when the course has none.
- Set your gate thresholds from your own baseline, not from a number you would like to hit.
- Keep a run as a saved JSON file, so you can compare runs later.

**Do this now:** Start QA Shift with `uv run qa-shift` and check `GET http://127.0.0.1:8000/api/health`. Find the `search_index` block and write down its `chunks`, `lessons` and `chunk_words` values. These are the numbers your later runs should be compared against.
</div>

In this lab you evaluate the RAG system inside QA Shift from both ends: course search (`/api/search`) as a retrieval component, and the course tutor (`/api/course-tutor/ask`) as the full pipeline. You measure a baseline, then switch on three planted RAG bugs one at a time and find out which metric catches which bug. You finish with a regression suite that passes on the healthy app and fails on every bug, and a short eval report.

By the end of this lab you can:

- Compute recall@5, hit rate and MRR for a golden set against a live search API, overall and per slice
- Check faithfulness, citation precision, refusals and no-answer behaviour of a RAG tutor
- Attribute each planted bug to a layer, with the metric that proves it
- Gate a RAG system with tests set from your own baseline

**Time:** about 150 minutes: 15 setup, 35 retrieval, 35 generation, 45 bug hunt, 20 gates and report.

## Before you start (15 min)

- QA Shift running locally: `uv run qa-shift`, then check `GET http://127.0.0.1:8000/api/health`. It shows `lab_bugs` and a `search_index` block with `chunks`, `lessons` and `chunk_words`.
- A Python project with `httpx` and `pytest`. Your Lab 1B or Lab 2 project works. Create a folder `rag_lab/` in it.
- Copy these into `rag_lab/`:
  - `content/datasets/retrieval_golden.jsonl` from the QA Shift repository: 36 queries, 34 answerable and 2 no-answer. Ids that start with `para-` are paraphrases.
  - `retrieval_metrics.py` and `measure_retrieval.py` from lesson 7.2 (sections 2.5 and 5.2).
  - `generation_checks.py` from lesson 7.3 (section 2.6).

**Check the labels before you trust them.** Open the golden file, pick five rows, including one `para-` row and one with two relevant lessons, and open the lessons they point to. For each, write one line: does the lesson answer the query? Lesson 7.2 explained why a golden set is test code with its own bugs. If you find a label you disagree with, keep it for now and note it: you will need that note when you read the misses.

<div class="callout tip" markdown="1">
**Rule of thumb.** Every number in this lab depends on the course content, because every lesson is in the index. Your numbers will not match the expected ones exactly. The pattern of which metric moves for which bug is what must match.
</div>

## Part 1: Retrieval metrics (35 min)

1. Run lesson 7.2's script against your baseline app: `uv run python measure_retrieval.py`. Save the output.
2. From the output, record overall hit@5, recall@5 and MRR, and the hit@5 and MRR of the slices `area=m3`, `area=m4`, `style=direct` and `style=paraphrase`, each with its slice size.
3. List the queries marked `MISS`. For each, open the top result and the labelled lesson and write a verdict: **retriever bug** (the lesson answers the query and search missed it), **label bug** (the label is wrong or incomplete) or **ambiguous query**. One sentence of evidence each.
4. Record the `index` block. You will compare it in Part 3.
5. Answer in your notes: what is the gap between the direct and paraphrase slices for MRR, and is the paraphrase slice large enough to quote that gap with confidence?

**Checkpoint.** You have a baseline table, a verdict for every miss, and the index stats. If every query is a hit, check that you are scoring lesson ids, not chunk ids, against `relevant_lessons`.

## Part 2: Generation metrics (35 min)

Write `rag_eval.py`, a single script that produces everything for one run. It should:

1. Reuse `score_query` from `measure_retrieval.py` for the retrieval half, and add the hit rate of the queries labelled with an M3 or M4 lesson (any relevant lesson starting with `m3` or `m4`).
2. For every answerable query, call `/api/course-tutor/ask` with `k=4`. Count refusals separately. For answers that are not refused, compute `faithfulness` and `citation_precision` from lesson 7.3, and collect the answer's claims.
3. Compute a **fragment rate**: the share of answer sentences that do not start with a capital letter, do not end with `.`, `?` or `!`, or have fewer than five words. Lesson 7.4 explained why faithfulness alone cannot see chunking bugs.
4. For both no-answer queries, check that the tutor refused or said the material does not cover it. The demo tutor's wording is "The course material I found does not cover that, so I would rather not guess." Match on a few phrases, not on the full sentence, so a reworded refusal still passes.
5. Print one compact block per run and save the full result as JSON (`run.json` by default, or a file name given on the command line), so runs can be compared later.

Run it on the baseline and record: answered, refused, faithfulness, citation precision, fragment rate, and the no-answer results.

Then answer two questions in your notes:

- Citation precision is below 1.0 even on the healthy app. What does that mean for a user who opens every listed source?
- One no-answer query is handled badly on the healthy app. Which one, which layer owns that failure, and why does a retrieval score threshold not fix it? (Lesson 7.2, section 5.4.)

**Optional, if you finished early:** send five answers to `/api/judge` with the rubric "Every claim in the answer is supported by the reference context." and the joined contexts as `reference`. Compare the judge's pass or fail with your overlap faithfulness. Remember that the demo judge is weak on purpose (Lab 6).

## Part 3: Hunt the planted bugs (45 min)

Run `rag_eval.py` four times, restarting the app each time with a different flag:

```bash
uv run qa-shift                                          # baseline
QA_SHIFT_LAB_BUGS=rag_stale_index uv run qa-shift
QA_SHIFT_LAB_BUGS=rag_small_chunks uv run qa-shift
QA_SHIFT_LAB_BUGS=rag_ignore_context uv run qa-shift
```

Before each run, confirm the flag is listed under `lab_bugs` in `/api/health`. A run against the wrong configuration is the most common way to waste this part. Save each run under its own name (`baseline.json`, `stale.json`, `small.json`, `ignore.json`).

Fill in this table from your runs:

| Run | index lessons / chunks / chunk_words | hit@5 | MRR | M3/M4 hit@5 | answered / refused | faithfulness | citation precision | fragment rate | no-answer |
|---|---|---|---|---|---|---|---|---|---|
| baseline | | | | | | | | | |
| rag_stale_index | | | | | | | | | |
| rag_small_chunks | | | | | | | | | |
| rag_ignore_context | | | | | | | | | |

Then fill in the attribution table. For each bug, name the layer and the metric that catches it most clearly, and the metrics that **do not** move:

| Bug | Layer | Catches it | Blind to it |
|---|---|---|---|
| rag_stale_index | | | |
| rag_small_chunks | | | |
| rag_ignore_context | | | |

Finally, compare the baseline and small-chunk runs **query by query**: which queries lost their hit, which gained one? Lesson 7.5's comparison script works if you point it at the `rows` in your saved JSON. Explain why the change in the average understates the change in behaviour.

Write one AI bug report per flag using the template from lesson 0.5. Each report must name the failing **layer**, include the metric that moved with its baseline and buggy values, list two or three example queries, and say which metric did **not** move and why that matters.

## Part 4: Turn it into a regression suite (15 min)

Write `test_rag.py` that runs `rag_eval.main` once in a module-scoped fixture and gates on:

- the index: `chunk_words` is 120 and `lessons` is at least your baseline count;
- every area of the golden set has at least one hit;
- overall hit@5 is at least your baseline minus about two queries' worth;
- faithfulness is at least 0.9;
- at most one answerable question is refused;
- the fragment rate is at most your baseline plus 0.15.

Set every threshold from **your** baseline numbers, written as constants at the top of the file with a comment saying where they came from. Run the suite against all four configurations. It must pass on the baseline and fail on each bug, and each failure message must be good enough to paste into a bug report.

## Part 5: The report (5 min)

Write a one-page eval report using the layout from lesson 7.5, section 3.2: header (date, app version, provider and model, prompt version, index stats, golden set, lab bugs), retrieval section with slices, generation section, no-answer line, and a "top issues" list where every issue names a layer. Produce it for the baseline run, and add one line per bug run summarising what moved.

## Solutions

Try each part before opening these.

<details markdown="1">
<summary>Show a solution for rag_eval.py (Parts 1 and 2)</summary>

```python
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
```

Note that `main` takes the client as a parameter. The test suite in Part 4 reuses it, and the same code could run against an in-process test client.

</details>

<details markdown="1">
<summary>Show a solution for test_rag.py (Part 4)</summary>

```python
import contextlib
import io

import httpx
import pytest

import rag_eval

# Fill these from your own baseline run of rag_eval.py, not from the lab text.
BASELINE = {"lessons": 64, "hit@5": 0.85, "fragment_rate": 0.14}


@pytest.fixture(scope="module")
def run() -> dict:
    with httpx.Client(base_url=rag_eval.BASE, timeout=60) as client:
        with contextlib.redirect_stdout(io.StringIO()):
            return rag_eval.main(client)


def test_index_is_complete(run):
    index = run["retrieval"]["index"]
    assert index["chunk_words"] == 120, f"chunking changed: {index}"
    assert index["lessons"] >= BASELINE["lessons"], f"lessons missing from index: {index}"


def test_every_area_is_findable(run):
    areas: dict[str, float] = {}
    for row in run["rows"]:
        area = row["slices"][0]
        areas[area] = areas.get(area, 0) + row["hit@5"]
    dead = sorted(a for a, hits in areas.items() if hits == 0)
    assert not dead, f"areas with no hits: {dead}"


def test_overall_hit_rate_holds(run):
    assert run["retrieval"]["hit@5"] >= BASELINE["hit@5"] - 0.06


def test_answers_are_faithful(run):
    gen = run["generation"]
    assert gen["faithfulness"] >= 0.9, f"faithfulness {gen['faithfulness']}: {gen['unfaithful']}"


def test_answerable_questions_are_not_refused(run):
    assert run["generation"]["refused"] <= 1


def test_answers_are_not_fragments(run):
    assert run["generation"]["fragment_rate"] <= BASELINE["fragment_rate"] + 0.15
```

When this lab was written, this suite gave:

| Run | Result | Failing tests |
|---|---|---|
| baseline | 6 passed | none |
| rag_stale_index | 3 failed | index complete, every area findable, overall hit rate |
| rag_small_chunks | 2 failed | index complete (chunk_words), fragments |
| rag_ignore_context | 2 failed | faithful, not refused |

Each bug fails a different subset. That is the sign of a suite whose checks each have a job. The no-answer failure is deliberately not gated here, because it fails on the healthy app: track it as a known bug with an `xfail` test (lesson 1.15) rather than letting it turn the suite red forever.

</details>

<details markdown="1">
<summary>Show what each bug should look like (Part 3)</summary>

Numbers measured when this lab was written; yours will differ a little, and the tutor's answers vary between runs because it runs at temperature 0.3.

| Run | lessons / chunks / words | hit@5 | MRR | M3/M4 hit@5 (n=13) | answered / refused | faithfulness | citation precision | fragment rate |
|---|---|---|---|---|---|---|---|---|
| baseline | 64 / about 1,850 / 120 | 0.853 | 0.757 | 0.769 | 34 / 0 | 1.0 | 0.725 | 0.137 |
| rag_stale_index | 51 / about 1,450 / 120 | 0.559 | 0.500 | 0.077 | 34 / 0 | 1.0 | 0.667 | 0.164 |
| rag_small_chunks | 64 / about 7,300 / 25 | 0.882 | 0.674 | 0.923 | 33 / 1 | 1.0 | 0.667 | 0.552 |
| rag_ignore_context | 64 / about 1,850 / 120 | 0.853 | 0.757 | 0.769 | 29 / 5 | 0.405 | 0.425 | 0.071 |

| Bug | Layer | Catches it | Blind to it |
|---|---|---|---|
| rag_stale_index | Indexing (a partial build) | `index.lessons` and chunks; M3/M4 slice hit rate collapses; overall hit rate falls | Faithfulness stays 1.0: the tutor is faithful to the wrong lessons |
| rag_small_chunks | Chunking | `index.chunk_words` and chunk count; fragment rate jumps from around 0.1 to above 0.5 | Hit rate barely moves (some queries lose, others gain) and MRR falls only modestly; faithfulness stays 1.0 |
| rag_ignore_context | Prompt assembly | Faithfulness falls below 0.5; citation precision falls; answerable questions get refused; the trace has no `<context` blocks | Every retrieval metric is identical to the baseline |

Key observations:

- **No single metric catches all three bugs.** Faithfulness catches only `rag_ignore_context`. Retrieval metrics catch only `rag_stale_index` clearly. Only chunk statistics and fragments catch `rag_small_chunks`.
- **Index statistics are the cheapest detector** of two bugs out of three, and they cost one request.
- **The small-chunk comparison** is the lesson 7.5 incident reproduced: queries swap between hit and miss while the average barely moves.
- **No-answer behaviour** is broken on the healthy app for the infrastructure question. Under `rag_ignore_context` it may look fixed, because the tutor refuses more of everything. A "fix" that comes from a bug is not a fix.

</details>

<details markdown="1">
<summary>Show an example bug report for rag_stale_index</summary>

**Title:** Course search index is missing modules M3 and M4; M3/M4 questions answered from unrelated lessons.

**Layer:** Indexing (partial index build).

**Environment:** QA Shift local, demo provider, `QA_SHIFT_LAB_BUGS=rag_stale_index`, index `lessons=51, chunks=about 1,450, chunk_words=120` (baseline: 64 lessons, about 1,850 chunks).

**Evidence:** Hit@5 for the 13 golden queries labelled with M3 or M4 lessons fell from 0.769 to 0.077; overall hit@5 from 0.853 to 0.559. Searching with `k=20` for an M3 topic returns no `m3-*` or `m4-*` chunks at all. Examples: `temperature-zero`, `few-shot`, `prompt-injection`.

**What did not move:** Faithfulness stayed at 1.0. The tutor answers M3 questions faithfully from M0-M2 and M5-M7 chunks, so a faithfulness-only gate passes this bug.

**Repro rate:** 100% (deterministic retrieval).

**Suggested tests:** assert `index.lessons` equals the number of available lessons on every deploy; gate on per-area hit rate.

</details>

## Check your work

Run the automatic check on your own machine. It copies `rag_lab/`, starts a private copy of QA Shift on a port between 8061 and 8069 with a temporary database, and runs `rag_eval.py`, then runs `test_rag.py` on the healthy app and with each of the three RAG bugs, and checks your eval report and bug reports. It never uses the app on port 8000, and it refuses to run when `QA_SHIFT_HOSTED` is set.

```bash
uv run python -m qa_shift.labcheck m7-lab path/to/your-folder --learner <your-id>
```

Every line says PASS or FAIL, and each FAIL has a hint that points at what to look at, not at the answer. Add `--learner` to store the result in your [completion record](/record), which is a self-issued record, not a certification. The check is behavioural where it can be: your tests must pass on the healthy app and fail when the bug is on.

<div class="exercise lab" markdown="1">
### Done when

- You checked five golden labels by reading the lessons, and wrote a verdict for every retrieval miss.
- `rag_eval.py` prints index stats, hit@5, recall@5, MRR, the M3/M4 slice, faithfulness, citation precision, refusals, fragment rate and no-answer results, and saves each run as JSON.
- The four-run table and the attribution table are filled in from your own runs.
- You have three AI bug reports, each naming the failing layer, the metric that moved and the metric that did not.
- `test_rag.py` passes on the baseline and fails on each of the three bugs, with thresholds taken from your baseline.
- Your one-page eval report is written, and everything is pushed to your GitHub repository.
</div>

## On a real model

*Measured on llama3.2 (3B) via Ollama 0.40.18, 2026-11-27, on a 16 GB laptop, course tutor at the app's default temperature. Results will differ on other models, machines and versions.*

What was run: the solution `rag_eval.py` (with `measure_retrieval.py`, `retrieval_metrics.py` and `generation_checks.py` from lessons 7.2 and 7.3), unchanged except for the URL, on a healthy build and with `rag_ignore_context`.

```bash
QA_SHIFT_PROVIDER=ollama QA_SHIFT_PORT=8100 uv run qa-shift
QA_SHIFT_PROVIDER=ollama QA_SHIFT_PORT=8100 QA_SHIFT_LAB_BUGS=rag_ignore_context uv run qa-shift
uv run python rag_eval.py run_ollama.json
```

| Run | hit@5 / MRR | answered / refused | faithfulness | citation precision | fragment rate | no-answer |
|---|---|---|---|---|---|---|
| demo baseline (table above) | 0.853 / 0.757 | 34 / 0 | 1.0 | 0.725 | 0.137 | 1 of 2 handled |
| llama3.2 baseline | 0.853 / 0.779 | 32 / 2 | 0.141 | 0.224 | 0.114 | 2 of 2 refused |
| demo `rag_ignore_context` | 0.853 / 0.757 | 29 / 5 | 0.405 | 0.425 | 0.071 | |
| llama3.2 `rag_ignore_context` | 0.853 / 0.779 | 17 / 17 | 0.036 | 0.167 | 0.235 | 2 of 2 refused |

Retrieval is BM25, so it does not depend on the model; the MRR difference comes from the index having grown since the demo figures were taken (today: 127 lessons, 4,019 chunks), not from the provider.

What a tester should learn from the difference:

- **The faithfulness metric, not the model, failed first.** The lesson 7.3 metric counts a claim as supported when 80% of its content words appear in one context. The demo copies sentences, so it scores 1.0; llama3.2 paraphrases, so 32 of 32 answered queries were flagged "unfaithful" (0.141) even where a reader would accept them. Before trusting a word-overlap metric on a real model, hand-check ten flagged answers, then lower the threshold or switch to a judge (lesson 7.3) and re-baseline.
- **A real model makes the bug louder, on a different metric.** With the contexts removed, the demo still answered 29 of 34; llama3.2 refused half (17 of 34) and fragments doubled. The "not refused" test from Part 4 catches it on both, but the faithfulness gate would already fail on the healthy llama3.2 build, so it cannot be the detector here.
- **Thresholds come from your own baseline.** Every threshold in `test_rag.py` (fragment rate, faithfulness 0.9, refusals at most 1) was set from demo numbers. On llama3.2 the healthy build fails two of them. Recompute the baseline per model before you gate.
