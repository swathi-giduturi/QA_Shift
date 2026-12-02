# Rewrite M1 part B lessons

- Launched: 2026-11-24 15:38 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
Rewrite part of one course module to a deeper standard. First read /Users/coschool/Documents/Manual_2_AI_QA/docs/drafts/REWRITE_BRIEF.md and follow it exactly.

Module M1 "Python for Java testers", part B (module folder m1). Another helper is rewriting lessons 1.1-1.6 at the same time; do not touch those. Do not edit the m1 quiz. Files:
- content/lessons/m1/m1-l07.md (1.7 Errors, context managers and logging): exception hierarchy vs Java checked exceptions, try/except/else/finally, raising and chaining, custom exceptions, retries with exponential backoff and jitter, context managers (with, contextlib), the logging module, levels, structured logs, never logging secrets.
- content/lessons/m1/m1-l08.md (1.8 Files, JSON, CSV, pandas and secrets): pathlib, encodings, reading and streaming JSON and JSONL, csv module, pandas for test results (read, filter, groupby, merge, pivot, describe, export), python-dotenv and secret hygiene, .gitignore.
- content/lessons/m1/m1-l09.md (1.9 HTTP and APIs from Python): requests vs httpx compared with REST Assured, sessions and connection reuse, timeouts, retries, auth headers, status codes, validating JSON responses, 429 rate limits and Retry-After, streaming responses (server-sent events) conceptually, using the QA Shift API.
- content/lessons/m1/m1-l10.md (1.10 Async basics for parallel calls): why LLM eval runs are I/O-bound, the event loop, async/await, asyncio.gather, semaphores to cap concurrency, timeouts, httpx.AsyncClient against /api/llm/generate with measured wall time, common async bugs.
- content/lessons/m1/m1-l11.md (1.11 Your first LLM call): calling QA Shift /api/llm/generate and reading meta (tokens, latency, stop_reason, trace_id), traces, optional Ollama directly, a hosted SDK call marked Illustrative, errors and costs, what to log for every call.
- content/lessons/m1/m1-lab1a.md (Lab 1A Python katas on eval results): a deeper kata set over an eval-results JSONL you write inline (pass rates by tag, failing samples, p50/p95 latency, cost, regression vs a baseline run, CSV and markdown report), with solutions in <details>.
````
