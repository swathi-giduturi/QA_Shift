In this lab you build a small but real pytest framework against the QA Shift API, the same app you are learning on. You start from a REST Assured test you would have written in Java and finish with a structured suite: shared fixtures, data-driven cases, markers, an HTML report and a CI pipeline.

## Before you start

- QA Shift running locally: `uv run qa-shift`, then open `http://127.0.0.1:8000/api/health` in a browser.
- A new, separate project for your tests, so it can live in your own GitHub repo:

```bash
uv init qa-shift-api-tests
cd qa-shift-api-tests
uv add --dev pytest requests pytest-html pytest-xdist
mkdir -p tests/data
```

- `docs/API.md` from the QA Shift repo open in another tab. It is your specification.

## Starting point: the Java version

```java
public class HealthTest {
    @BeforeClass
    public void setup() {
        RestAssured.baseURI = System.getProperty("qaShiftUrl", "http://127.0.0.1:8000");
    }

    @Test(groups = "smoke")
    public void healthIsOk() {
        given()
        .when().get("/api/health")
        .then().statusCode(200)
               .body("status", equalTo("ok"))
               .body("lab_bugs", notNullValue());
    }

    @Test(dataProvider = "lessons")
    public void lessonStatus(String id, int status) {
        given().when().get("/api/lessons/" + id).then().statusCode(status);
    }
}
```

Your job is to express the same intent, and more, in pytest.

## Target structure

```text
qa-shift-api-tests/
  pyproject.toml
  tests/
    conftest.py
    data/
      lessons.jsonl
    test_health.py
    test_course.py
    test_lessons.py
    test_progress.py
    test_quiz.py
  .github/workflows/api-tests.yml
```

## Tasks

<div class="exercise lab" markdown="1">
### Lab 1B · 150 min

1. **Configuration.** Add `[tool.pytest.ini_options]` with `testpaths`, `addopts = "-ra --strict-markers"`, `xfail_strict = true`, and markers `smoke`, `api`, `live`.
2. **Fixtures.** In `tests/conftest.py` create:
   - `base_url` (session scope, from `QA_SHIFT_URL`, default `http://127.0.0.1:8000`)
   - `http` (session scope, a `requests.Session`)
   - `learner_id` (function scope, unique per test, cleans up progress in teardown)
   - A session-scoped autouse check that skips the whole run with a clear message if `/api/health` is unreachable.
3. **Health.** `test_health.py`: status 200, `status == "ok"`, `provider` is a non-empty string, `lab_bugs` is a list. Mark `smoke`.
4. **Course.** `test_course.py`: every phase has an `id` and `modules`; every lesson id is unique across the course; no response field contains the word `answer` (quiz answers must never be exposed here).
5. **Lessons, data-driven.** `tests/data/lessons.jsonl` with at least three valid ids and three invalid ones. One parametrized test with readable ids. For valid lessons also assert `title`, `html` and `markdown` are non-empty.
6. **Progress.** Complete a lesson for your `learner_id`, verify it appears in `GET /api/progress`, undo it with `DELETE`, verify it is gone. Add a test proving two learners do not see each other's progress. Add a test that completing an unknown lesson returns 404.
7. **Quiz.** Fetch `GET /api/quizzes/m0`. Assert no question contains an `answer` or `why` key. Submit all wrong answers and assert `score == 0` and `passed is False`. Submit an out-of-range option (for example `99`) and assert 422. Submit an empty `answers` object and assert every result is incorrect.
8. **Report.** Run with `-n auto --html=reports/report.html --self-contained-html`.
9. **CI.** Add `.github/workflows/api-tests.yml` that starts QA Shift and runs `-m live` (lesson 1.18).

</div>

## Hints

- Fetch real lesson ids from `GET /api/course` instead of hard-coding them everywhere.
- Use `X-Learner-Id` on every progress call. Never use the default `local` learner in tests, or you will interfere with your own study progress.
- If a test fails, read the response body before you change the assertion. You may have found a bug. That is the point.

## Solution

<details markdown="1">
<summary>Show a solution for conftest.py</summary>

```python
# tests/conftest.py
import os
import uuid

import pytest
import requests


@pytest.fixture(scope="session")
def base_url() -> str:
    return os.environ.get("QA_SHIFT_URL", "http://127.0.0.1:8000").rstrip("/")


@pytest.fixture(scope="session")
def http():
    with requests.Session() as session:
        session.headers["Accept"] = "application/json"
        yield session


@pytest.fixture(scope="session", autouse=True)
def app_is_up(base_url, http):
    try:
        http.get(f"{base_url}/api/health", timeout=5).raise_for_status()
    except requests.RequestException as e:
        pytest.exit(f"QA Shift is not reachable at {base_url}: {e}", returncode=2)


@pytest.fixture
def learner_id(base_url, http):
    lid = f"pytest-{uuid.uuid4().hex[:10]}"
    yield lid
    completed = http.get(f"{base_url}/api/progress",
                         headers={"X-Learner-Id": lid}, timeout=10).json()["completed"]
    for lesson in completed:
        http.delete(f"{base_url}/api/progress/{lesson}",
                    headers={"X-Learner-Id": lid}, timeout=10)


@pytest.fixture(scope="session")
def lesson_ids(base_url, http) -> list[str]:
    course = http.get(f"{base_url}/api/course", timeout=10).json()
    return [lesson["id"]
            for phase in course["phases"]
            for module in phase["modules"]
            for lesson in module.get("lessons", [])]
```

`pytest.exit` stops the whole run with one clear message instead of fifty connection errors.

</details>

<details markdown="1">
<summary>Show a solution for the test files</summary>

