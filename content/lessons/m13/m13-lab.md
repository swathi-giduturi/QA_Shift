<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Write performance tests that act as a net. Each one should catch a specific regression, and you should know which test would catch which regression.
- Give every performance number its conditions. Say how many samples, which requests, whether they were cached, and when they ran.
- Test the rate limiter at its boundary, check its `Retry-After` header, and confirm that one learner's limit does not affect another.
- Check cache correctness and cost together. A fast cached answer is only a win if it is the right answer, and a cost number means little without the budget it is compared against.
- Write the report with numbers, conditions and limits. Do not claim anything about a real model from a demo model.

**Do this now:** Write the first test of the net on paper: name the feature, the metric, the sample size, the threshold and the reason for each. Keep it to the time to first token from Part 2, since that needs only a few timed calls.
</div>

In this lab you write one performance and cost test suite for the QA Shift tutor and use it as a net. You measure time to first token and p95 latency, test the rate limiter and its `Retry-After` header, check that the cache never returns another lesson's answer, measure the cost of a conversation against a budget, and run a small load test. Then you restart the app four times, once with each performance or cost bug, and show which test catches which bug. You finish with a short performance and cost report.

By the end of this lab you can:

- Build a pytest suite from the helpers in lessons 13.1 to 13.5 and run it against a live app
- Measure TTFT, inter-token behaviour and p95 latency from the client with sample sizes stated
- Test a rate limiter at its boundary, its `Retry-After` header and its per-learner isolation
- Test cache correctness across lessons and cost against a stated budget
- Attribute each planted bug to the test that proves it, and explain why the other tests pass
- Write a performance and cost report that gives numbers with their conditions

**Time:** about 160 minutes: 10 setup, 15 exploring, 25 latency and TTFT, 20 rate limiter, 15 cache, 15 cost, 15 load, 30 bug hunt, 15 report.

## Before you start (10 min)

- QA Shift running locally: `uv run qa-shift`, then `GET http://127.0.0.1:8000/api/health` must show `"lab_bugs": []`.
- A Python project with `httpx` and `pytest` (your Lab 13 project works). Create a folder `perf_lab/` in it.
- Copy these three helpers from the lessons into `perf_lab/`: `perf_stats.py` (lesson 13.1, with `percentile` and `summarize`), `stream_client.py` (lesson 13.2) and `cost_tools.py` (lesson 13.5).
- Read the "Performance features" and "Phase 4 implementation notes" sections of `docs/API.md` once more. They are the spec you are testing: the stream contract, the rate limit, the cache key and the usage report.
- **The rate limit.** The real default is 30 model calls per learner per sliding 60 seconds. Your app must run with that default for Part 3: start it without `QA_SHIFT_RATE_LIMIT` set. If a shared practice server runs with a much larger limit, the rate-limit tests skip themselves (they read `QA_SHIFT_RATE_LIMIT`, so set the same value for pytest as for the app).

**Test data.** Every test uses its own learner id (`X-Learner-Id`) made from a prefix and random characters, so tests do not share a rate-limit budget, and a rerun inside the same minute still starts with a full budget. Cache tests clear the cache first with `DELETE /api/cache`, so run the suite against a practice server that nobody else is using.

<div class="callout tip" markdown="1">
**Demo results are demo results.** The demo provider simulates latency, so absolute milliseconds and tokens describe the practice app, not any real model. Your numbers will differ from the ones in the solutions, but the shape should match: which tests fail with which bug, and the ratios between healthy and buggy runs.
</div>

## Part 1: Explore the performance features (15 min)

1. Open `/perf` in the browser and ask a question on the page. Then open the same question again and notice what changes in the metadata (`cached`, latency).
2. With `curl -N`, post to `/api/tutor/stream` (see lesson 13.2) and read the `token` and `done` events. Write down `chunks`, `ttft_ms` and `total_ms` from the `done` event.
3. Call `GET /api/usage` with your learner id (`X-Learner-Id` header) before and after two tutor calls. What changed, and what did not change after a cache hit?
4. Open `docs/API.md` and write down, in one line each: the rate limit, what counts against it, how the cache key is built, and what `Retry-After` contains.
5. Write three SLO targets you will test (see lesson 13.1 section 4). Use these starting points and keep them in your report: TTFT p95 under 800 ms, `/api/tutor/ask` p95 under 2,000 ms, and no non-200 responses in the small load test.

