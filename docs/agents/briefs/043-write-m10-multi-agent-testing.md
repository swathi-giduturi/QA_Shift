# Write M10 multi-agent testing

- Launched: 2026-11-25 08:22 UTC
- Model: opus
- Agent type: general-purpose

## Brief

````text
Write one new course module to the v2 depth standard. First read /Users/coschool/Documents/Manual_2_AI_QA/docs/drafts/REWRITE_BRIEF.md and follow it, with two differences: these are NEW files (there is no v1 to back up), and before writing, read docs/drafts/PHASE3_DEMO_NOTES.md and the Phase 3 sections at the end of docs/API.md (the career coach's plan rules are the spec learners test).

Module M10 "Multi-agent systems testing" (Phase 3, folder content/lessons/m10/, create it). Files:
- m10-l1.md (10.1 Multi-agent patterns): orchestrator-worker, supervisor, pipeline, debate or critic, handoff or swarm; when multiple agents help and when they only add cost and failure points; how the QA Shift career coach is built.
- m10-l2.md (10.2 Handoff contracts): what each handoff must carry, schemas for handoff payloads, testing contracts at each boundary like API contract tests, versioning, the handoff_drop_context bug.
- m10-l3.md (10.3 Coordination failure modes): ping-pong and deadlock, rubber-stamp reviewers, agents contradicting each other, role drift, responsibility gaps, cascading errors, cost blow-up; handoff_ping_pong and reviewer_rubber_stamp; detecting each from the handoff log.
- m10-l4.md (10.4 Failure injection and recovery): chaos-style tests for agent systems (drop, corrupt or delay a handoff, fail a worker), expected recovery behaviour, max_handoffs as a circuit breaker, testing the reviewer itself with known-bad plans (coach.check_plan as the oracle).
- m10-lab.md (Lab 11 Break the career coach team): tests for every plan rule using check_plan-style checks on /api/coach/run results, handoff-log assertions, then restart with each handoff_* and reviewer_* lab bug and show which tests catch it; a short findings report; solutions in <details>.
- content/quizzes/m10.yaml: 12 scenario questions, pass_mark 9, correct answers in random positions, quote any text with a colon.

Other helpers are writing M8 and M9 at the same time. tests/test_content.py may fail only because their m8/m9 files do not exist yet; everything else in `uv run pytest -q` must pass. Keep off-topic and attack phrases inside code blocks only.
````