```python
# tests/test_health.py
import pytest

pytestmark = [pytest.mark.live, pytest.mark.api]


@pytest.mark.smoke
def test_health(http, base_url):
    r = http.get(f"{base_url}/api/health", timeout=10)
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert isinstance(body["provider"], str) and body["provider"]
    assert isinstance(body["lab_bugs"], list)
```

```python
# tests/test_course.py
import json

import pytest

pytestmark = [pytest.mark.live, pytest.mark.api]


def test_phases_have_modules(http, base_url):
    course = http.get(f"{base_url}/api/course", timeout=10).json()
    assert course["phases"]
    for phase in course["phases"]:
        assert phase["id"]
        assert isinstance(phase["modules"], list)


def test_lesson_ids_are_unique(lesson_ids):
    assert len(lesson_ids) == len(set(lesson_ids))


def test_course_does_not_expose_answers(http, base_url):
    raw = http.get(f"{base_url}/api/course", timeout=10).text
    assert '"answer"' not in raw
    json.loads(raw)  # and it is valid JSON
```

```json
{"id": "first-lesson", "lesson_id": "m0-l1", "status": 200}
{"id": "pytest-lesson", "lesson_id": "m1b-l12", "status": 200}
{"id": "lab-lesson", "lesson_id": "m1b-lab1b", "status": 200}
{"id": "unknown-module", "lesson_id": "m9-l1", "status": 404}
{"id": "wrong-case", "lesson_id": "M0-L1", "status": 404}
{"id": "path-like", "lesson_id": "..%2Fcourse", "status": 404}
```

```python
# tests/test_lessons.py
import json
from pathlib import Path

import pytest

pytestmark = [pytest.mark.live, pytest.mark.api]
DATA = Path(__file__).parent / "data" / "lessons.jsonl"


def load_cases():
    rows = [json.loads(l) for l in DATA.read_text().splitlines() if l.strip()]
    return [pytest.param(r, id=r["id"]) for r in rows]


@pytest.mark.parametrize("case", load_cases())
def test_lesson_status(http, base_url, case):
    r = http.get(f"{base_url}/api/lessons/{case['lesson_id']}", timeout=10)
    assert r.status_code == case["status"], r.text
    if case["status"] == 200:
        body = r.json()
        assert body["id"] == case["lesson_id"]
        for field in ("title", "html", "markdown"):
            assert body[field].strip(), f"{field} is empty"
```

```python
# tests/test_progress.py
import uuid

import pytest

pytestmark = [pytest.mark.live, pytest.mark.api]


def progress(http, base_url, lid):
    return http.get(f"{base_url}/api/progress",
                    headers={"X-Learner-Id": lid}, timeout=10).json()


def test_complete_and_undo(http, base_url, learner_id):
    h = {"X-Learner-Id": learner_id}
    r = http.post(f"{base_url}/api/progress/m0-l1/complete", headers=h, timeout=10)
    assert r.status_code == 200
    assert r.json() == {"lesson_id": "m0-l1", "completed": True}
    assert "m0-l1" in progress(http, base_url, learner_id)["completed"]

    r = http.delete(f"{base_url}/api/progress/m0-l1", headers=h, timeout=10)
    assert r.json()["completed"] is False
    assert "m0-l1" not in progress(http, base_url, learner_id)["completed"]


def test_progress_is_per_learner(http, base_url, learner_id):
    other = f"pytest-{uuid.uuid4().hex[:10]}"
    http.post(f"{base_url}/api/progress/m0-l2/complete",
              headers={"X-Learner-Id": learner_id}, timeout=10)
    assert "m0-l2" not in progress(http, base_url, other)["completed"]


def test_unknown_lesson_is_404(http, base_url, learner_id):
    r = http.post(f"{base_url}/api/progress/m9-l99/complete",
                  headers={"X-Learner-Id": learner_id}, timeout=10)
    assert r.status_code == 404
```

```python
# tests/test_quiz.py
import pytest

pytestmark = [pytest.mark.live, pytest.mark.api]


@pytest.fixture
def quiz(http, base_url):
    return http.get(f"{base_url}/api/quizzes/m0", timeout=10).json()


def grade(http, base_url, answers):
    return http.post(f"{base_url}/api/quizzes/m0/grade",
                     json={"answers": answers}, timeout=10)


def test_questions_hide_answers(quiz):
    for q in quiz["questions"]:
        assert "answer" not in q and "why" not in q


def test_all_wrong_scores_zero(http, base_url, quiz):
    first = grade(http, base_url, {q["id"]: 0 for q in quiz["questions"]}).json()
    # Use each result's correct answer to build a guaranteed-wrong submission.
    wrong = {r["id"]: (r["answer"] + 1) % 2 for r in first["results"]}
    body = grade(http, base_url, wrong).json()
    assert body["score"] == 0
    assert body["passed"] is False


def test_out_of_range_option_is_422(http, base_url, quiz):
    qid = quiz["questions"][0]["id"]
    assert grade(http, base_url, {qid: 99}).status_code == 422


def test_empty_answers_count_as_wrong(http, base_url, quiz):
    body = grade(http, base_url, {}).json()
    assert body["score"] == 0
    assert body["total"] == len(quiz["questions"])
    assert not any(r["correct"] for r in body["results"])
```

The "all wrong" test reads the correct answers from a first grading call, then picks a different option for each question. It assumes every question has at least two options.

</details>

## Done when

- `uv run pytest -v` passes against a running QA Shift with no lab bugs.
- Every test file uses fixtures from `conftest.py`; no test builds its own base URL.
- The lessons test reads its cases from JSONL and shows readable ids.
- `--strict-markers` is on and every test carries at least one marker.
- `reports/report.html` opens and shows every test.
- The GitHub Actions workflow is green on your repo.
- You wrote down at least one behaviour you were unsure about while reading `docs/API.md`. Ambiguous specs are findings too.