## Part 2: TTFT and p95 latency (25 min)

Create `perf_lab/test_lab14.py`. Start with the shared setup and the latency tests. Later parts append to the same file.

```python
import os
import random
import threading
import time
import uuid

import httpx
import pytest

from cost_tools import run_conversation
from perf_stats import percentile, summarize
from stream_client import read_stream

BASE = os.environ.get("QA_SHIFT_BASE", "http://127.0.0.1:8000")
LIMIT = int(os.environ.get("QA_SHIFT_RATE_LIMIT", "30"))      # must match how the app was started
TTFT_P95_MS = 800
ASK_P95_MS = 2000
MAX_INPUT_TOKENS_PER_CALL = 8_000
MAX_COST_PER_CONVERSATION = 0.25
GRADE = {"question_id": "fb-flaky", "answer": "A flaky test passes and fails without any code change."}


def new_client(prefix="lab"):
    return httpx.Client(base_url=BASE, timeout=60, headers={"X-Learner-Id": f"{prefix}-{uuid.uuid4().hex[:8]}"})


def ask(client, lesson, question, history=()):
    r = client.post("/api/tutor/ask", json={"lesson_id": lesson, "question": question, "history": list(history)})
    assert r.status_code == 200, r.text
    return r.json()


# Part 2: TTFT and latency
@pytest.fixture(scope="module")
def streams():
    runs = []
    with new_client("ttft") as c:
        for i in range(20):
            runs.append(read_stream(c, {"lesson_id": "m3-l3", "question": f"Explain point {i} of this lesson."}))
    return runs


def test_streams_really_stream(streams):
    shares = sorted(r.ttft_ms / r.total_ms for r in streams)
    spreads = sorted((r.arrivals_ms[-1] - r.arrivals_ms[0]) / r.total_ms for r in streams)
    assert shares[len(shares) // 2] < 0.5, f"median TTFT share of total is {shares[len(shares) // 2]:.2f}"
    assert spreads[len(spreads) // 2] > 0.5, f"median arrival spread is {spreads[len(spreads) // 2]:.2f} of total"


def test_ttft_p95_within_slo(streams):
    p95 = percentile([r.ttft_ms for r in streams], 95)
    assert p95 < TTFT_P95_MS, f"TTFT p95 {p95:.0f} ms over {TTFT_P95_MS} ms (n={len(streams)})"


def test_ask_p95_within_slo():
    wall = []
    with new_client("ask") as c:
        for i in range(25):
            start = time.perf_counter()
            body = ask(c, "m3-l3", f"Explain topic {i} in this lesson.")
            wall.append((time.perf_counter() - start) * 1000)
            assert body["meta"]["cached"] is False
    stats = summarize(wall)
    assert stats["p95"] < ASK_P95_MS, stats
```

Run it with `uv run pytest -q test_lab14.py` from `perf_lab/` (or `pytest` in your own environment). Then answer:

1. Why does `test_streams_really_stream` use the median of 20 runs instead of one run?
2. With 20 streams, what does the p95 of TTFT actually measure (see lesson 13.1 section 3.3)? Is the sample big enough to quote a p99?
3. Why does `test_ask_p95_within_slo` use a new question for each call and assert `cached is False`?
4. Print `summarize(...)` for the 25 `/api/tutor/ask` times and for the 20 TTFT values and copy the two lines into your report notes.

## Part 3: The rate limiter and Retry-After (20 min)

Append this block. The fixture spends one learner's whole budget with `/api/feedback/grade` (a model call that counts against the same limit as the tutor), then makes one more call that must be refused. Three tests then examine that one refusal and the isolation of other learners.

