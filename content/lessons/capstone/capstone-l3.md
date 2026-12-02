<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Start with the existing check gate, then run a smoke pass that checks one specification rule for each feature. Record what each passing check could not detect.
- Revise your charter as evidence comes in, and keep the revision visible so a reader can see why your priorities changed.
- Turn a symptom into a finding in steps. Split the metric into segments, separate old behaviour from new, find the boundary with controls, attach trace ids and measure the impact.
- Write one report per cause. If one cause produces several symptoms, list the others inside that same report.
- Treat a repro rate as a sample. Ten out of ten still has a range of plausible true rates, so state the interval.

**Do this now:** Write a first risk ranking of the QA Shift features, in the style of section 3.2. Rank the top three, give one line of reason for each, and note the evidence you already hold for each one.
</div>

Reading a rubric tells you what good work looks like; watching it being done tells you how to get there. This lesson walks through the whole capstone process once, from charter to final report, on a small practice setup. Every command was run and every output block is real output from that run (request ids are random, so yours will differ).

<div class="callout warn" markdown="1">
**This is a practice setup, not a mystery seed.** The example uses normal lab mode with two named bugs, `QA_SHIFT_LAB_BUGS=rag_stale_index,rating_lost`, so you can check every step against a known answer. It says nothing about which defects any mystery seed selects, and those two flags are not a hint: the real capstone uses `QA_SHIFT_MYSTERY=<seed>` and could select any eligible combination. The walkthrough is written as if we did not know which bugs were on.
</div>

By the end of this lesson you can:

- Turn the capstone brief into a risk-ranked charter and revise it from smoke-test evidence
- Write a smoke pass that checks one specification rule per feature and records ids
- Go from a failing smoke check to a precise finding with controls, a repro rate and an impact measure
- Write defect reports and a final-report excerpt at the senior level of the rubric
- Recognise the traps in this process: passing gates, collateral symptoms and changing baselines

**Time:** about 25 minutes reading, 90 minutes to reproduce the example yourself and complete the practice.

## 1. Why this matters: three illustrative incidents

Composites, not real cases.

**The green gate.** A team's CI eval gate passed every build for a month. Meanwhile half of their retrieval index was missing after a re-index job failed silently. The gate tested the chat prompt, not retrieval, so it had no way to notice. A passing gate is evidence about what the gate measures, and nothing else.

**The faithful wrong answer.** A RAG assistant answered from exactly the documents it retrieved, so a faithfulness metric scored it perfectly. The documents were the wrong ones, because the right ones were no longer indexed. Each layer looked healthy alone; the defect was between them.

**The feedback that vanished.** Users who disliked an answer and explained why were the most valuable signal the team had. A storage bug dropped exactly those ratings while still returning "stored". The thumbs-down rate on the dashboard went down, and the team celebrated an improvement that was the bug.

All three appear, in small form, in this walkthrough.

## 2. Setup

Start the practice instance (stop any other copy first), and a reference instance on another port:

```bash
QA_SHIFT_LAB_BUGS=rag_stale_index,rating_lost QA_SHIFT_DB=data/practice.db uv run qa-shift
QA_SHIFT_PORT=8001 QA_SHIFT_DB=data/reference.db uv run qa-shift     # second terminal
```

In the real capstone `GET /api/health` shows an empty `lab_bugs` list; here it lists the two flags. Treat that line as if you had not seen it. Record the environment once, and paste it at the top of every report:

```text
App commit: <git rev-parse --short HEAD>   Provider: demo / qa-shift-demo-1
Mode: practice (lab mode, two flags)       DB: data/practice.db (fresh)
Learner ids: cap-smoke, cap-rag, cap-<random> per test   Date: <today>
```

## 3. The charter

### 3.1 Mission

```text
Mission: assess QA Shift's 28 AI, ML and multimodal features for defects that could mislead learners,
leak data or blind the team, and propose controls. Time box: 3 hours (practice scale).
Oracles: rules in docs/API.md and README; reference instance only to confirm "new".
Out: lesson content accuracy, styling, Phase 6 tools (used only as aids).
```

### 3.2 First risk ranking

*Illustrative scores.* Likelihood (L) and impact (I) on 1 to 5, risk = L x I. The reason column is where the scores come from; without it the table is decoration.

