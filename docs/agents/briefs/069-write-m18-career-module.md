# Write M18 career module

- Launched: 2026-11-25 11:36 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
Write one new course module to the v2 depth standard, adapted for a career module. First read /Users/coschool/Documents/Manual_2_AI_QA/docs/drafts/REWRITE_BRIEF.md and follow it, with these differences: the files are NEW (no v1 to back up); there is no app feature to test, so "how to test it" sections become practical exercises; quiz options must follow the length-balance rule in content/CONTENT_GUIDE.md. Read content/course.yaml for the full module and lab list (you will reference labs as portfolio pieces).

Module M18 "Your AI QA career" (Phase 6, folder content/lessons/m18/, create it). Files:
- m18-l1.md (18.1 AI QA roles and how teams hire): role families and typical titles (AI QA engineer, LLM evaluation engineer, AI red teamer, ML test engineer, quality engineer for AI products), what each does day to day, how they differ from SDET roles, how hiring loops usually look, reading job posts; no salary figures or market statistics (say none are given because they change and vary by place).
- m18-l2.md (18.2 Building a portfolio from your labs): which labs to publish (eval runner, RAG evaluation, agent eval suite, red-team report, monitoring incident report, CI gate), repository structure, README that shows thinking, what not to publish (keys, real company data), a one-page case study template.
- m18-l3.md (18.3 The AI QA interview: question bank): at least 60 questions grouped by phase (fundamentals, evals and statistics, RAG, agents, security and responsible AI, production), each with a concise model answer in <details> and what the interviewer is listening for; plus a take-home assignment example and how to approach it; system-design style "how would you test X" walkthroughs.
- m18-l4.md (18.4 Your first 90 days in an AI QA role): learning the product and its risks, building the first eval set, establishing traces and dashboards, earning trust with engineers and product, a 30/60/90 plan template.
- content/quizzes/m18.yaml: 12 scenario questions, pass_mark 9, correct answers in random positions, balanced option lengths, quote any text containing a colon.

There is no lab file for this module. Every lesson still ends with an exercise block. Keep advice general and honest; no invented statistics. Other helpers are writing M17 and the capstone at the same time: tests/test_content.py may fail only for their missing files; everything else in `uv run pytest -q` must pass.
````
