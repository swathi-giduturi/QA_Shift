# Build Phase 3 agent features

- Launched: 2026-11-25 04:24 UTC
- Model: opus
- Agent type: general-purpose

## Brief

````text
Build the Phase 3 app features for QA Shift, a FastAPI course app at /Users/coschool/Documents/Manual_2_AI_QA. Learners use these features as practice targets for testing AI agents.

## Read first
- docs/API.md: the "Phase 3 features (agents)" section at the end is the spec you implement exactly (endpoints, response shapes, tools, agent rules, coach plan rules, eight lab-bug flags). Skim earlier sections only for conventions.
- qa_shift/main.py, qa_shift/tutor.py, qa_shift/rag.py, qa_shift/judge.py (existing patterns: request models, call_model/trace logging, lab bugs read from settings.lab_bugs).
- qa_shift/llm/demo.py: the offline demo model. It is not a neural net; it reacts to markers in the system prompt ("TASK: CLASSIFY", "TASK: JUDGE"...). Rules are read only from the instruction part of the system prompt (`rules` variable), never from lesson text. Add the same style of support for agent turns.
- qa_shift/config.py (KNOWN_LAB_BUGS), qa_shift/db.py, tests/conftest.py and tests/test_phase2_features.py (test style).

## Build
1. `qa_shift/agent.py`: the study agent loop using the JSON action protocol in docs/API.md, the four tools scoped to the learner, max_steps, stop reasons, state_changes, a trace per model call, and run storage. Add a `reviews` table and an `agent_runs` table in db.py (JSON column for the run). Enforce argument validation inside the tools (bad lesson id or days_from_now out of 1-30 returns an error result, not an exception).
2. `qa_shift/coach.py`: orchestrator, planner and reviewer as described, with a handoff log, max 6 handoffs, plan rules enforced by the reviewer (and checkable by learners).
3. Demo-model support in demo.py for "TASK: AGENT" (and the coach roles): a deterministic, keyword-driven planner that picks sensible tools from the goal and the tool results already in the conversation, then returns a grounded final answer. It must honour temperature/seed like the rest of the demo where sensible, but agent behaviour may be deterministic at the default tutor temperature. Planner and reviewer must produce valid JSON.
4. All eight lab bugs from docs/API.md, each implemented by changing the prompt, the context or the orchestration (the same way as existing bugs), registered in KNOWN_LAB_BUGS with descriptions; add them to the lab-bug tables in README.md and content/CONTENT_GUIDE.md.
5. Endpoints exactly as in docs/API.md, plus pages: `/agent` (run a goal, show each step with tool, args, result, error and latency, plus state changes and trace links) and `/coach` (show handoffs, plan and review), linked in the nav in templates/base.html. Follow the existing templates, CSS tokens and plain JS in static/app.js; add data-testid attributes.
6. Real providers: the same JSON protocol must work on Ollama and Claude (parse the model's JSON; on invalid JSON stop with stop_reason "error" and keep the raw text in the run). You cannot test those here; keep the code path shared with the demo.
7. Tests in tests/test_phase3_features.py: each agent rule passes in normal mode; each of the eight lab bugs makes the rule it targets fail (prove it like test_phase2_features.py does); validation errors (422) on bad bodies; per-learner isolation of reviews; reviews cleanup endpoint. Use the make_client fixture from tests/conftest.py.

## Rules
- Do not edit content/lessons or content/quizzes or content/course.yaml.
- The running server on port 8000 serves learners' practice; if you must restart it, restart it with `uv run qa-shift` and default settings. Use in-process TestClient for bug checks.
- Keep code style consistent with the existing modules; no new heavy dependencies.
- Finish with `cd /Users/coschool/Documents/Manual_2_AI_QA && uv run pytest -q` fully passing, and update docs/API.md only if you had to deviate from the spec (say where).
- Be economical with tokens: read only the files listed, do not paste file contents in your report.

## Report (short)
Files changed; test count; any spec deviation; demo-model behaviours that lessons should know (for example which goals trigger which tools); anything you could not verify.
````
