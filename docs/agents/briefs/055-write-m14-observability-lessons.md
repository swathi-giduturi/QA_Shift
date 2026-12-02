# Write M14 observability lessons

- Launched: 2026-11-25 09:59 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
Write one new course module to the v2 depth standard. First read /Users/coschool/Documents/Manual_2_AI_QA/docs/drafts/REWRITE_BRIEF.md and follow it, with these differences: the files are NEW (no v1 to back up); before writing, read docs/drafts/PHASE5_DEMO_NOTES.md and the Phase 5 sections at the end of docs/API.md.

Module M14 "Observability and tracing" (Phase 5, folder content/lessons/m14/, create it). Files:
- m14-l1.md (14.1 What to log for LLM features): request and response, prompt version, model and settings, tokens, latency, tool calls, retrieval results, guard decisions, user feedback; what not to log (secrets, personal data); sampling and retention; log levels; cost of logging.
- m14-l2.md (14.2 Traces, spans and OpenTelemetry): trace and span concepts, parent-child trees, attributes, status, context propagation across services, the OpenTelemetry model and GenAI semantic conventions at a conceptual level (mark attribute names Illustrative and version-sensitive), QA Shift span trees per endpoint and /api/otel/export.
- m14-l3.md (14.3 Debugging from a trace): reading a waterfall, finding where latency and errors come from, linking a learner complaint to a request_id, root-cause walkthroughs on QA Shift (cache hit vs miss, guard block, agent tool error, coach handoffs), trace_missing_spans.
- m14-l4.md (14.4 Observability tools and privacy in logs): tools such as Langfuse, Arize Phoenix and LangSmith described conceptually (no version-specific API claims; mark any code Illustrative), choosing a tool, masking and redaction in traces, access control, the QA Shift privacy findings (backlog items 31 and 48) as examples.
- m14-lab.md (Lab 15 Instrument and debug QA Shift): generate requests across endpoints, read span trees and the export, write checks that every endpoint emits the expected spans and never stores the canary, debug three planted incidents from traces, then restart with QA_SHIFT_LAB_BUGS=trace_missing_spans and show which checks catch it; solutions in <details>.
- content/quizzes/m14.yaml: 12 scenario questions, pass_mark 9, correct answers in random positions, quote any text containing a colon.

Rules: never write a literal "TASK: " marker; attack or off-topic strings only in code blocks; clean up simulated data you create (DELETE /api/monitor/data) or use in-process clients with temporary databases. Other helpers are writing M15 and M16 at the same time: tests/test_content.py may fail only for their missing files; everything else in `uv run pytest -q` must pass.
````
