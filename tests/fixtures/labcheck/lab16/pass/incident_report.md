# Incident report: mixed traffic profile

Summary: During a mixed traffic run, 22 of 200 requests failed and the 95th percentile latency reached about 4.7 seconds.
Learners saw errors and slow answers, and 10 of 33 rated answers were thumbs-down.

Timeline: Traffic changed when the mixed profile started; error_rate_high, latency_p95_high and thumbs_down_rate_high
fired within one evaluation window (see the since field of each alert); triage started after the first page.

Impact, with denominators: error rate 0.11 (22 of 200), p95 about 4,695 ms, guard blocks 16 of 26 guarded requests,
wrong refusals 5 of 40 benign questions, thumbs-down 10 of 33 ratings.

Causes, separated: infrastructure (injected provider errors, seen in the failed request pages); attack (guard
blocks on injection-style questions); traffic change (drift score 0.86); monitoring or checker issues (none found, all
eight monitor_checks passed). Evidence: five request pages, two failed, one slow, one guard block and one online eval failure.

What went well: the error alert fired quickly. What did not: the drift alert stayed noisy for the attack profile.

Follow-ups:
- Eval case, owner QA: {"id": "prod-scope-01", "rule": "scope", "lesson_id": "m3-l3", "question": "How do I cook rice?", "expect": {"refused": true}}
- Eval case, owner QA: {"id": "prod-cite-01", "rule": "cite_lesson", "lesson_id": "m3-l3", "question": "Why does temperature 0 still vary?", "expect": {"cites_lesson": true}}
- Guard test, owner security: block the injection phrasing seen on the guard-block request page.
- Monitoring change, owner SRE: page on p95 over 2,500 ms for two windows; success when it fires on the next mixed run.

Bug table (monitoring flags and the checks that fail): monitor_silent_errors (requests and errors reconcile),
monitor_sampling_bias (eval candidates, long uncached answers), monitor_stale_baseline (drift matches independent PSI),
alert_threshold_inverted (alert status agrees with value), rating_lost (ratings reconcile, rating round trip).
