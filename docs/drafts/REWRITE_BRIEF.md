# Shared brief for v2 lesson rewrites

## Context
QA Shift (/Users/coschool/Documents/Manual_2_AI_QA) is a course plus FastAPI practice app that moves
testers with manual QA, Selenium, Java and Cucumber experience (zero AI and zero Python background)
into AI QA. The course owner found v1 too plain: lessons average ~800 words but are labelled 45-75
minutes, with no depth or breadth. v2 covers every topic in depth and breadth, with all the caveats,
nuances, positives and negatives a QA engineer must know.

## Read first (only these)
1. content/CONTENT_GUIDE.md: the "Depth standard (v2)" section is mandatory (structure, markup, voice).
2. content/lessons/m3/m3-l3.md: the reference lesson. Match its depth, structure, tone and rigour.
3. The current v1 versions of your files (keep anything good, especially links to the QA Shift app).
4. docs/API.md if a lesson uses the app.
Do not read anything else unless a specific file is needed.

## Rules
- First copy each original file to docs/drafts/v1/<module>/ (create the folder) before overwriting.
- Lessons 3,000-4,500 words; labs 2,500-3,500 words. Follow the v2 structure in CONTENT_GUIDE.md:
  objectives and time, illustrative incidents (labelled composites), internals with worked examples,
  in-depth tables, misconception deep-dive, how to test it / how a tester uses it, misconceptions
  table, interview questions with model answers in <details>, three-tier practice (Core, Applied,
  Stretch) with answers, key takeaways.
- For Python and pytest lessons, the audience knows Java and TestNG/JUnit/REST Assured: compare
  side by side, call out Java habits that cause bugs in Python, and use test-automation examples.
- Accuracy: compute every number with Python before writing it. Never invent statistics, studies,
  URLs or library APIs. Label made-up examples "Illustrative". Version-sensitive library code: mark
  Illustrative and say "check the current docs".
- Run every Python code block you write (from the project root, `uv run python` or `uv run pytest`;
  for extra packages use `uv run --with <pkg>`) and fix it until it runs. The app server is already
  running at http://127.0.0.1:8000 (demo provider); do not stop or restart it. To check lab-bug
  behaviour use an in-process client:
      import tempfile, pathlib
      from fastapi.testclient import TestClient
      from qa_shift.config import Settings
      from qa_shift.main import create_app
      c = TestClient(create_app(Settings(lab_bugs=frozenset({"tutor_off_topic"}), demo_latency=False,
                                         db_path=pathlib.Path(tempfile.mkdtemp()) / "x.db")))
  In lesson text, still tell learners to restart the app with QA_SHIFT_LAB_BUGS.
- No emoji, no exclamation marks, no H1 headings.
- Edit only your listed files. Not course.yaml, not app code, not quizzes unless listed, not other lessons.
- Scratch work goes in /private/tmp/claude-501/<your module>work/, never in the project.
- When done: `cd /Users/coschool/Documents/Manual_2_AI_QA && uv run pytest -q tests/test_content.py` must pass.
- Be economical: do not read unrelated files, do not paste file contents into your report.

## Report back (short)
Files written with word counts; suggested minutes per lesson (reading ~200 words/minute plus stated
practice time); anything you could not verify; any app feature a lesson needed but the app lacks.
