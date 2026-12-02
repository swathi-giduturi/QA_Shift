# Rewrite M1 module quiz

- Launched: 2026-11-24 18:08 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
Rewrite one quiz file for the QA Shift course at /Users/coschool/Documents/Manual_2_AI_QA.

File to rewrite: content/quizzes/m1.yaml (module M1 "Python for Java testers"). First copy the current file to docs/drafts/v1/m1/m1.yaml (keep any copy already there).

The module's lessons were just rewritten in depth: content/lessons/m1/m1-l01.md ... m1-l11.md and m1-lab1a.md. To save tokens, read only the "By the end of this lesson you can" objectives, the section headings, the misconceptions table and the interview questions of each lesson (use grep or sed to pull those parts), not the full text.

Write 14 scenario-style questions, pass_mark 10, at least one per lesson 1.1-1.11, focused on bugs a Java tester would actually hit in Python test code (mutable defaults, shallow copies, float comparison, import errors, exception handling, file encodings, timeouts, async pitfalls, reading LLM response metadata). Format exactly as in the "Quiz files" section of content/CONTENT_GUIDE.md: module_id, title, pass_mark, questions with id, text, options (4), answer (0-based index), why. Spread correct answers across all four positions. Quote any question text containing a colon. No emoji, no exclamation marks.

Check: load the YAML with `uv run python -c "import yaml; d=yaml.safe_load(open('content/quizzes/m1.yaml')); print(len(d['questions']))"`, then run `uv run pytest -q tests/test_content.py` from the project root; both must succeed. Edit nothing else. Report in three lines: question count, answer-position spread, tests result.
````
