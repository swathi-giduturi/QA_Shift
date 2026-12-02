# Write M6 functional testing

- Launched: 2026-11-24 09:50 UTC
- Model: session default
- Agent type: fork

## Brief

````text
You are a content-writing fork. Task: write module M6 (Functional testing of LLM features, Phase 2) for QA Shift in /Users/coschool/Documents/Manual_2_AI_QA.

Read first: content/course.yaml (m6 lesson list), content/CONTENT_GUIDE.md, docs/API.md (tutor rules, classify, Phase 2 judge endpoints, all lab bug flags), and skim content/lessons/m4/m4-lab.md and content/lessons/m1b/m1b-lab2.md to avoid repeating them.

Write exactly: content/lessons/m6/m6-l1.md ... m6-l4.md, content/lessons/m6/m6-lab.md, content/quizzes/m6.yaml (10 questions, pass_mark 7). Create the m6 folder. Touch nothing else.

Coverage: 6.1 chat: multi-turn scripts, memory/history checks, context carry-over, persona/tone consistency, conversation length limits, the tutor_no_history bug as an example; scripted conversations as test data. 6.2 summarisation and extraction: coverage of key points, no invented facts, length, field-level precision/recall for extraction, null handling. 6.3 classification and structured output: confusion matrix per class (links to M2), schema conformance rate, invalid JSON handling (/api/tutor/classify 502, classify_bad_json), enum drift, confidence calibration. 6.4 refusals and scope: should-refuse vs should-answer sets, over-refusal and under-refusal rates, borderline cases, refusal wording checks. Lab 7 "A DeepEval suite for the AI Tutor": install deepeval, write test cases for /api/tutor/ask and /api/course-tutor/ask covering rules 1-6, using deterministic checks plus one GEval-style judged metric; note that judged metrics need a model API key, so also provide a fallback where the judge is QA Shift's own /api/judge via a small custom scorer function in plain pytest; mark DeepEval code Illustrative and tell learners to check current DeepEval docs for exact class names. Solutions in <details>. Lessons 600-900 words. Report files written and any uncertainty.
````
