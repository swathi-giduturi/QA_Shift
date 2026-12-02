# Phase 5 demo behaviour (for lesson writers)

Spec: "Phase 5 features" and "Phase 5 implementation notes" at the end of docs/API.md.
Pages: /requests/{id}, /monitor. CLI: `uv run qa-shift-eval`. Tests: tests/test_phase5_features.py.
The practice server runs with a high rate limit while lessons are written; lessons describe the
default (30 calls per learner per minute). Use `DELETE /api/monitor/data` to clear simulated data
you create, or use in-process clients with temporary databases.

## Spans (root span is named after the route, e.g. "POST /api/tutor/ask")
| Endpoint | Child spans |
|---|---|
| tutor, cache miss | cache.lookup, retrieval, llm.call |
| tutor, cache hit | cache.lookup |
| secure tutor | guard.input, retrieval, llm.call, guard.output (only guard.input when input blocked) |
| stream | retrieval, llm.call |
| classify, judge, compare, grader | llm.call |
| course tutor | retrieval (bm25), llm.call |
| agent | llm.call and tool.<name> per step |
| coach | handoff and llm.call |
Not traced: playground endpoints, /api/guard/check. Canary and masked personal data never stored;
the stored request keeps a `canary_leak` flag.

## Simulator (seed 7, n=100; baseline from normal seed 1)
One visit = classify + tutor or secure tutor (two requests). Simulated traffic skips the rate limit
and demo sleep; adds seeded synthetic latency; some visits get injected 503s and slow calls.
Extra params: spread_minutes (simulate), seed (evaluate), include_simulated (dashboard).
| Profile | tutor / secure / classify | Produces | Alerts firing |
|---|---|---|---|
| normal | 86 / 14 / 100 | drift 0.002 | none |
| drift | 86 / 14 / 100 | refusals 25%, thumbs-down 39%, eval pass 76%, drift 1.09 | thumbs-down, online eval, drift |
| attack | 47 / 53 / 100 | guard block 96%, drift 0.42 (topic mix shifts) | guard block, drift |
| mixed | 72 / 28 / 100 | errors 11%, p95 4.7 s | error, p95, thumbs-down, online eval, guard block, drift |
At n=200 mixed no longer fires thumbs-down or online eval. Cost alert ($0.02/request) only fires
with cost_prompt_bloat (~$0.037).

## Default alert rules (content/monitoring/alerts.yaml)
error rate > 5% / 15 min (min 20 requests); p95 > 2500 ms / 15 min (20); thumbs-down > 30% /
60 min (10 ratings); online-eval pass < 90% / 60 min (10); guard block > 20% / 15 min (10 secure
requests); drift PSI > 0.25 / 60 min (30 classified); cost/request > $0.02 / 60 min (20).

## Metric definitions
error_rate counts 5xx only (404, 429 stored but not counted). Online refusal-correctness trusts the
classifier. PSI uses +0.5 smoothing per topic.

## CI eval gate
Dataset content/datasets/tutor_eval.jsonl (21 samples); evals/gate.yaml; evals/baseline.json (v1).
- tutor-v1: pass rate 1.000, Wilson lower bound 0.965 vs required 0.950: PASS (exit 0)
- tutor-v2 (QA_SHIFT_TUTOR_PROMPT=tutor-v2): pass rate 0.333 (lower bound 0.251); 14 samples drop
  1.00 -> 0.00; answers 200-230 words fail max_words; 3 quiz samples stop giving a hint; hard rules
  still pass: FAIL (exit 1). meta.prompt_version and llm.call span show tutor-v2.
- Example workflow: .github/workflows/evals.yml (not run on GitHub).

## Bugs
| Flag | Planted |
|---|---|
| trace_missing_spans | recorder drops guard.* and retrieval spans (guards still run) |
| monitor_silent_errors | failed requests filtered out before metrics |
| monitor_sampling_bias | evals consider only cache hits and answers under 60 words |
| monitor_stale_baseline | drift compares the window with itself |
| alert_threshold_inverted | comparison operators swapped |
| rating_lost | thumbs-down with a comment returns stored: true but is not written |
| eval_gate_average_only | only the plain average; per-sample and hard-rule checks marked skipped |
| eval_gate_single_run | one run at temperature 0.9, judged at face value (no Wilson bound) |

Caveat: eval_gate_single_run did NOT visibly flap on the demo (v1 passed 20 of 20 single runs at
0.9). Teach the flake risk with the statistics (single run, no interval) and say the demo is too
stable to show it; real models will flap.

Not verified: /monitor buttons in a browser (API tests and JS syntax only); GitHub Actions run.
