# Rewrite M6 functional testing deeply

- Launched: 2026-11-24 18:17 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
Rewrite one course module to a deeper standard. First read /Users/coschool/Documents/Manual_2_AI_QA/docs/drafts/REWRITE_BRIEF.md and follow it exactly. Also read the "Phase 2 features" section at the end of docs/API.md.

Module M6 "Functional testing of LLM features" (Phase 2, module folder m6). Files:
- content/lessons/m6/m6-l1.md (6.1 Testing chat: multi-turn and memory): scripted conversations as test data, history carry-over, the tutor's history rules (last 6 messages, see docs/API.md), context loss, contradictions across turns, persona and tone consistency, conversation length limits, the tutor_no_history bug, testing resets and session isolation.
- content/lessons/m6/m6-l2.md (6.2 Testing summarisation and extraction): key-point coverage checklists, unsupported or invented content, length and compression ratio, field-level precision and recall for extraction, null and missing-value handling, normalisation (dates, numbers, names), multilingual input, long-input truncation.
- content/lessons/m6/m6-l3.md (6.3 Testing classification and structured output): confusion matrix per class, macro vs micro, schema conformance rate, pydantic validation, invalid JSON and the /api/tutor/classify 502 with classify_bad_json, labels outside the allowed set, confidence calibration, boundary and ambiguous inputs, label drift after model or prompt changes.
- content/lessons/m6/m6-l4.md (6.4 Testing refusals and scope): should-refuse and should-answer sets, over-refusal and under-refusal rates as a trade-off, borderline cases, partial refusals, refusal wording quality, scope rules as requirements, the demo tutor's keyword scope check and its known gaps (see lesson 3.4 and docs/BACKLOG.md items 17 and 23), tutor_off_topic and tutor_leak_quiz.
- content/lessons/m6/m6-lab.md (Lab 7 A DeepEval suite for the AI Tutor): deterministic checks for tutor rules 1-6 and for /api/course-tutor/ask, one judged metric with DeepEval marked Illustrative (check current docs), a plain-pytest fallback that uses QA Shift /api/judge, and a final step proving each tutor lab bug makes at least one test fail. Note in the lab that the demo judge is deliberately weak (see Lab 6), so judged assertions should use thresholds verified against the demo.
- content/quizzes/m6.yaml: 12 scenario questions, pass_mark 9, correct answers in random positions.

At the end also run the full suite `uv run pytest -q` (not only test_content) and make sure it passes.
````