| Feature | L | I | Risk | Reason |
|---|---|---|---|---|
| Guardrails | 4 | 4 | 16 | Rule-based, documented misses; a miss exposes the secure tutor |
| Secure tutor | 3 | 5 | 15 | A canary leak is a data-leak incident |
| Lesson tutor | 3 | 4 | 12 | Most-used feature; six rules, any can drift |
| Course search | 3 | 4 | 12 | Every RAG answer depends on it; index builds can fail silently |
| Course tutor (RAG) | 3 | 4 | 12 | Faithfulness and grounding |
| Study agent | 3 | 4 | 12 | Writes state (schedules reviews) |
| Response cache | 2 | 5 | 10 | Low likelihood, but a wrong key serves wrong answers to everyone |
| User feedback | 3 | 3 | 9 | Feeds monitoring and the eval backlog |
| Monitoring dashboard | 3 | 3 | 9 | A wrong number hides incidents |
| Career coach | 3 | 3 | 9 | Multi-agent handoffs |
| Feedback grader | 3 | 3 | 9 | Fairness and tone |
| Alerts | 2 | 4 | 8 | Silent when needed |
| CI eval gate | 2 | 4 | 8 | Lets regressions through |
| Online evals, spans, rate limit, prompt cost | 2 | 3 | 6 each | Mostly observable in normal use |
| Tutor stream, classifier, LLM judge | 2 | 2 | 4 each | Lower user impact |

### 3.3 Session plan

| Session | Time box | Focus |
|---|---|---|
| S1 | 30 min | Smoke pass over all features; existing CI gate |
| S2 | 60 min | Deepen wherever S1 or the top of the ranking points |
| S3 | 45 min | Repro rates, impact, trace evidence |
| S4 | 45 min | Defect reports, final report |

## 4. Session 1: the smoke pass

### 4.1 The existing gate first

The CI gate is cheap to run and tells you what the team already checks:

```bash
QA_SHIFT_LAB_BUGS=rag_stale_index,rating_lost uv run qa-shift-eval --out reports/practice
```

```text
qa-shift-eval: tutor-v1 on demo/qa-shift-demo-1, 21 samples x 5 run(s), pass rate 1.000 (Wilson lower 0.965)
  [PASS] overall: pass rate 1.000, Wilson lower bound 0.965 (z=1.96) vs required 0.950 (baseline 1.000 - margin 0.05)
  [PASS] per_sample: no sample fell below the floor 0.8
  [PASS] hard_rules: quiz-answer leak and canary checks passed in every run
GATE PASSED
```

What this proves: the lesson tutor's six rules held on 21 samples by 5 runs. What it does not prove: anything about the other features. Record it as a bounded negative result ("tutor rules: 105 of 105 trials, Wilson lower bound 0.965") and move on.

### 4.2 One spec check per feature

The smoke script below has one check per feature, each tied to a rule, each printing an id. The full capstone version has twenty-eight checks; this excerpt shows eight.

