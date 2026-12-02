# Rewrite M1B module quiz

- Launched: 2026-11-24 18:16 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
Rewrite one quiz file for the QA Shift course at /Users/coschool/Documents/Manual_2_AI_QA.

File to rewrite: content/quizzes/m1b.yaml (module M1B "pytest in depth"). First copy the current file to docs/drafts/v1/m1b/m1b.yaml if no copy exists there.

The module's lessons were just rewritten in depth: content/lessons/m1b/m1b-l12.md ... m1b-l18.md, m1b-lab1b.md, m1b-lab2.md. To save tokens, read only the "By the end of this lesson you can" objectives, the section headings, the misconceptions table and the interview questions of each lesson (pull them with grep or sed), not the full text.

Write 14 scenario-style questions, pass_mark 10, at least one per lesson 1.12-1.18 plus one per lab, focused on mistakes a TestNG/JUnit user makes in pytest and on testing probabilistic AI output (fixture scope for expensive model calls, parametrize with data files, strict xfail, markers, patching where a name is used, why rerunfailures is wrong for evals, CI secrets and cost gating, pass-rate thresholds with intervals). Format exactly as in the "Quiz files" section of content/CONTENT_GUIDE.md: module_id, title, pass_mark, questions with id, text, options (4), answer (0-based), why. Put the correct answer in a random position for each question (no repeating pattern). Quote any text containing a colon. No emoji, no exclamation marks.

Check: load the YAML with uv run python and yaml.safe_load, then run `uv run pytest -q tests/test_content.py` from the project root; both must succeed. Edit nothing else. Report in three lines: question count, answer-position list, tests result.
````