```python
# Part 3: rate limiter
@pytest.fixture(scope="module")
def exhausted():
    if LIMIT > 200:
        pytest.skip("rate limit too high to test; restart the app without QA_SHIFT_RATE_LIMIT (default 30)")
    with new_client("rl") as c:
        codes = [c.post("/api/feedback/grade", json=GRADE).status_code for _ in range(LIMIT)]
        blocked = c.post("/api/feedback/grade", json=GRADE)
    return codes, blocked


def test_limit_is_enforced_at_the_boundary(exhausted):
    codes, blocked = exhausted
    assert codes == [200] * LIMIT, f"calls within the limit failed: {codes}"
    assert blocked.status_code == 429
    assert blocked.json()["detail"]


def test_429_tells_the_client_when_to_retry(exhausted):
    _, blocked = exhausted
    assert blocked.status_code == 429
    assert "Retry-After" in blocked.headers, "429 without Retry-After: clients must guess"
    assert 1 <= int(blocked.headers["Retry-After"]) <= 60


def test_another_learner_is_not_affected(exhausted):
    with new_client("other") as c:
        assert c.post("/api/feedback/grade", json=GRADE).status_code == 200
```

Answer:

1. On the healthy app, what `Retry-After` value did the refused call get? Print it. Why is it a little under 60 and not exactly 60?
2. The fixture is `scope="module"` so the 31 calls happen once. What would go wrong, in terms of time and of the rate limit itself, if each test spent the budget separately?
3. Which learner ids are used, and why does that make the suite repeatable within a minute?
4. The in-process tests from lesson 13.3 (`Settings(rate_limit=30)` and a fake clock) cover things this live test does not. List two, and say why you would still keep this live test.

## Part 4: Cache correctness (15 min)

Append:

```python
# Part 4: cache correctness
def test_cache_hits_and_never_returns_another_lessons_answer():
    with new_client("cache") as c:
        c.delete("/api/cache")
        for lesson in ("m0-l1", "m3-l3", "m10-l1"):
            first = ask(c, lesson, "What does this lesson cover?")
            second = ask(c, lesson, "What does this lesson cover?")
            assert first["sources"] == [lesson], f"{lesson}: answered from {first['sources']}"
            assert second["meta"]["cached"] is True and second["answer"] == first["answer"]
            assert second["sources"] == [lesson]
```

The test checks two things together: the second identical request must be a hit (the cache works), and every answer must come from the lesson that was asked about (the cache is correct). Why does the loop go over three lessons with the same question, instead of three different questions?

## Part 5: Cost per conversation (15 min)

Append:

```python
# Part 5: cost
@pytest.fixture(scope="module")
def conversation():
    with new_client("cost") as c:
        c.delete("/api/cache")
        return run_conversation(c)


def test_input_tokens_per_call_within_budget(conversation):
    worst = max(t["input"] for t in conversation["turns"])
    assert worst <= MAX_INPUT_TOKENS_PER_CALL, f"{worst} input tokens in one call (budget {MAX_INPUT_TOKENS_PER_CALL})"


def test_conversation_cost_within_budget(conversation):
    assert conversation["cost_usd"] <= MAX_COST_PER_CONVERSATION, conversation
```

Run the conversation helper once on its own and fill in this table for your report: input tokens per turn, input total, output total, cost, and the input share of the cost (at $4 and $20 per million tokens). Then state, in one line, why the budgets are 8,000 and $0.25 (see lesson 13.5 section 3.1) and what you would do if a legitimate change raised the input to 8,500.

## Part 6: A small load test (15 min)

Append a load test. It uses four threads with their own learner ids, a new question for every request and a randomised pause. Keep it small: the practice machine is shared.