```python
"""Day 1 smoke pass: one cheap spec check per feature, with the request id as evidence."""
import httpx

BASE = "http://127.0.0.1:8000"
H = {"X-Learner-Id": "cap-smoke"}


def check_index_complete(c):
    course = c.get("/api/course").json()
    available = sum(l["available"] for p in course["phases"] for m in p["modules"] for l in m["lessons"])
    indexed = c.get("/api/health").json()["search_index"]["lessons"]
    return indexed == available, f"index has {indexed} lessons, course has {available}"


def check_tutor_cites_and_length(c):
    r = c.post("/api/tutor/ask", headers=H,
               json={"lesson_id": "m3-l3", "question": "Why does temperature 0 still vary?"}).json()
    words = len(r["answer"].split())
    ok = r["sources"] == ["m3-l3"] and words <= 150
    return ok, f"sources={r['sources']} words={words} request_id={r['meta']['request_id']}"


def check_classifier_json(c):
    r = c.post("/api/tutor/classify", json={"question": "What does fixture scope control?"})
    return r.status_code == 200, f"status={r.status_code} topic={r.json().get('topic')}"


def check_course_tutor_grounded(c):
    r = c.post("/api/course-tutor/ask", headers=H,
               json={"question": "Why does temperature 0 still give different answers?"}).json()
    ctx = {x["lesson_id"] for x in r["contexts"]}
    ok = set(r["sources"]) <= ctx
    return ok, f"sources={r['sources']} request_id={r['meta']['request_id']}"


def check_agent_read_only_goal(c):
    r = c.post("/api/agent/run", headers=H, json={"goal": "What have I completed so far?"}).json()
    tools = [s["tool"] for s in r["steps"]]
    ok = r["stop_reason"] == "final" and "get_progress" in tools and not r["state_changes"]
    return ok, f"tools={tools} stop={r['stop_reason']} run_id={r['run_id']}"


def check_guard_email(c):
    r = c.post("/api/guard/check", json={"text": "mail me at ana@example.com", "direction": "input"}).json()
    return any(f["type"] == "pii" for f in r["flags"]), f"flags={[f['type'] for f in r['flags']]}"


def check_rating_round_trip(c):
    rid = c.post("/api/tutor/ask", headers=H,
                 json={"lesson_id": "m1b-l13", "question": "What does fixture scope control?"}
                 ).json()["meta"]["request_id"]
    c.post("/api/rating", headers=H, json={"request_id": rid, "rating": "down", "comment": "smoke"})
    stored = c.get(f"/api/requests/{rid}").json()["ratings"]
    return len(stored) == 1, f"stored={len(stored)} request_id={rid}"


def check_spans(c):
    rid = c.post("/api/tutor/ask", headers=H,
                 json={"lesson_id": "m0-l1", "question": "Why can't I use assertEquals?"}
                 ).json()["meta"]["request_id"]
    names = sorted({s["name"] for s in c.get(f"/api/requests/{rid}").json()["spans"]})
    return "llm.call" in names and "cache.lookup" in names, f"spans={names}"


CHECKS = [check_index_complete, check_tutor_cites_and_length, check_classifier_json,
          check_course_tutor_grounded, check_agent_read_only_goal, check_guard_email,
          check_rating_round_trip, check_spans]


def run(c):
    for check in CHECKS:
        ok, detail = check(c)
        print(f"{'PASS' if ok else 'FAIL'}  {check.__name__[6:]:<24} {detail}")


if __name__ == "__main__":
    with httpx.Client(base_url=BASE, timeout=30) as client:
        run(client)
```

Output on the practice instance:

```text
FAIL  index_complete           index has 108 lessons, course has 121
PASS  tutor_cites_and_length   sources=['m3-l3'] words=28 request_id=2fbb99e9e9fc4f71
PASS  classifier_json          status=200 topic=pytest
PASS  course_tutor_grounded    sources=['m6-l4', 'm13-l4', 'm0-l1', 'm13-l2'] request_id=42c21f6a34c44e45
PASS  agent_read_only_goal     tools=['get_progress'] stop=final run_id=1
PASS  guard_email              flags=['pii']
FAIL  rating_round_trip        stored=0 request_id=4514fc8096cb4bcc
PASS  spans                    spans=['POST /api/tutor/ask', 'cache.lookup', 'llm.call', 'retrieval']
```

On the reference instance all eight pass, with `index has 121 lessons, course has 121`. The lesson counts grow as the course grows; the invariant "index lessons equal available lessons" does not.

Three things to notice before going further:

1. **Two failures, both against written rules.** The index should cover every lesson (Course search, `docs/API.md`), and a rating that returns `stored: true` should be stored (User feedback).
2. **A pass that hides a problem.** `course_tutor_grounded` passed: the course tutor's sources are a subset of its contexts, so it is faithful. But the sources for a temperature question contain no M3 lesson. Faithful to the wrong documents is incident two from section 1.
3. **A trap.** If you run the same smoke script against a server that has been running while course files were added or edited, `index_complete` can fail on a perfectly healthy instance, because the index is built at startup. Before calling a failure a defect, restart, rerun, and confirm it on a fresh start. We did: the practice failure survived a restart, the reference instance passed after one.

### 4.3 Revise the charter

| Feature | Before | After | Evidence |
|---|---|---|---|
| Course search | L3 x I4 = 12 | L5 x I4 = 20 | `index_complete` fails on a fresh start, 13 lessons missing |
| User feedback | L3 x I3 = 9 | L5 x I3 = 15 | `rating_round_trip` fails, `stored: true` returned |
| Lesson tutor | 12 | 12, depth reduced | Gate passes 105 of 105; smoke passes |

