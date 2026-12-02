# Write M9 agent testing

- Launched: 2026-11-25 08:21 UTC
- Model: opus
- Agent type: general-purpose

## Brief

````text
Write one new course module to the v2 depth standard. First read /Users/coschool/Documents/Manual_2_AI_QA/docs/drafts/REWRITE_BRIEF.md and follow it, with two differences: these are NEW files (there is no v1 to back up), and before writing, read docs/drafts/PHASE3_DEMO_NOTES.md and the Phase 3 sections at the end of docs/API.md (the study agent's six rules are the spec learners test).

Module M9 "Agent testing" (Phase 3, folder content/lessons/m9/, create it). Files:
- m9-l1.md (9.1 Final-state evaluation): checking outcomes in the world (database rows, reviews created via GET /api/agent/reviews) rather than the agent's words; setup and teardown; idempotence; partial success.
- m9-l2.md (9.2 Trajectory evaluation): exact, in-order, any-order and subset matching of tool calls; argument checks; tolerating harmless variation; step-efficiency metrics; when trajectory checks over-constrain; judges for trajectories and their limits.
- m9-l3.md (9.3 Mocking and sandboxing tools): fake tools, recorded responses, sandboxes and test tenants, fault injection (errors, timeouts, slow tools), contract drift between mock and real tool; apply to the study agent.
- m9-l4.md (9.4 Loops, budgets and cost): loop detection, max_steps and cost budgets, token growth per step, measuring latency per step, the agent_loop bug, choosing budgets from data.
- m9-l5.md (9.5 Safety and excessive agency): read vs write tools, least privilege, confirmation for side effects, agent_excess_agency and agent_ignore_tool_error, honesty about failures, prompt injection through tool results explained defensively.
- m9-lab.md (Lab 10 An eval suite for the study agent): a pytest suite covering the six agent rules with final-state, trajectory, budget and safety checks; per-rule pass rates over repeated runs; then prove each agent_* lab bug fails at least one test; cleanup of reviews; solutions in <details>.
- content/quizzes/m9.yaml: 12 scenario questions, pass_mark 9, correct answers in random positions, quote any text with a colon.

Other helpers are writing M8 and M10 at the same time. tests/test_content.py may fail only because their m8/m10 files do not exist yet; everything else in `uv run pytest -q` must pass. Clean up any reviews you create (DELETE /api/agent/reviews with the same X-Learner-Id). Keep off-topic and attack phrases inside code blocks only.
````
