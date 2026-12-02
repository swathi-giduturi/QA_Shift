# Write M17 AI for testing

- Launched: 2026-11-25 11:36 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
Write one new course module to the v2 depth standard. First read /Users/coschool/Documents/Manual_2_AI_QA/docs/drafts/REWRITE_BRIEF.md and follow it, with these differences: the files are NEW (no v1 to back up); before writing, read docs/drafts/PHASE6_DEMO_NOTES.md and the Phase 6 sections at the end of docs/API.md; quiz options must follow the length-balance rule in content/CONTENT_GUIDE.md (tests/test_content.py enforces it).

Module M17 "AI for testing" (Phase 6, folder content/lessons/m17/, create it). Files:
- m17-l1.md (17.1 Generating test cases from requirements): prompting for test design techniques (partitions, boundaries, negative and security cases), coverage checking against the requirement, reviewing generated cases, using /api/testgen; testgen_happy_path_only.
- m17-l2.md (17.2 AI-written test code and how to review it): coding assistants for Selenium, Playwright and pytest; a review checklist (asserts on behaviour, no tautologies, real APIs, determinism, cleanup, secrets); testgen_tautology and testgen_hallucinated_api; ownership of generated code.
- m17-l3.md (17.3 Mutation testing: measuring generated tests): mutation testing concepts, mutation score, equivalent mutants, the QA Shift mutation endpoint where lab bugs act as mutants, interpreting the score table, tools such as mutmut described conceptually (mark Illustrative).
- m17-l4.md (17.4 Synthetic test data and its traps): generating eval data and personas, variety, duplicates and near-duplicates, contamination of eval sets, privacy of seeds drawn from production, review and labelling; synth_duplicates and synth_contamination with detection code.
- m17-l5.md (17.5 Agentic and AI-assisted UI testing): agents driving browsers (Playwright MCP and similar, described conceptually; mark details Illustrative and version-sensitive), self-healing locators and their risks, exploratory agents, using QA Shift's data-testid pages as the target with ordinary Playwright code, when not to use AI.
- m17-lab.md (Lab 18 Grade the test generator): generate suites for two requirement sets, review them with the checklist, compute mutation scores, then restart with each testgen_* bug and show how the scores and review findings change; generate synthetic data and detect duplicates and contamination with the synth_* bugs; a short evaluation report on whether the generator is fit for use; solutions in <details>.
- content/quizzes/m17.yaml: 12 scenario questions, pass_mark 9, correct answers in random positions, balanced option lengths, quote any text containing a colon.

Rules: never write a literal "TASK: " marker; attack or off-topic strings only in code blocks; one mutation job runs at a time, so run them sequentially. Other helpers are writing M18 and the capstone at the same time: tests/test_content.py may fail only for their missing files; everything else in `uv run pytest -q` must pass.
````