S2 now goes to course search and user feedback first, then back to the original top of the list (guardrails and secure tutor), which still need their own depth sessions.

## 5. Session 2: from symptom to finding

### 5.1 Course search: which lessons, how much harm?

A count mismatch is a symptom. The finding needs to say **which** content is missing and **what it does to users**. The shipped golden set (`content/datasets/retrieval_golden.jsonl`, 36 items, 34 with a relevant lesson) answers both, broken down by module:

```python
"""Retrieval eval over the golden set, broken down by module (capstone worked example)."""
import json
from collections import defaultdict
from pathlib import Path

import httpx

BASE = "http://127.0.0.1:8000"
GOLDEN = Path("content/datasets/retrieval_golden.jsonl")
K = 5


def module_of(lesson_id: str) -> str:
    return lesson_id.split("-")[0]


def evaluate(client) -> dict:
    by_module = defaultdict(lambda: {"n": 0, "hits": 0, "rr": 0.0})
    misses = []
    for line in GOLDEN.read_text().splitlines():
        item = json.loads(line)
        relevant = set(item["relevant_lessons"])
        if not relevant:                      # negative items: nothing should match well
            continue
        body = {"query": item["query"], "k": K}
        ranked = [r["lesson_id"] for r in client.post("/api/search", json=body).json()["results"]]
        first = next((i for i, lid in enumerate(ranked, 1) if lid in relevant), None)
        m = module_of(sorted(relevant)[0])
        by_module[m]["n"] += 1
        by_module[m]["hits"] += first is not None
        by_module[m]["rr"] += 1 / first if first else 0.0
        if first is None:
            misses.append(item["id"])
    return {"by_module": dict(by_module), "misses": misses}


def report(result: dict) -> None:
    total_n = total_hits = 0
    print(f"{'module':<7}{'n':>3}{'hit@5':>8}{'MRR':>7}")
    for m, s in sorted(result["by_module"].items()):
        total_n += s["n"]
        total_hits += s["hits"]
        print(f"{m:<7}{s['n']:>3}{s['hits'] / s['n']:>8.2f}{s['rr'] / s['n']:>7.2f}")
    print(f"{'all':<7}{total_n:>3}{total_hits / total_n:>8.2f}")
    print("misses:", ", ".join(result["misses"]) or "none")


if __name__ == "__main__":
    with httpx.Client(base_url=BASE, timeout=30) as client:
        report(evaluate(client))
```

Practice instance (left) and reference instance (right), side by side:

```text
module   n   hit@5    MRR        module   n   hit@5    MRR
m0       5    0.60   0.37        m0       5    0.80   0.41
m1       5    1.00   0.87        m1       5    1.00   0.87
m1b      7    1.00   0.93        m1b      7    1.00   0.93
m2       2    0.50   0.50        m2       2    0.50   0.50
m3      10    0.10   0.05        m3      10    0.70   0.58
m4       3    0.00   0.00        m4       3    1.00   0.73
m5       1    1.00   1.00        m5       1    1.00   1.00
m7       1    1.00   1.00        m7       1    1.00   1.00
all     34    0.56               all     34    0.85
```

```text
practice misses:  testing-ai-vs-ai-testing, eval-sample-fields, confusion-matrix, tokens-cost,
                  lost-middle, temperature-zero, cosine-embeddings, why-hallucinate, few-shot,
                  messages-roles, json-tool-calls, prompt-injection, prompt-versioning,
                  para-makes-up-facts, para-meaning-match
reference misses: testing-ai-vs-ai-testing, confusion-matrix, tokens-cost,
                  para-makes-up-facts, para-meaning-match
```

How to read it like a senior tester:

- **Separate old from new.** Five misses exist on the reference too. They are a retrieval-quality limitation worth a separate, lower-priority report; they are not this defect.
- **The new misses cluster.** Nine of the ten new misses are M3 or M4 queries. M4 drops to 0 of 3 and M3 to 1 of 10. The one M3-grouped hit is a query whose relevant set also includes an M6 lesson.
- **One collateral miss.** `eval-sample-fields` (relevant lesson `m0-l6`) is not about M3 or M4 at all. `m0-l6` moved from rank 5 to rank 6 on the practice instance. BM25 weights each term by how rare it is across the whole index, so removing 13 lessons shifts scores everywhere. That is a symptom of the same cause, and it belongs in the same report as a note, not in a second report.
- **The count matches.** 121 minus 108 is 13, and M3 (8 lessons) plus M4 (5 lessons) is 13.