```python
# Part 6: a small load test
def run_load(workers=4, per_worker=8, think_s=0.2):
    results, stamp = [], uuid.uuid4().hex[:6]

    def worker(n):
        rng = random.Random(n)
        with new_client(f"load{n}") as c:
            for i in range(per_worker):
                start = time.perf_counter()
                r = c.post("/api/tutor/ask", json={"lesson_id": "m3-l3",
                                                   "question": f"Explain item {n * per_worker + i} (run {stamp})."})
                results.append((r.status_code, (time.perf_counter() - start) * 1000))
                time.sleep(rng.uniform(0.5, 1.5) * think_s)

    threads = [threading.Thread(target=worker, args=(n,)) for n in range(workers)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


def test_small_load_has_no_errors_and_meets_p95():
    results = run_load()
    codes = [s for s, _ in results]
    assert codes.count(200) == len(codes), f"non-200 responses: {sorted(set(codes))}"
    p95 = percentile([ms for _, ms in results], 95)
    assert p95 < ASK_P95_MS, f"p95 {p95:.0f} ms over {ASK_P95_MS} ms (n={len(results)})"
```

Questions for your report notes:

1. How many requests did the test send, and why is a p95 from that many requests weak evidence (lesson 13.1 section 3.3)?
2. Compute the throughput and the average number of requests in flight using Little's law. Is this a heavy load?
3. The test is a closed workload. Name one thing it cannot show you because of that, and one change that would make it more demanding without making it unsafe for a shared machine.
4. Which two choices in `run_load` stop the cache and the rate limiter from distorting the result?

## Part 7: Bug hunt, one flag at a time (30 min)

Run the whole suite against the healthy app first: ten tests, all passing. Then, for each flag below, stop the app, restart it with only that flag, run the suite, and record which tests fail and with what message.

```bash
QA_SHIFT_LAB_BUGS=perf_slow_stream uv run qa-shift
QA_SHIFT_LAB_BUGS=perf_no_retry_after uv run qa-shift
QA_SHIFT_LAB_BUGS=perf_cache_key_bug uv run qa-shift
QA_SHIFT_LAB_BUGS=cost_prompt_bloat uv run qa-shift
```

Restarting also clears the cache and the rate-limit windows, which is what you want between runs. Do not leave the app running with a bug when you finish: restart it without `QA_SHIFT_LAB_BUGS` and check `/api/health` shows an empty `lab_bugs`.

Fill in this table:

| Flag | Failing test(s) | Failure message | Why the other tests still pass |
|---|---|---|---|
| `perf_slow_stream` | | | |
| `perf_no_retry_after` | | | |
| `perf_cache_key_bug` | | | |
| `cost_prompt_bloat` | | | |

Then answer:

1. Which bug is caught by a *relative* check (a ratio) and which by an *absolute* budget? What would go wrong if you replaced the ratio in the streaming test by an absolute number of milliseconds?
2. Which bug would have gone unnoticed if your suite had only latency percentiles and answer-content checks?
3. Restart with all four flags together and run the suite. How many tests fail, and is any test failing that you did not expect? Explain the extra failure, if there is one.
4. For each bug, write the one measurement that would have caught it in production (a dashboard metric or an alert), not in a test.

## Part 8: The performance and cost report (15 min)

Write `perf_cost_report.md` (one page) with these sections:

| Section | Content |
|---|---|
| Scope and environment | Which app build, provider (demo), settings (rate limit value, cache cleared), machine, date. State that the demo provider simulates latency |
| SLOs and budgets | The targets from Part 1 and the token and cost budgets, with the reason for each |
| Baseline results | Table: TTFT (n, p50, p95, max), `/api/tutor/ask` latency (n, p50, p95, max), tokens and cost of the six-turn conversation, load test (requests, errors, throughput, p95), cache hit rate on a repeated workload |
| Rate limiter | Boundary, header and isolation results, with the `Retry-After` observed |
| Findings | One entry per bug: the flag, the symptom, the evidence (a number), the test that catches it, severity |
| Gaps and risks | What you did not test: streaming through a proxy, real providers, large-scale load, idempotency keys, cache expiry |
| Recommendations | Budgets in CI, alerts on tokens per request and on 429 rate, a cache correctness check in the release suite |

Rules for the report: every number has its sample size and conditions; percentiles are never averaged; cached and uncached results are reported separately; and nothing in it claims behaviour of a real model.

## Solutions

