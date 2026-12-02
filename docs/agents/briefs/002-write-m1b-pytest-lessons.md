# Write M1B pytest lessons

- Launched: 2026-11-24 09:31 UTC
- Model: session default
- Agent type: fork

## Brief

````text
You are a content-writing fork. Task: write module M1B (pytest in depth) for the QA Shift app in /Users/coschool/Documents/Manual_2_AI_QA.

Read first: content/course.yaml (module m1b lesson list), content/CONTENT_GUIDE.md (format, voice, markup, quiz YAML), docs/API.md (app endpoints and tutor rules learners test against).

Write exactly these files and nothing else:
- content/lessons/m1b/m1b-l12.md ... m1b-l18.md, m1b-lab1b.md, m1b-lab2.md
- content/quizzes/m1b.yaml (8-10 questions, pass_mark 7)

Content notes: TestNG/JUnit mapping tables; assert, pytest.raises, pytest.approx; fixtures with scopes, yield teardown, conftest layering, fixture factories; parametrize with ids and loading cases from JSONL; markers registered in pyproject.toml [tool.pytest.ini_options], skip/skipif/xfail; mocking with monkeypatch, unittest.mock / pytest-mock, and respx (for httpx) or responses (for requests) to fake an LLM API response including a malformed-JSON case; plugins: pytest-xdist, pytest-asyncio, pytest-html, allure-pytest, pytest-bdd for Cucumber users, and why pytest-rerunfailures is wrong for evals; GitHub Actions workflow running uv + pytest. Lab 1B: start from a REST Assured Java test, build a pytest framework against the QA Shift API (health, course, lessons 404, progress complete/undo with X-Learner-Id, quiz grade incl. 422 for out-of-range option), with conftest base_url/http client fixtures, data-driven cases, markers, HTML report, CI file. Lab 2: tiny eval runner against POST /api/tutor/ask: JSONL dataset of ~8 questions with must_include/must_not_include plus a refusal case, N runs per sample, pass rate threshold gate, per-sample floor; then rerun with QA_SHIFT_LAB_BUGS=tutor_wrong_fact,tutor_off_topic and observe which samples drop. Solutions in <details>. All code correct for Python 3.12 and current pytest. Lessons 500-900 words, labs longer. Do not edit any other file. Report back the list of files written and anything you were unsure of.
````