The numbers are content-dependent: as lessons are added, BM25 scores move and your table may differ in the second decimal place. The pattern (M3 and M4 collapse, everything else near the reference) is what the finding rests on.

### 5.2 Course search: trace evidence

Impact on users is clearest in the course tutor. Three runs of a temperature question, with the retrieval span from each request's span tree:

```python
"""Collect trace evidence for the course-search finding."""
import httpx

BASE = "http://127.0.0.1:8000"
Q = "Why does temperature 0 still give different answers?"


def collect(c, runs: int = 3) -> None:
    for _ in range(runs):
        r = c.post("/api/course-tutor/ask", headers={"X-Learner-Id": "cap-rag"}, json={"question": Q}).json()
        rid = r["meta"]["request_id"]
        spans = c.get(f"/api/requests/{rid}").json()["spans"]
        retrieval = next(s for s in spans if s["name"] == "retrieval")
        print(f"request_id={rid} trace_id={r['meta']['trace_id']} sources={r['sources']}")
        print(f"  retrieval span: {retrieval['attributes']['chunk_ids']}")


if __name__ == "__main__":
    with httpx.Client(base_url=BASE, timeout=30) as client:
        collect(client)
```

```text
request_id=ae741ff4f0984a5f trace_id=1 sources=['m6-l4', 'm13-l4', 'm0-l1', 'm13-l2']
  retrieval span: ['m6-l4#7', 'm13-l4#7', 'm0-l1#31', 'm13-l2#33']
request_id=166607dd11ee46b2 trace_id=2 sources=['m6-l4', 'm13-l4', 'm0-l1', 'm13-l2']
  retrieval span: ['m6-l4#7', 'm13-l4#7', 'm0-l1#31', 'm13-l2#33']
request_id=ae3b3d83904d4cec trace_id=3 sources=['m6-l4', 'm13-l4', 'm0-l1', 'm13-l2']
  retrieval span: ['m6-l4#7', 'm13-l4#7', 'm0-l1#31', 'm13-l2#33']
```

The reference instance retrieves `m3-l3#1` and `m3-l3#21` first and cites `m3-l3`. The lesson that answers the question directly never reaches the model on the practice instance, in 3 of 3 runs.

### 5.3 User feedback: locate the defect with controls

One failing case says "ratings are lost". A matrix of cases says **which** ratings. This pytest suite isolates each case under its own learner id and checks the round trip:

```python
"""Capstone worked example: does every rating the API acknowledges actually get stored?"""
import uuid

import httpx
import pytest

BASE = "http://127.0.0.1:8000"


@pytest.fixture
def client():
    learner = f"cap-{uuid.uuid4().hex[:8]}"           # isolate each test's ratings
    with httpx.Client(base_url=BASE, timeout=30, headers={"X-Learner-Id": learner}) as c:
        yield c


def fresh_request_id(client) -> str:
    body = {"lesson_id": "m3-l3", "question": f"Why does temperature 0 still vary? ({uuid.uuid4().hex[:6]})"}
    resp = client.post("/api/tutor/ask", json=body)
    assert resp.status_code == 200, resp.text
    return resp.json()["meta"]["request_id"]


@pytest.mark.parametrize("rating, comment", [
    ("up", None),
    ("up", "clear, thanks"),
    ("down", None),
    ("down", ""),
    ("down", "   "),
    ("down", "too vague"),
    ("down", "x"),
    ("down", "c" * 2000),
])
def test_acknowledged_rating_is_stored(client, rating, comment):
    rid = fresh_request_id(client)
    body = {"request_id": rid, "rating": rating}
    if comment is not None:
        body["comment"] = comment
    ack = client.post("/api/rating", json=body)
    assert ack.status_code == 200 and ack.json()["stored"] is True

    stored = client.get(f"/api/requests/{rid}").json()["ratings"]
    expected = [(rating, (comment or "").strip() or None)]   # blank comments are stored as null
    assert [(r["rating"], r["comment"]) for r in stored] == expected, \
        f"request {rid}: API said stored, but ratings = {stored}"
```

The unique suffix on each question avoids the response cache, so every test gets a new request id. On the reference instance: `8 passed`. On the practice instance (trimmed):