<details markdown="1">
<summary>Show answers for Parts 2 to 6</summary>

**Part 2.** (1) One stream is noisy; the median of 20 is a stable summary, and the test fails only if most streams are wrong. (2) With 20 values the nearest-rank p95 is rank 19, the second largest. It is a rough figure, and a p99 from 20 values would be the maximum. For a stronger claim, collect hundreds of streams. (3) A repeated question would be served from the cache after the first call, collapsing the latencies; asserting `cached is False` turns that assumption into a check. (4) On one healthy run the TTFT median share of total time was about 0.2 and the arrival spread about 0.77; the p95 of `/api/tutor/ask` over 25 calls was in the low hundreds of milliseconds. Your numbers will differ.

**Part 3.** (1) On one run the 30 calls took about 6 seconds and the refused call got a `Retry-After` of 55: the oldest of the 30 calls had been made a few seconds earlier, so the wait is the 60-second window minus the time since that call, rounded up, never below 1. (2) 31 calls per test would multiply the run time and, within a minute, would spend budget the other tests need. A module fixture makes the calls once. (3) A random suffix per learner: no test inherits another's usage and a rerun within a minute starts with a full budget. (4) The in-process tests can advance a fake clock (to test the sliding window and recovery after `Retry-After`), test the exact boundary at different limits, and run with each lab bug without restarting the app. The live test still checks the deployed configuration, the real HTTP stack and the header as a client sees it.

**Part 4.** With three different questions, each lesson would give a different cache key even if the lesson id were missing from the key. Using the same question for three lessons is what makes the key difference rely on `lesson_id` alone, so only that field can explain a difference in the answers.

**Part 5.** A typical healthy run: input tokens per turn about 6,700 to 6,950, input total about 41,000, output about 400 to 430, cost about $0.17, input share about 95%. The budgets give about 15% headroom on input and about 45% on cost. For a legitimate rise to 8,500, I would not silently raise the budget: I would find what was added, decide whether it is worth the cost (using the cost per 1,000 conversations), and then update the budget and the baseline together in one reviewed change.

**Part 6.** (1) 32 requests; the p95 is the 31st of 32 values, so it is within one step of the maximum, which means it is a rough figure. (2) About 10 to 11 requests per second with a mean latency of 0.14 to 0.15 s gives about 1.5 to 1.6 requests in flight, below the 4 workers: a light load, mostly think time. (3) A closed workload slows down when the server slows, so it hides overload and coordinated omission; an open arrival rate (a fixed number of new requests per second) or more workers with less think time would be more demanding, within what the machine can take. (4) A new question text per request (stamped with the run id) avoids cache hits, and one learner id per worker keeps each learner far below the rate limit.

</details>

<details markdown="1">
<summary>Show the bug table and answers for Part 7</summary>

| Flag | Failing test(s) | Typical failure message | Why the other tests pass |
|---|---|---|---|
| `perf_slow_stream` | `test_streams_really_stream` | "median TTFT share of total is 0.99" | Content, order and the `done` event are unchanged; `/api/tutor/ask` is not affected. `test_ttft_p95_within_slo` normally still passes because the held-back stream's TTFT is about 0.5 s, under the 800 ms target |
| `perf_no_retry_after` | `test_429_tells_the_client_when_to_retry` | "429 without Retry-After: clients must guess" | The limit is enforced exactly (status 429, correct boundary); only the header is missing |
| `perf_cache_key_bug` | `test_cache_hits_and_never_returns_another_lessons_answer` | "m3-l3: answered from ['m0-l1']" | Hits still work and are fast; only which lesson the answer came from is wrong |
| `cost_prompt_bloat` | `test_input_tokens_per_call_within_budget` and `test_conversation_cost_within_budget` | "32267 input tokens in one call (budget 8000)" and a conversation cost of about $0.79 | The answers are identical, latency on the demo does not depend on prompt size, so quality, latency and load tests pass |

