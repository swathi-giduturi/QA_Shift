# Rewrite M4 lessons deeply

- Launched: 2026-11-24 15:18 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
You are rewriting one module of a course to a much deeper standard. Work only on the files named below.

## Context
QA Shift (/Users/coschool/Documents/Manual_2_AI_QA) is a course plus FastAPI practice app that moves testers with manual QA, Selenium, Java and Cucumber experience (zero AI background) into AI QA. The course owner reviewed v1 and found it too plain: lessons average ~800 words but are labelled 45-75 minutes, with no depth or breadth. The fix is the v2 depth standard: every topic covered in depth and breadth, with all the caveats, nuances, positives and negatives a QA engineer must know.

## Your module: M4 "Prompt engineering for testers" (Phase 1)
Files to rewrite (ids and titles fixed in content/course.yaml, do not change them):
- content/lessons/m4/m4-l1.md  (4.1 Anatomy of a prompt)
- content/lessons/m4/m4-l2.md  (4.2 Zero-shot, few-shot and step-by-step prompts)
- content/lessons/m4/m4-l3.md  (4.3 Prompts are code)
- content/lessons/m4/m4-l4.md  (4.4 Breaking prompts on purpose)
- content/lessons/m4/m4-lab.md (Lab 5: Break the QA Shift AI Tutor)
- content/quizzes/m4.yaml (rewrite: 12 scenario-style questions, pass_mark 9)

Scope to cover in depth:
- 4.1: parts of a prompt (role, task, context, rules/constraints, examples, input, output format), system vs user content, delimiters and tags, instruction placement, ambiguity and conflicting rules, how each part fails, reading a prompt as a requirements spec and deriving test cases from it (the QA Shift tutor's six rules in docs/API.md are the running example; learners can see the real system prompt in /traces).
- 4.2: zero-shot vs few-shot (example selection, ordering, bias from examples, leakage of example content into answers), asking for step-by-step reasoning vs models that reason internally (test outcomes, not phrasing), self-consistency/majority voting conceptually, prompt patterns for classification and extraction, trade-offs in tokens/cost/latency, how to compare prompt variants fairly (same dataset, multiple runs).
- 4.3: prompts as versioned artifacts (prompt_version, changelog, diffs, code review), where prompts live (code, config, prompt registries), regression testing every prompt change on a fixed dataset, A/B and shadow comparisons, rollback, prompt changes interacting with model upgrades, ownership and review checklists; QA Shift returns meta.prompt_version.
- 4.4: edge-case inputs (empty, huge, other languages, code, markup, unusual characters), instruction conflicts, role-play and persona attacks, direct and indirect prompt injection explained defensively (concepts, why it works, impact, defences and their limits), system prompt leakage, data exfiltration risks, mapping each to the bug taxonomy from lesson 0.5; keep it defensive: no real-world jailbreak payload collections.
- Lab 5: deeper version of the existing lab: test charter, exploratory session in normal mode, restart with lab bugs (tutor_leak_quiz, tutor_ignore_length, tutor_no_history, tutor_off_topic, classify_bad_json), find and report each defect with the AI bug report template (model, settings, prompt_version, input, repro rate x/10, trace id), automated pytest checks for tutor rules 2-6, and a short findings report. Solutions in <details>.

## Read first (only these)
1. content/CONTENT_GUIDE.md (the "Depth standard (v2)" section is mandatory).
2. content/lessons/m3/m3-l3.md: the reference lesson. Match its depth, structure, tone and rigour.
3. The current v1 files listed above (keep what is good, especially links to the app).
4. docs/API.md (tutor rules, endpoints, lab-bug flags).

Cross-references you may use: M0 (bug taxonomy 0.5, AI bug report template 0.5, eval samples 0.6), M1B pytest (fixtures 1.13, parametrize 1.14), M3 internals (3.3 sampling, 3.4 roles, 3.6 structured output), M5 evals, M6 functional testing, M11 security (later).

## Rules
- First copy each original file to docs/drafts/v1/m4/ (create the folder) before overwriting.
- Lessons 3,000-4,500 words; the lab 2,500-3,500 words. Follow the v2 structure in CONTENT_GUIDE.md.
- Accuracy: compute every number with Python before writing it. Never invent statistics, studies, URLs or library APIs. Label made-up examples "Illustrative".
- Run every Python code block you write and fix it until it runs. The app server is already running at http://127.0.0.1:8000 (demo provider); do not stop or restart it. To verify lab-bug behaviour, build an in-process client instead:
  ```python
  import tempfile, pathlib
  from fastapi.testclient import TestClient
  from qa_shift.config import Settings
  from qa_shift.main import create_app
  c = TestClient(create_app(Settings(lab_bugs=frozenset({"tutor_leak_quiz"}), demo_latency=False,
                                     db_path=pathlib.Path(tempfile.mkdtemp()) / "x.db")))
  ```
  (run with `uv run python` from the project root). In lesson text, still tell learners to restart the app with QA_SHIFT_LAB_BUGS.
- No emoji, no exclamation marks, no H1 headings.
- Edit nothing else: not course.yaml, not app code, not other modules.
- When done: `cd /Users/coschool/Documents/Manual_2_AI_QA && uv run pytest -q tests/test_content.py` must pass.
- Be economical: do not read unrelated files, do not paste file contents into your report.

## Report back (short)
Files written with word counts; suggested minutes per lesson (reading ~200 words/minute plus stated practice time); anything you could not verify; any app feature a lesson needed but the app lacks.
````