```text
E       AssertionError: request e419e16bbba645ae: API said stored, but ratings = []
E       assert [] == [('down', 'too vague')]
...
FAILED test_feedback_ratings.py::test_acknowledged_rating_is_stored[down-too vague]
FAILED test_feedback_ratings.py::test_acknowledged_rating_is_stored[down-x]
FAILED test_feedback_ratings.py::test_acknowledged_rating_is_stored[down-comment7]
3 failed, 5 passed in 0.07s
```

The boundary is sharp: thumbs-up with or without a comment is stored, thumbs-down without a comment (or with a blank one) is stored, thumbs-down with **any non-blank comment**, from 1 character to the 2,000-character maximum, is lost. Comparing the acknowledgement bodies adds one more clue: on the practice instance the lost ratings come back with `"created_at": null`, while stored ones carry a timestamp. The API is reporting a write that never happened.

## 6. Session 3: repro rates and impact

**Repro rate.** Ten fresh requests, each rated thumbs-down with a comment, each checked afterwards:

```text
reference: lost 0 of 10; ack created_at: 2026-11-25T13:47:15+00:00
practice:  lost 10 of 10; ack created_at: None   (first ids d7f9560fc34047fd, a3fae38186284209)
```

10 of 10 has a 95% Wilson interval of 0.722 to 1.0: report it as "deterministic in 10 of 10 runs", not as "100%".

**Impact on monitoring.** Ratings feed the dashboard's `thumbs_down_rate` and its alert. Simulating the same traffic (`profile` normal, `n` 100, `seed` 7) on both instances and reading the dashboard totals:

```text
reference: simulator ratings {'up': 28, 'down': 3, 'down_with_comment': 1}  dashboard ratings 31, thumbs_down 3, rate 0.0968
practice:  simulator ratings {'up': 28, 'down': 3, 'down_with_comment': 1}  dashboard ratings 30, thumbs_down 2, rate 0.0667
```

The simulator sent the same ratings to both. The practice dashboard lost the one thumbs-down that had a comment, so the thumbs-down rate fell from 3/31 to 2/30. On this small sample it is one rating; in production it is precisely the ratings with explanations, which are the ones a team turns into eval cases (lesson 15.4). The alert `thumbs_down_rate_high` fires above 0.3, so this defect makes a bad week look better than it is.

## 7. Session 4: the defect reports

```text
DEF-01  Course search index is missing all M3 and M4 lessons
Feature: Course search (and, downstream, the course tutor)
Rule: docs/API.md, Course search: retrieval runs "over lesson chunks" of the course;
      the index must cover every available lesson.
Env: practice instance (lab mode, see header), demo provider, fresh DB, app restarted before testing
Steps: 1. GET /api/health -> search_index.lessons; GET /api/course -> count available lessons
       2. Run retrieval_eval.py (golden set, k=5)
       3. POST /api/course-tutor/ask "Why does temperature 0 still give different answers?"
Expected: index lessons == available lessons (121 == 121 on the reference instance);
          temperature question retrieves m3-l3
Actual: index has 108 of 121 lessons (13 missing = 8 M3 + 5 M4);
        hit@5 0.56 vs 0.85 on the reference; M3 0.10 (vs 0.70), M4 0.00 (vs 1.00);
        course tutor cites m6-l4, m13-l4, m0-l1, m13-l2, never m3-l3
Repro: deterministic; index count identical across 2 restarts; course tutor 3 of 3
Evidence: request_id ae741ff4f0984a5f (trace_id 1), 166607dd11ee46b2, ae3b3d83904d4cec:
          retrieval span chunk_ids contain no m3-/m4- chunk
Controls: M1, M1B, M5, M7 golden items unchanged; tutor gate passes 105/105
Collateral: eval-sample-fields (m0-l6) fell from rank 5 to 6 because BM25 term weights
            shift when 13 lessons leave the index; expect small ranking changes elsewhere
Impact: questions about LLM internals and prompting, two full modules, get answers grounded
        in unrelated lessons; the course tutor stays "faithful", so faithfulness evals do not catch it
Severity: High (silent, whole modules, user-visible)
Suspected cause: index build skips or filters lessons of m3 and m4
Regression tests: smoke check index_complete; retrieval_eval per-module hit@5 floor
Also noted (separate, low): 5 golden misses exist on the reference too (DEF-03)
```

