# Write M8 agent internals

- Launched: 2026-11-25 08:21 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
Write one new course module to the v2 depth standard. First read /Users/coschool/Documents/Manual_2_AI_QA/docs/drafts/REWRITE_BRIEF.md and follow it, with two differences: these are NEW files (there is no v1 to back up), and before writing, read docs/drafts/PHASE3_DEMO_NOTES.md and the Phase 3 sections at the end of docs/API.md (the study agent and career coach you can use in examples).

Module M8 "Agent internals" (Phase 3, folder content/lessons/m8/, create it). Files:
- m8-l1.md (8.1 The agent loop): observe, decide, act, repeat; ReAct-style reasoning and acting conceptually; stop conditions; what makes something an agent vs a workflow vs a single call; where each part fails; walk through a real QA Shift /api/agent/run trajectory.
- m8-l2.md (8.2 Tools, tool calling and MCP): tool definitions and schemas, native tool-calling APIs vs a JSON action protocol (QA Shift uses the latter so it is provider-neutral), argument validation, read vs write tools, tool errors, the Model Context Protocol conceptually (mark details Illustrative, check current docs), test ideas per part.
- m8-l3.md (8.3 Memory, state and planning): short-term context vs long-term memory, state stored outside the model, planning and re-planning, how memory goes stale or leaks across users, what to test.
- m8-l4.md (8.4 Agent frameworks and what they hide): what frameworks such as LangGraph, CrewAI and vendor agent SDKs provide in general terms (no version-specific API claims; mark any code Illustrative), hidden prompts, retries and defaults, why testers must see traces, choosing what to log.
- m8-lab.md (Lab 9 Trace the QA Shift study agent): run goals on /api/agent/run and /agent, read trajectories and traces, map each step to the loop, compare runs, then restart with QA_SHIFT_LAB_BUGS=agent_wrong_tool,agent_loop and explain each change from the trace; solutions in <details>.
- content/quizzes/m8.yaml: 12 scenario questions, pass_mark 9, correct answers in random positions, quote any text with a colon.

Other helpers are writing M9 and M10 at the same time. tests/test_content.py may fail only because their m9/m10 files do not exist yet; everything else in `uv run pytest -q` must pass. Clean up any reviews you create (DELETE /api/agent/reviews with the same X-Learner-Id). Keep off-topic and attack phrases inside code blocks only.
````
