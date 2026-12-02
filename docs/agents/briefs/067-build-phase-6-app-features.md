# Build Phase 6 app features

- Launched: 2026-11-25 11:10 UTC
- Model: opus
- Agent type: general-purpose

## Brief

````text
Build the Phase 6 app features for QA Shift, a FastAPI course app at /Users/coschool/Documents/Manual_2_AI_QA. Learners use them to practise AI-for-testing (judging AI-generated tests and data) and to sit a capstone against hidden defects.

## Read first
- docs/API.md: the "Phase 6 features (AI for testing, capstone)" section at the end is the spec you implement exactly. Skim earlier "implementation notes" sections for conventions (spans, rate limit, cache).
- qa_shift/main.py, qa_shift/config.py (KNOWN_LAB_BUGS and how lab_bugs reach features), qa_shift/llm/demo.py (offline demo model; markers are read only from the instruction part of the system prompt, never from lesson text; keep that), qa_shift/spans.py (wrap new model calls in spans), qa_shift/perf.py (count new model calls in the rate limit and usage), tests/conftest.py, tests/test_phase5_features.py (style).

## Build
1. `qa_shift/testgen.py`: the generator with the ready-made requirements, demo-model support (a template-based generator that, in normal mode, covers positive, negative, edge and security cases for each requirement set and asserts on real behaviour of the QA Shift API), and output as cases, Gherkin or a runnable pytest file. Verify that the generated pytest for each requirement set passes against a healthy app.
2. Mutation score: `POST /api/testgen/mutation` runs submitted pytest code in a subprocess (temporary directory, timeout, size limit) against in-process app instances, once without bugs and once per requested lab bug, and computes the score as specified. Treat submitted code as untrusted: subprocess with a timeout, a temporary working directory, no access to the project's database file, and the app reached only through a local server started for the run (or an equivalent safe design); document the design in the implementation notes. Make sure generated tests from step 1 kill the obvious mutants for their feature (for example tutor tests kill tutor_off_topic and tutor_leak_quiz).
3. `qa_shift/synthdata.py`: the synthetic data generator with seeded variety (lengths, typos, a few non-English items) and checks for duplicates and contamination against content/datasets/*.jsonl.
4. Mystery mode: `qa_shift/mystery.py` (seeded choice of 5 bugs across features, never two from the same feature, from KNOWN_LAB_BUGS excluding the five Phase 6 testgen/synth bugs), QA_SHIFT_MYSTERY setting, health and lab page hiding, `POST /api/mystery/check`, and `python -m qa_shift.mystery --seed N` for instructors.
5. The five Phase 6 lab bugs, planted the same way as existing bugs, registered in KNOWN_LAB_BUGS, added to the lab-bug tables in README.md and content/CONTENT_GUIDE.md.
6. Pages: `/testgen` (pick a requirement and format, see cases or code, submit code for a mutation score) and `/synthdata`; nav links in templates/base.html; follow existing templates, CSS tokens and static/app.js; data-testid attributes.
7. Tests in tests/test_phase6_features.py: generator rules hold in normal mode; generated pytest passes on a healthy app; mutation scoring correct (kills, baseline-failure handling, timeout, size limit); synthetic data rules; mystery selection deterministic, constraint respected, hidden from health, check endpoint scoring; each of the five bugs breaks its rule.

## Rules
- Do not edit content/lessons, content/quizzes or content/course.yaml.
- Keep all existing tests passing. The practice server on port 8000 is for learners; if you restart it, use `uv run qa-shift` with default settings.
- Finish with `cd /Users/coschool/Documents/Manual_2_AI_QA && uv run pytest -q` fully passing. Document deviations in a "Phase 6 implementation notes" section at the end of docs/API.md.
- Be economical with tokens: read only the files listed; do not paste file contents into your report.

## Report (short)
Files changed; test count; spec deviations; the sandbox design for the mutation endpoint; demo behaviours lesson writers need (example generated cases and their type mix per requirement set, mutation scores of the generated suites per feature with and without the testgen bugs, synthetic data examples and duplicate/contamination rates, which bugs mystery seeds 1, 2 and 3 pick); how each bug is planted; anything you could not verify.
````