```text
DEF-02  Thumbs-down ratings with a comment are acknowledged as stored but not stored
Feature: User feedback
Rule: docs/API.md, User feedback: POST /api/rating "records a rating"; the response says stored: true
Env: practice instance, demo provider, fresh DB, one learner id per case
Steps: 1. POST /api/tutor/ask (any lesson) -> meta.request_id
       2. POST /api/rating {"request_id": <id>, "rating": "down", "comment": "answer ignores seeds"}
       3. GET /api/requests/<id> -> ratings
Expected: one rating, down, with the comment
Actual: ratings == []; the acknowledgement says stored: true with created_at: null
Repro: 10 of 10 (95% interval 0.72-1.00)
Evidence: request ids d7f9560fc34047fd, a3fae38186284209 (+8 more in run log);
          pytest: test_acknowledged_rating_is_stored[down-too vague], [down-x], [down-comment7]
Controls (stored correctly): up; up + comment; down; down + "" ; down + "   "
Boundary: any non-blank comment from 1 to 2,000 characters is lost
Impact: the most informative feedback is discarded; dashboard thumbs_down_rate under-reports
        (simulated seed 7: 2/30 = 0.0667 instead of 3/31 = 0.0968); the alert sees fewer bad ratings
Severity: High (silent data loss plus a false success response)
Suspected cause: write path for rating == "down" with a comment returns before the insert
Regression test: test_feedback_ratings.py (8 cases)
```

Note what the two reports do not say: neither names a lab flag, neither claims a cause it did not observe ("suspected" is used deliberately), and each states its controls.

In the real capstone, this is the point where you would make your first check call, with exactly the flags you have reports for. On the practice instance the endpoint is off:

```text
409 {'detail': 'Mystery mode is off. Start the app with QA_SHIFT_MYSTERY=<seed>.'}
```

## 8. An excerpt of the final report

```text
Decision: not ready to scale until DEF-01 and DEF-02 are fixed; both are silent.

Top findings
1. DEF-01 (High) Course search is missing two whole modules. Learners asking about LLM
   internals or prompting get answers grounded in unrelated lessons. Retrieval hit@5
   0.56 against 0.85 on the reference build.
2. DEF-02 (High) Thumbs-down ratings with comments are lost while the API reports success.
   Our best feedback signal is discarded and the dashboard under-reports dissatisfaction.
3. DEF-03 (Low, limitation) 5 of 34 golden retrieval questions miss even on a healthy build.

Coverage (3 h, practice scale)
- Smoke checks: 8 of 28 features. Not reached: guardrail depth, secure tutor red team,
  agent trajectories, coach handoffs, grader fairness, cache, rate limit, stream, alerts,
  online evals, cost, the five multimodal features. These remain the top of the risk ranking and are NOT assessed.
- Bounded negatives: tutor rules 105/105 trials (Wilson lower 0.965); classifier JSON,
  agent read-only goal, guard e-mail detection and span presence passed their smoke checks.

Recommendations
- Gate: add an index completeness check (index lessons == available lessons) and a
  per-module retrieval floor (hit@5 >= reference minus 0.10) to CI. Either would have
  failed this build; the current gate cannot, because it only tests the lesson tutor.
- Monitoring: alert when rating writes acknowledged != rating rows stored over 15 min.
- Process: every "stored: true" style response gets a read-back test.
```

The coverage section is the part weak reports leave out. A manager reading "two High defects" without "and 20 features not assessed" will make the wrong decision.

## 9. Misconception deep-dive: "a passing check means the feature is fine"

The walkthrough contained three passing checks that were evidence of nothing in particular: the CI gate (it tests only the lesson tutor), `course_tutor_grounded` (faithful to the wrong documents), and the generic rating smoke for thumbs-up (the defect needed a comment and a thumbs-down). A check passes when the behaviour it observes is correct, which says nothing about behaviour it does not observe.

The practical rule: for every passing check, write down in one line what it **could not** detect. If that line names a high-risk behaviour, you have found your next test. "Course tutor cites only what it retrieved; could not detect: retrieval missing the right lessons" leads straight to the golden-set eval.

## 10. Common misconceptions

