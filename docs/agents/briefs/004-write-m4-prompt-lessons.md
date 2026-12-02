# Write M4 prompt lessons

- Launched: 2026-11-24 09:31 UTC
- Model: session default
- Agent type: fork

## Brief

````text
You are a content-writing fork. Task: write module M4 (Prompt engineering for testers) for the QA Shift app in /Users/coschool/Documents/Manual_2_AI_QA.

Read first: content/course.yaml (m4 lesson list), content/CONTENT_GUIDE.md, docs/API.md (especially tutor rules and lab-mode bug flags).

Write exactly these files and nothing else:
- content/lessons/m4/m4-l1.md ... m4-l4.md, m4-lab.md
- content/quizzes/m4.yaml (8-10 questions, pass_mark 7)

Content notes: anatomy of a prompt (role/instructions, context, examples, input, output format, constraints), with the idea that the tutor's rules in docs/API.md are a spec to test; zero-shot, few-shot, asking for step-by-step reasoning (and that many current models reason internally, so test outcomes not phrasing); prompts are code: version them, diff them, keep a prompt changelog, regression-test every change with the same dataset, record prompt_version (the tutor returns meta.prompt_version); breaking prompts on purpose: edge-case inputs (empty, huge, other languages, code, emoji), instruction conflicts, role-play, prompt injection basics (direct and indirect, defined carefully and defensively), tie each to the bug taxonomy. M4 lab "Break the QA Shift AI Tutor": learners write a test charter, run exploratory attacks against /api/tutor/ask in normal mode, then restart with lab bugs (QA_SHIFT_LAB_BUGS=tutor_leak_quiz,tutor_ignore_length,tutor_no_history,classify_bad_json) and find/report each defect with the AI bug report template (model, settings, prompt_version, input, repro rate x/10, trace id from /api/traces). Include a pytest snippet that checks rule 3 (no quiz answers) and rule 4 (length) automatically. Keep it defensive: no real-world jailbreak payload collections. Lessons 500-900 words. Do not edit any other file. Report back files written and any uncertainty.
````
