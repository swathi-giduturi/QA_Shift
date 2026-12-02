# Auto-checked labs and records

- Launched: 2026-11-27 01:54 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
You are working on QA Shift, a FastAPI learning platform at /Users/coschool/Documents/Manual_2_AI_QA that teaches manual and Selenium/Java/Cucumber testers to become AI QA engineers. Your work item is Q8 in docs/WORK_QUEUE.md: auto-checked labs and completion records (recommendation 8 in docs/COMPETITIVE_ANALYSIS.md).

**Read first**
- docs/WORK_QUEUE.md (header rules)
- content/CONTENT_GUIDE.md
- docs/drafts/REWRITE_BRIEF.md
- docs/API.md
- content/course.yaml (labs and their modules)
- The lab lessons for Labs 2, 6, 8, 10, 12 and 16 (find them via course.yaml), so you know which artefacts each one asks learners to produce
- qa_shift/main.py and qa_shift/db.py (the existing progress, quiz and lesson-completion storage)
- The templates and static/app.js
- tests/ for style

**Deliver**
1. **Checkers.** Add a `check.py` per lab for at least Labs 2, 6, 8, 10, 12 and 16, for example under `labs/<lab-id>/check.py` or a `qa_shift/labcheck/` package with a CLI `uv run python -m qa_shift.labcheck <lab-id> <path>`.
   - Each checker verifies the learner's artefacts against the lab's "Done when" criteria. Artefacts include a dataset file with the required columns and row count, a pytest file that runs and catches the named lab bug, an eval config, and a written bug report with the required sections.
   - Prefer behavioural checks to checks of words on the page. Example: run the learner's tests against a clean in-process app and against the bug-flagged app, and require that they pass on the first and fail on the second. Run them in a temporary environment; never start lab bugs on the shared :8000 server.
   - Each checker gives clear pass/fail lines with hints that do not leak the answer.
2. **Reference solutions.** Put one passing reference solution per lab under `tests/fixtures/labcheck/`, plus one failing sample. Add tests proving that each checker passes the reference and fails the sample.
3. **Completion record page.** Add a page (for example /record) listing the modules, lessons and quizzes passed, plus the labs checked, with dates. Store a lab-check result when a check runs through an API endpoint or the CLI with a learner id. Make the page printable or exportable as a simple HTML/JSON record. Say clearly on the page that it is a self-issued record, not a certification. Add it to the nav menus and keep all existing data-testid attributes.
4. **Lesson updates.** Add one short "Check your work" block to each covered lab lesson with the command.
5. **Spec.** Add a short spec plus implementation notes to docs/API.md.
6. `uv run pytest -q -m "not tools"` must pass.

**Rules**
- Run your own app instances on ports 8061-8069 only.
- Make only read-only calls to :8000 and do not restart it.
- Before killing any process, check that it is yours.
- Stop everything you start.
- Do not edit docs/WORK_QUEUE.md and do not commit.
- Lab bugs must never run on a hosted or shared copy; follow the existing guards.
- Never publish which bugs a mystery seed selects.

**Final report:** files changed, the checker design and per-lab checks, the record page, test results, and anything not covered.
````