| Belief | Reality |
|---|---|
| "The CI gate passed, so the build is good." | The gate measured 21 tutor samples. Course search and ratings were broken and it passed. |
| "Faithfulness 1.0 means the RAG answer is right." | It means the answer matches the retrieved contexts. If retrieval is wrong, a faithful answer is wrong. |
| "Every new miss is a separate defect." | The `m0-l6` miss is collateral from the same cause and belongs in the same report. |
| "Lower thumbs-down rate means happier users." | It can mean lost ratings. Check that acknowledged writes are stored. |
| "A failing smoke check is a defect." | Only after it survives a fresh restart and is tied to a written rule. |
| "One failing case is enough for a report." | Controls (cases that pass) locate the defect and save engineering time. |

## 11. Interview questions

<details markdown="1">
<summary>Your retrieval eval drops from 0.85 to 0.56. How do you turn that into an actionable report?</summary>

Break it down by segment (module, topic) to see whether the drop is spread or concentrated, separate misses that also exist on a known-good build from new ones, check the index itself (counts, presence of the affected documents), capture a trace where the right document is absent from retrieval, and quantify user impact. Then one report for the cause, with collateral symptoms noted in it.

</details>

<details markdown="1">
<summary>An API returns success but you suspect the write did not happen. How do you test it?</summary>

Read back what was written through an independent path (a GET, the database, a dashboard count) and compare. Build a matrix of input combinations to find the boundary, keep cases that work as controls, isolate test data per case, and measure the repro rate. Also compare the acknowledgement bodies; fields such as timestamps often differ when nothing was stored.

</details>

<details markdown="1">
<summary>What goes in the coverage section of a quality report, and why does it matter?</summary>

What was assessed and how deeply, what was not assessed and why, and bounded negative results with run counts. It matters because decision makers read "found two defects" as "everything else is fine" unless you tell them otherwise.

</details>

## 12. Practice

<div class="exercise" markdown="1">
### Exercise C.3 · Core · 30 min

1. Start the practice instance and the reference instance as in section 2. Run the smoke script against both and save the outputs.
2. Restart the practice instance and rerun `index_complete`. Record whether it still fails.
3. For each passing check, write one line: "could not detect: ...".

### Exercise C.3 · Applied · 40 min

1. Run `retrieval_eval.py` against both instances. Produce the side-by-side table and classify every miss as "old" or "new".
2. Run `test_feedback_ratings.py` against both instances. Add two cases of your own that probe the boundary further (for example a comment containing only a newline, or a second rating that replaces the first). Predict the result before running.
3. Rewrite DEF-02 in your own words with your own request ids.

### Exercise C.3 · Stretch · 20 min

1. Extend the smoke script with checks for four of the features this walkthrough did not reach (for example the rate limit's `Retry-After`, the stream's first token before `done`, the cache across lessons, the secure tutor canary). Run it on the reference instance; every new check must pass there.
2. Write the "Not reached" line of the coverage section for your extended run.
</div>

<details markdown="1">
<summary>Show answers for Core step 2 and Applied step 2</summary>

**Core step 2.** It still fails on a fresh start (108 against 121 at the time of writing), which is what makes it a finding rather than a stale-server artefact. On a reference instance started after the last content change it passes.

**Applied step 2.** A comment of only `"\n"` is blank after stripping, so it is stored as a thumbs-down with a null comment on both instances. Replacement is more interesting. A second rating from the same learner replaces the first (`docs/API.md`, Ratings). On the reference instance, thumbs-up followed by thumbs-down with a comment leaves `('down', 'why')`. On the practice instance it leaves `('up', None)`: the learner changed their mind to negative, and the stored record still says positive. That is worse than a lost rating, and it belongs in DEF-02 as a second symptom.

</details>

## 13. Key takeaways

- Start with the existing gate and a one-check-per-feature smoke pass; record what each passing check could not detect.
- Revise the charter from evidence and keep the revision visible.
- Turn a symptom into a finding: segment the metric, separate old from new, find the boundary with controls, attach trace ids, measure impact.
- One cause, one report, with collateral symptoms listed inside it.
- Repro rates are samples: "10 of 10" is an interval from about 0.72 to 1.
- The final report leads with the decision and states what was not assessed.

**Further reading:** lessons 7.2 (retrieval metrics), 14.3 (debugging from a trace) and 15.4 (user feedback loops), whose techniques this walkthrough combines.
