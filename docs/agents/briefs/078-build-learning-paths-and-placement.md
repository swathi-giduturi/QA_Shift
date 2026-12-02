# Build learning paths and placement

- Launched: 2026-11-26 16:57 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
Add learning paths and a placement quiz to QA Shift, a FastAPI course app at /Users/coschool/Documents/Manual_2_AI_QA.

## Read first
- content/course.yaml: the new `paths:` section at the end (a core path of ordered `steps` with optional `skip_if: python | pytest | ml`, and tracks defined by `modules`). Do not change the path definitions.
- qa_shift/content.py (Course loader), qa_shift/main.py (routes and the `page()` helper), qa_shift/db.py, templates/base.html, templates/home.html, templates/lesson.html, static/app.js, static/style.css, scripts/export_html.py, content/CONTENT_GUIDE.md (quiz rules, including the option-length balance rule), tests/conftest.py, tests/test_content.py.

## Build
1. Content loader: parse `paths` into objects (id, title, summary, hours_note, ordered lesson list with skip_if, or modules expanded into their lessons). Compute total minutes per path, and for the core path minutes with and without skippable steps.
2. Placement quiz: write content/placement.yaml with 20 scenario questions in three sections: python (8, aimed at Java testers: mutability, copies, imports, exceptions, files and JSON, HTTP calls), pytest (6: fixtures, parametrize, markers, raises, approx, conftest), ml (6: precision, recall, confusion matrix, overfitting, data splits, imbalanced accuracy). Same question fields as module quizzes plus a `skill` field. Pass rule per skill in the file: python 6 of 8, pytest 5 of 6, ml 5 of 6. Options must follow the length-balance rule.
3. API: `GET /api/paths` (summary list with lesson counts and hours), `GET /api/paths/{id}` (steps with lesson meta, whether each step is skipped for this learner, completed status, progress percent), `GET /api/placement` (questions without answers), `POST /api/placement/grade` with `{"answers": {...}}` returning per-skill score, passed flags and the list of core-path steps to skip; store the latest placement result per learner in SQLite so `GET /api/paths/core` applies it. Validation like the module quiz grader (422 for unknown ids or out-of-range options).
4. Pages: `/paths` (cards for each path with hours and progress, core path first with its ordered steps, skipped steps shown greyed with the reason), `/placement` (the quiz, then results and a link to the core path). Add "Paths" to the nav. On the home page, add a short "Choose a path" section above the phases linking to /paths and /placement. On each lesson page, show small chips for the paths that include the lesson. Add CSS for `.callout.essentials` (a distinct, calm style using existing tokens; another helper is adding these boxes to lessons) and for path cards. data-testid attributes on new elements.
5. Export: in scripts/export_html.py add a "Learning paths" section to the course overview HTML (each path, hours, and the core path's ordered lessons with skip notes).
6. Docs: a "Learning paths and placement" section in docs/API.md and a short paragraph in README.md.
7. Tests in tests/test_paths.py: every path references existing lessons and modules; core path hours with and without skips are within 55-80 hours; placement quiz valid (fields, skills, pass rules, length balance); grading and skip logic; per-learner storage; pages render.

## Rules
- Do not edit lesson markdown files (another helper is inserting Essentials boxes into them at the same time) or module quiz files.
- Do not add a test for Essentials boxes; the coordinator will.
- Finish with `cd /Users/coschool/Documents/Manual_2_AI_QA && uv run pytest -q` fully passing. Do not restart the server on port 8000 (the coordinator will).
- Be economical with tokens; do not paste file contents in your report.

## Report (short)
Files changed, test count, core path hours with and without skips, anything you could not verify.
````
