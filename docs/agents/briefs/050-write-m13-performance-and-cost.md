# Write M13 performance and cost

- Launched: 2026-11-25 09:06 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
Write one new course module to the v2 depth standard. First read /Users/coschool/Documents/Manual_2_AI_QA/docs/drafts/REWRITE_BRIEF.md and follow it, with these differences: the files are NEW (no v1 to back up); before writing, read docs/drafts/PHASE4_DEMO_NOTES.md and the Phase 4 sections at the end of docs/API.md.

Module M13 "Performance and cost" (Phase 4, folder content/lessons/m13/, create it). Files:
- m13-l1.md (13.1 Latency anatomy: TTFT, throughput, percentiles): time to first token, tokens per second, end-to-end latency, where time goes (network, queue, prompt processing, generation, tools), p50/p95/p99 computed in Python, why averages lie, SLOs.
- m13-l2.md (13.2 Streaming responses): server-sent events, measuring TTFT from the client with httpx streaming against /api/tutor/stream, perf_slow_stream, partial-output and cancellation testing, UI implications.
- m13-l3.md (13.3 Rate limits, retries and backoff): provider and app rate limits, 429 and Retry-After, exponential backoff with jitter, retry budgets, idempotency, testing the app's limit (30 per learner per 60 s by default) and perf_no_retry_after.
- m13-l4.md (13.4 Caching and its correctness): exact vs semantic caching, cache keys and what must be in them, staleness, cross-user and cross-context leakage, perf_cache_key_bug, testing hit rates and correctness together.
- m13-l5.md (13.5 Cost budgets and load testing): token accounting and cost per request and per conversation via /api/usage, cost_prompt_bloat, budgets and alerts, load testing with Locust or k6 (mark tool code Illustrative and version-sensitive), designing load profiles, what to measure under load.
- m13-lab.md (Lab 14 Load and cost test QA Shift): measure TTFT and p95 latency, test the rate limiter and Retry-After, test cache correctness across lessons, measure cost per conversation, a small load test, then restart with perf_cache_key_bug, perf_no_retry_after, perf_slow_stream and cost_prompt_bloat and show which test catches each; a performance and cost report; solutions in <details>.
- content/quizzes/m13.yaml: 12 scenario questions, pass_mark 9, correct answers in random positions, quote any text containing a colon.

Notes: the practice server currently runs with QA_SHIFT_RATE_LIMIT=100000 so writers are not blocked; test the default 30-per-minute behaviour in-process (Settings(rate_limit=30)) and describe the default in lessons. Keep any load test you run small (it shares the machine). Never write a literal "TASK: " marker anywhere; attack or off-topic strings only in code blocks. Other helpers are writing M11 and M12 at the same time: tests/test_content.py may fail only for their missing files; everything else in `uv run pytest -q` must pass.
````
