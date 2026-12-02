# Write M15 monitoring lessons

- Launched: 2026-11-25 09:59 UTC
- Model: opus
- Agent type: general-purpose

## Brief

````text
Write one new course module to the v2 depth standard. First read /Users/coschool/Documents/Manual_2_AI_QA/docs/drafts/REWRITE_BRIEF.md and follow it, with these differences: the files are NEW (no v1 to back up); before writing, read docs/drafts/PHASE5_DEMO_NOTES.md and the Phase 5 sections at the end of docs/API.md.

Module M15 "Monitoring and online evals" (Phase 5, folder content/lessons/m15/, create it). Files:
- m15-l1.md (15.1 Metrics and dashboards for LLM features): quality, safety, latency, cost and usage metrics; leading vs lagging indicators; rates with denominators and minimum sample sizes; time buckets; the QA Shift /monitor dashboard and how each metric is defined (error rate counts 5xx only, and so on).
- m15-l2.md (15.2 Online evals and sampling): sampled rule checks and judges on live traffic, sampling strategies (random, stratified, risk-based), sample size and confidence, judge cost, sampling bias (monitor_sampling_bias), the classifier-trust caveat.
- m15-l3.md (15.3 Drift detection): input drift, output drift, concept drift, population stability index computed in plain Python with smoothing, thresholds and their trade-offs, baselines and when to reset them, monitor_stale_baseline, what drift does and does not tell you.
- m15-l4.md (15.4 User feedback loops): thumbs, comments, implicit signals, biases in who gives feedback, turning production failures into eval cases, rating_lost.
- m15-l5.md (15.5 Alerting and incident response): alert design (symptom vs cause, minimum samples, windows, severity), alert fatigue, runbooks, triage of an AI incident, post-incident evals, alert_threshold_inverted and monitor_silent_errors, testing the alerts themselves.
- m15-lab.md (Lab 16 Run QA Shift in production): set a baseline from normal traffic, run each simulator profile, read the dashboard and alerts, run online evals, rate answers, then restart with each monitoring lab bug (monitor_silent_errors, monitor_sampling_bias, monitor_stale_baseline, alert_threshold_inverted, rating_lost) and show which checks catch each; an incident report; solutions in <details>.
- content/quizzes/m15.yaml: 12 scenario questions, pass_mark 9, correct answers in random positions, quote any text containing a colon.

Rules: compute every number in Python; never write a literal "TASK: " marker; attack or off-topic strings only in code blocks; prefer in-process clients with temporary databases for simulations, and clean up anything you write to the practice server (DELETE /api/monitor/data). Other helpers are writing M14 and M16 at the same time: tests/test_content.py may fail only for their missing files; everything else in `uv run pytest -q` must pass.
````