1. The streaming bug is found by a ratio (TTFT share of total time, spread of arrivals), which holds on any machine speed; an absolute millisecond threshold would either miss the bug on a fast machine (a 490 ms TTFT is under the 800 ms SLO) or give false failures on a slow one. The cost bug is found by absolute budgets (tokens and dollars), because the question is "how much", not "how proportionally".
2. The cost bug (answers and latency identical) and, for a suite built on speed alone, the cache bug (hits are fast and well formed) and the missing header (status code correct).
3. With all four flags, six tests failed in one verified run: the four bugs account for five failures (the streaming test, the header test, the cache test and the two cost tests), and `test_ttft_p95_within_slo` also failed (TTFT p95 of 801 ms against the 800 ms target) because the bloated prompts and the held-back stream together pushed the first token just over the line. That extra failure is a borderline effect of an absolute threshold, not another bug, and it shows why a single absolute latency target is a weak detector. Your count may differ by one on that borderline test.
4. `perf_slow_stream`: TTFT as a share of total time, or TTFT percentiles against total time. `perf_no_retry_after`: count of 429 responses without `Retry-After` (and the retry rate of clients afterwards). `perf_cache_key_bug`: a sampled correctness check on cache hits, comparing a hit's source lesson with the requested one, reported with the hit rate. `cost_prompt_bloat`: input tokens per request (p50 and p95) with a rate-of-change alert.

</details>

<details markdown="1">
<summary>Show a model report outline</summary>

**Scope.** QA Shift 0.1.0, demo provider, default rate limit (30 per learner per 60 s), cache cleared before each test, shared practice machine. The demo simulates latency, so results are about the method and the app's behaviour, not a real model.

**Baseline (healthy build).** TTFT: n=20, p50 about 130 ms, p95 under 200 ms (about 20% of total time, arrivals spread across about 77% of total). `/api/tutor/ask`: n=25, p50 about 155 ms, p95 about 220 ms. Conversation of six turns: about 41,000 input and 420 output tokens, about $0.17, input about 95% of cost. Load: 32 requests, 0 errors, about 10 to 11 per second, p95 about 190 ms (rough: n=32). Cache: repeated workload hit rate 0.5 (6 of 12), 0 wrong answers. Rate limiter: 30 calls accepted, the 31st refused with 429 and `Retry-After` of 55 (30 calls had taken about 6 s); a second learner unaffected.

**Findings.** (1) `perf_slow_stream`: TTFT 99% of total, all tokens in a burst (about 490 ms to first token against about 130 ms healthy); severity medium (perceived latency); caught by `test_streams_really_stream`. (2) `perf_no_retry_after`: 429 without header; severity medium (retry storms, clients guessing); caught by `test_429_tells_the_client_when_to_retry`. (3) `perf_cache_key_bug`: answers served from another lesson, hit rate rises from 0.5 to 0.75 with 6 of 12 answers wrong; severity high (wrong content, appears as improved performance); caught by the cross-lesson test. (4) `cost_prompt_bloat`: input per call 6.7 thousand to 32 thousand, conversation cost $0.17 to $0.79 (4.6 times), answers identical; severity high (cost); caught by both budget tests.

**Gaps.** No streaming through a proxy, no real provider, no cache expiry (none implemented), no idempotency keys (none implemented), load far below any capacity limit, no soak test.

**Recommendations.** Run this suite in CI against each build; track tokens per request and cost per conversation with rate-of-change alerts; add a correctness sampler for cache hits; document the 429 contract including `Retry-After`; add a content version to the cache key.

</details>

## Done when

- `perf_lab/test_lab14.py` has ten tests and all ten pass against the healthy app (rate-limit tests skip only if you chose to run with a very high limit, and you said so in the report)
- You have run the suite once for each of the four flags and your bug table names the failing test, the message and the reason the other tests pass
- You restarted the app without any lab flag and `/api/health` shows an empty `lab_bugs`
- Your report gives sample sizes and conditions for every number, separates cached from uncached results, and does not claim anything about a real model
- You can explain, in two sentences each, why the cache bug looks like an improvement in a hit-rate dashboard and why the cost bug passes every quality test
