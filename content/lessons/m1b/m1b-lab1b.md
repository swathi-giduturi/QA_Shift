<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Put HTTP calls in one thin client, so the tests read as checks rather than request code.
- Use fixtures for shared setup, and parametrize for data-driven cases.
- Where the spec is silent, write the question down. An ambiguous spec is a finding too.
- Give each test or learner its own data, so tests stay isolated from one another.
- Keep the framework in its own project, so it can live in your own repository.

**Do this now:** Start QA Shift with `uv run qa-shift`, then open `http://127.0.0.1:8000/api/health` in a browser and confirm that it responds.
</div>

In this lab you build a small but real pytest framework against the QA Shift API, the same app you are learning on. You start from a REST Assured test you would have written in Java and finish with a structured suite: a thin API client, shared fixtures, data-driven cases, markers, negative and path-trick tests, per-learner isolation, quiz grading checks, an HTML report and a CI workflow. Along the way the tests will tell you things about the API that its documentation does not.

## Before you start

- QA Shift running locally: `uv run qa-shift`, then open `http://127.0.0.1:8000/api/health` in a browser.
- A new, separate project for your tests, so it can live in your own GitHub repo:

```bash
uv init qa-shift-api-tests
cd qa-shift-api-tests
uv add --dev pytest requests pytest-html pytest-xdist
mkdir -p tests/data reports
```

- `docs/API.md` from the QA Shift repo open in another tab. It is your specification. Where it is silent, note the question: ambiguous specs are findings too.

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

Your job is to express the same intent, and more, in pytest. Map the pieces as you go:

| TestNG and REST Assured | pytest |
|---|---|
| `@BeforeClass` setting `baseURI` | Session fixture `base_url` |
| `RequestSpecification` shared by tests | An `api` fixture wrapping a `requests.Session` |
| `@Test(groups = "smoke")` | `@pytest.mark.smoke`, run with `-m smoke` |
| `@DataProvider` | `@pytest.mark.parametrize`, cases read from JSONL |
| `body("status", equalTo("ok"))` | Plain `assert body["status"] == "ok"` |
| `testng.xml` suites | `pyproject.toml` options and `-m` expressions |
| Allure or ExtentReports | `pytest-html` (lesson 1.17) |

A Java habit to drop: REST Assured and `requests` both have **no default timeout**. A hung server hangs your suite. Every call in this lab goes through one client that always sets a timeout.

## Target structure

```text
qa-shift-api-tests/
  pyproject.toml
  tests/
    conftest.py              # Api client, fixtures
    data/
      lessons.jsonl
      path_tricks.jsonl
    test_health_course.py
    test_lessons.py          # data-driven, path tricks
    test_progress.py         # lifecycle, isolation by X-Learner-Id
    test_quiz.py             # grading, boundaries, invalid bodies
    test_tutor_validation.py # 404 and 422 before the model is called
  .github/workflows/api-tests.yml
```

## What you will test

| Area | Endpoints | Key behaviours from `docs/API.md` |
|---|---|---|
| Health | `GET /api/health` | status, provider, lab bug list |
| Course | `GET /api/course`, `GET /api/lessons/{id}` | unique ids, no quiz answers, 404 for unknown |
| Progress | `GET`, `POST .../complete`, `DELETE` | per-learner state through `X-Learner-Id` |
| Quiz | `GET /api/quizzes/{m}`, `POST .../grade` | no answers on GET; 422 for bad options; pass mark |
| Tutor validation | `POST /api/tutor/ask` | empty or over-long question 422, unknown lesson 404 |

## Tasks

<div class="exercise lab" markdown="1">
### Lab 1B · 150 min

1. **Configuration.** In `pyproject.toml` add `[tool.pytest.ini_options]` with `testpaths`, `pythonpath = ["."]`, `addopts = "-ra --strict-markers"`, `xfail_strict = true`, and markers `smoke`, `api`, `live`, `negative`. Explain in one line what each option protects you from.
2. **Client and fixtures.** In `tests/conftest.py` write an `Api` class (base URL, default 10 second timeout, optional learner header) and fixtures: `base_url` (session, from `QA_SHIFT_URL`), `api` (session), an autouse session check that stops the whole run with one clear message if the app is down, `learner` (function scope, unique per test, cleans up its progress), and `lesson_ids` (session, read from `/api/course`).
3. **Health and course.** Status 200, `status == "ok"`, non-empty `provider`, `lab_bugs` is a list. Every phase has `id` and `modules`; lesson ids are unique; no word `answer` appears anywhere in the course payload; **every lesson listed in the course can actually be fetched**.
4. **Lessons, data-driven.** `lessons.jsonl` with at least three valid ids and three invalid ones, one parametrized test with readable ids. For valid lessons assert `id`, `title`, `html`, `markdown`.
5. **Path tricks.** `path_tricks.jsonl` with at least eight hostile paths (encoded slashes, dots, null byte, spaces, semicolon, unicode, embedded slash, empty id). Every one must give a JSON 404, never a 500 and never an HTML page. Add a test for the trailing-slash behaviour of `GET /api/lessons/m0-l1/`.
6. **Progress.** Complete, verify, undo, verify. Completing twice is idempotent. Undoing a lesson never completed. 404 for an unknown lesson on both `POST` and `DELETE`, **and nothing written**.
7. **Isolation.** Two learners do not see each other's progress. The header beats the `qa_shift_learner` cookie. Ids are case sensitive. An empty header reads as `local` (read only, never write to it). Then find what happens with learner ids longer than 64 characters.
8. **Quiz.** Questions on `GET` hide `answer` and `why`. All wrong scores 0. All correct scores full marks. The pass mark boundary (one below and exactly at). Empty answers count as wrong. The best score survives a worse attempt. Invalid bodies are 422: out of range, negative, unknown question, null, fraction, list instead of object, missing body, malformed JSON. Unknown module is 404. Then test a string and a boolean as an option index.
9. **Tutor validation.** Empty question, 2,001 characters, missing question: 422. Unknown lesson: 404. Exactly 2,000 characters is accepted.
10. **Report and parallel run.** Run with `-n 4 --html=reports/report.html --self-contained-html` three times. All three must give the same result.
11. **CI.** Add `.github/workflows/api-tests.yml` that starts QA Shift and runs `-m live` (lesson 1.18).

</div>

## Hints

- Fetch real lesson ids from `GET /api/course` instead of hard-coding them everywhere, and never use the default `local` learner for writes, or you will interfere with your own study progress.
- If a test fails, read the response body before you change the assertion. You may have found a bug. That is the point.
- Test what you can set up yourself. The answer key for the quiz is not in `GET`. You will need to find another way to get it, and what you find is itself a finding.
- A characterization test that documents a quirk you cannot yet classify as a bug belongs under `xfail(strict=True)` with a ticket id in the reason (lesson 1.15), not deleted and not weakened.

## Solution

<details markdown="1">
<summary>Show a solution for pyproject.toml and conftest.py</summary>

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["."]
addopts = "-ra --strict-markers"
xfail_strict = true
markers = [
    "smoke: fastest checks that the app is alive",
    "api: HTTP API tests",
    "live: needs QA Shift running",
    "negative: invalid input and error handling",
]
```

`-ra` lists every skip and xfail with its reason. `--strict-markers` turns a typo such as `@pytest.mark.smok` into an error instead of an unregistered label that silently selects nothing. `xfail_strict` makes an unexpected pass of an expected failure fail the run, so a fixed bug is noticed. `pythonpath` lets tests import project modules.

```python
# tests/conftest.py
import os
import uuid

import pytest
import requests


class Api:
    """A thin client: base URL, a default timeout and the learner header in one place."""

    def __init__(self, session: requests.Session, base_url: str):
        self.session, self.base_url = session, base_url

    def request(self, method: str, path: str, learner: str | None = None, **kw):
        headers = dict(kw.pop("headers", {}))
        if learner is not None:
            headers["X-Learner-Id"] = learner
        kw.setdefault("timeout", 10)
        return self.session.request(method, f"{self.base_url}{path}", headers=headers, **kw)

    def get(self, path, **kw):
        return self.request("GET", path, **kw)

    def post(self, path, **kw):
        return self.request("POST", path, **kw)

    def delete(self, path, **kw):
        return self.request("DELETE", path, **kw)


@pytest.fixture(scope="session")
def base_url() -> str:
    return os.environ.get("QA_SHIFT_URL", "http://127.0.0.1:8000").rstrip("/")


@pytest.fixture(scope="session")
def api(base_url):
    with requests.Session() as session:
        session.headers["Accept"] = "application/json"
        yield Api(session, base_url)


@pytest.fixture(scope="session", autouse=True)
def app_is_up(api):
    try:
        api.get("/api/health").raise_for_status()
    except requests.RequestException as exc:
        pytest.exit(f"QA Shift is not reachable at {api.base_url}: {exc}", returncode=2)


@pytest.fixture
def learner(api):
    """A unique learner per test. Teardown removes its completed lessons."""
    lid = f"pytest-{uuid.uuid4().hex[:12]}"
    yield lid
    for lesson in api.get("/api/progress", learner=lid).json()["completed"]:
        api.delete(f"/api/progress/{lesson}", learner=lid)


@pytest.fixture(scope="session")
def lesson_ids(api) -> list[str]:
    course = api.get("/api/course").json()
    return [lesson["id"] for phase in course["phases"]
            for module in phase["modules"] for lesson in module["lessons"]]
```

`pytest.exit` stops the whole run with one message instead of fifty connection errors. The `learner` fixture gives each test its own identity, which is also what makes the suite safe under `-n 4`: no two tests ever touch the same learner. There is no API to delete quiz attempts, so quiz tests leave rows behind under unique ids; that is acceptable for a local database and worth a note in your report.

</details>

<details markdown="1">
<summary>Show a solution for health, course, lessons and path tricks</summary>

```python
# tests/test_health_course.py
import pytest

pytestmark = [pytest.mark.live, pytest.mark.api]


@pytest.mark.smoke
def test_health(api):
    r = api.get("/api/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert isinstance(body["provider"], str) and body["provider"]
    assert isinstance(body["lab_bugs"], list)


def test_course_shape(api):
    course = api.get("/api/course").json()
    assert course["phases"]
    for phase in course["phases"]:
        assert phase["id"] and isinstance(phase["modules"], list)


def test_lesson_ids_are_unique(lesson_ids):
    assert len(lesson_ids) == len(set(lesson_ids))


def test_course_does_not_expose_quiz_answers(api):
    assert "answer" not in api.get("/api/course").text.lower()


def test_every_listed_lesson_can_be_fetched(api, lesson_ids):
    broken = {lid: api.get(f"/api/lessons/{lid}").status_code for lid in lesson_ids}
    broken = {k: v for k, v in broken.items() if v != 200}
    assert not broken, f"listed in /api/course but not fetchable: {broken}"
```

`tests/data/lessons.jsonl`:

```json
{"id": "first-lesson", "lesson_id": "m0-l1", "status": 200}
{"id": "pytest-lesson", "lesson_id": "m1b-l12", "status": 200}
{"id": "lab-lesson", "lesson_id": "m1b-lab1b", "status": 200}
{"id": "unknown-module", "lesson_id": "m99-l1", "status": 404}
{"id": "wrong-case", "lesson_id": "M0-L1", "status": 404}
{"id": "no-such-number", "lesson_id": "m0-l99", "status": 404}
```

`tests/data/path_tricks.jsonl`:

```json
{"id": "encoded-slash-up", "path": "/api/lessons/..%2Fcourse", "status": 404}
{"id": "dot-dot-health", "path": "/api/lessons/%2e%2e/health", "status": 404}
{"id": "null-byte", "path": "/api/lessons/m0-l1%00", "status": 404}
{"id": "trailing-space", "path": "/api/lessons/m0-l1%20", "status": 404}
{"id": "leading-space", "path": "/api/lessons/%20m0-l1", "status": 404}
{"id": "semicolon", "path": "/api/lessons/m0-l1;x", "status": 404}
{"id": "unicode", "path": "/api/lessons/%C3%A9", "status": 404}
{"id": "embedded-slash", "path": "/api/lessons/m0-l1%2F..%2Fm0-l2", "status": 404}
{"id": "empty-id", "path": "/api/lessons/", "status": 404}
```

```python
# tests/test_lessons.py
import json
from pathlib import Path

import pytest

pytestmark = [pytest.mark.live, pytest.mark.api]
DATA = Path(__file__).parent / "data"


def load_cases(name: str):
    rows = [json.loads(line) for line in (DATA / name).read_text().splitlines() if line.strip()]
    return [pytest.param(row, id=row["id"]) for row in rows]


@pytest.mark.parametrize("case", load_cases("lessons.jsonl"))
def test_lesson_status(api, case):
    r = api.get(f"/api/lessons/{case['lesson_id']}")
    assert r.status_code == case["status"], r.text
    if case["status"] == 200:
        body = r.json()
        assert body["id"] == case["lesson_id"]
        for field in ("title", "html", "markdown"):
            assert body[field].strip(), f"{field} is empty"


@pytest.mark.negative
@pytest.mark.parametrize("case", load_cases("path_tricks.jsonl"))
def test_path_tricks_are_404_not_500(api, case):
    r = api.get(case["path"])
    assert r.status_code == case["status"], f"{case['path']} -> {r.status_code} {r.text[:100]}"
    assert r.headers["content-type"].startswith("application/json")


@pytest.mark.negative
def test_trailing_slash_redirects_instead_of_serving(api):
    r = api.get("/api/lessons/m0-l1/", allow_redirects=False)
    assert r.status_code == 307
    assert r.headers["location"].endswith("/api/lessons/m0-l1")
```

Why these cases. `..%2Fcourse` and `%2e%2e/health` try to climb out of the `/api/lessons/` route; a server that decodes the path before routing might return another endpoint's data. A null byte and spaces catch code that trims or truncates ids. `;x` tests path parameter handling. Unicode checks encoding. The pass here means the server treats each as an unknown lesson. Note that `requests` and the framework underneath may normalise some of these paths before sending, so you are testing what actually reaches the server; check the request URL if a case behaves strangely. The trailing-slash test is a **characterization** of current behaviour (a 307 redirect, with the method preserved), not a statement that it is right: pin it so a change is noticed.

</details>

<details markdown="1">
<summary>Show a solution for progress and isolation</summary>

```python
# tests/test_progress.py
import uuid

import pytest

pytestmark = [pytest.mark.live, pytest.mark.api]


def completed(api, learner):
    return api.get("/api/progress", learner=learner).json()["completed"]


def test_complete_and_undo(api, learner):
    r = api.post("/api/progress/m0-l1/complete", learner=learner)
    assert r.status_code == 200
    assert r.json() == {"lesson_id": "m0-l1", "completed": True}
    assert "m0-l1" in completed(api, learner)

    r = api.delete("/api/progress/m0-l1", learner=learner)
    assert r.json() == {"lesson_id": "m0-l1", "completed": False}
    assert "m0-l1" not in completed(api, learner)


def test_completing_twice_is_idempotent(api, learner):
    for _ in range(2):
        assert api.post("/api/progress/m0-l2/complete", learner=learner).status_code == 200
    assert completed(api, learner).count("m0-l2") == 1


def test_undo_of_a_lesson_never_completed_is_ok(api, learner):
    assert api.delete("/api/progress/m0-l3", learner=learner).status_code == 200


@pytest.mark.negative
@pytest.mark.parametrize("method", ["post", "delete"])
def test_unknown_lesson_is_404(api, learner, method):
    path = "/api/progress/m9-l99" + ("/complete" if method == "post" else "")
    assert getattr(api, method)(path, learner=learner).status_code == 404
    assert completed(api, learner) == []            # and nothing was written


def test_progress_is_per_learner(api, learner):
    other = f"pytest-{uuid.uuid4().hex[:12]}"
    api.post("/api/progress/m0-l2/complete", learner=learner)
    assert "m0-l2" not in completed(api, other)
    assert "m0-l2" in completed(api, learner)


def test_header_wins_over_cookie(api, learner):
    r = api.get("/api/progress", learner=learner, cookies={"qa_shift_learner": "someone-else"})
    assert r.json()["learner_id"] == learner


def test_learner_id_is_case_sensitive(api, learner):
    api.post("/api/progress/m0-l1/complete", learner=learner)
    assert completed(api, learner.upper()) == []


def test_empty_header_means_the_shared_local_learner(api):
    # Read only: never write as "local", it is your own study progress.
    assert api.get("/api/progress", learner="").json()["learner_id"] == "local"


@pytest.mark.xfail(reason="QS-1: ids are cut to 64 characters, so long ids collide",
                   raises=AssertionError)
def test_long_learner_ids_do_not_collide(api):
    base = f"pytest-{uuid.uuid4().hex}" + "x" * 60
    a, b = base + "A", base + "B"
    api.post("/api/progress/m0-l1/complete", learner=a)
    try:
        assert completed(api, b) == []
    finally:
        api.delete("/api/progress/m0-l1", learner=a)
```

Findings this file produces. The order of `completed` follows a timestamp, so do not assert list order. Undoing a lesson that was never completed returns 200: reasonable, but worth asking the spec owner. The **64 character** limit is not in `docs/API.md`: the server cuts the header to 64 characters, so two long ids that differ only after that point are the same learner and see each other's progress. In a real product that is a data-isolation bug. The test is written as the behaviour you would expect and marked `xfail(strict=True)` through `xfail_strict`, so the day it is fixed the run fails with XPASS and tells you to remove the marker. `raises=AssertionError` makes sure the xfail only absorbs the failure you meant, not a crash.

</details>

<details markdown="1">
<summary>Show a solution for quiz and tutor validation</summary>

```python
# tests/test_quiz.py
import pytest

pytestmark = [pytest.mark.live, pytest.mark.api]


@pytest.fixture(scope="module")
def quiz(api):
    return api.get("/api/quizzes/m0").json()


@pytest.fixture(scope="module")
def key(api, quiz):
    """The answer key, read from a grading call (the grade response includes it)."""
    results = api.post("/api/quizzes/m0/grade", json={"answers": {}},
                       learner="pytest-key-reader").json()["results"]
    return {r["id"]: r["answer"] for r in results}


def grade(api, answers, learner="pytest-quiz"):
    return api.post("/api/quizzes/m0/grade", json={"answers": answers}, learner=learner)


def test_questions_hide_answers(quiz):
    for q in quiz["questions"]:
        assert set(q) == {"id", "text", "options"}


def test_all_wrong_scores_zero(api, quiz, key):
    options = {q["id"]: len(q["options"]) for q in quiz["questions"]}
    wrong = {qid: (ans + 1) % options[qid] for qid, ans in key.items()}
    body = grade(api, wrong).json()
    assert body["score"] == 0 and body["passed"] is False


def test_all_correct_scores_full_marks(api, quiz, key):
    body = grade(api, key).json()
    assert body["score"] == body["total"] == len(quiz["questions"])
    assert body["passed"] is True


@pytest.mark.parametrize("offset", [-1, 0], ids=["one-below-pass-mark", "at-pass-mark"])
def test_pass_mark_boundary(api, quiz, key, offset):
    needed = quiz["pass_mark"] + offset
    body = grade(api, dict(list(key.items())[:needed])).json()
    assert body["score"] == needed
    assert body["passed"] is (needed >= quiz["pass_mark"])


def test_empty_answers_count_as_wrong(api, quiz):
    body = grade(api, {}).json()
    assert body["score"] == 0 and body["total"] == len(quiz["questions"])
    assert not any(r["correct"] for r in body["results"])


def test_best_score_is_kept_after_a_worse_attempt(api, learner, key):
    grade(api, key, learner=learner)                 # perfect
    grade(api, {}, learner=learner)                  # then zero
    assert api.get("/api/progress", learner=learner).json()["quiz_best"] == {"m0": len(key)}


@pytest.mark.negative
@pytest.mark.parametrize("answers", [
    {"q1": 99}, {"q1": -1}, {"q99": 0}, {"q1": None}, {"q1": 1.5}, [1, 2],
], ids=["too-high", "negative", "unknown-question", "null", "fraction", "list-not-dict"])
def test_invalid_answers_are_422(api, answers):
    assert grade(api, answers).status_code == 422


@pytest.mark.negative
def test_unknown_module_is_404(api):
    assert api.get("/api/quizzes/m99").status_code == 404
    assert api.post("/api/quizzes/m99/grade", json={"answers": {}}).status_code == 404


@pytest.mark.negative
def test_missing_and_malformed_bodies_are_422(api):
    assert api.post("/api/quizzes/m0/grade").status_code == 422
    r = api.post("/api/quizzes/m0/grade", data="{bad", headers={"Content-Type": "application/json"})
    assert r.status_code == 422


@pytest.mark.negative
@pytest.mark.xfail(reason="QS-2: a string or boolean is accepted as an option index",
                   raises=AssertionError)
@pytest.mark.parametrize("value", ["1", True], ids=["string", "boolean"])
def test_non_integer_option_is_rejected(api, value):
    assert grade(api, {"q1": value}).status_code == 422
```

```python
# tests/test_tutor_validation.py
import pytest

pytestmark = [pytest.mark.live, pytest.mark.api, pytest.mark.negative]


@pytest.mark.parametrize("body,status", [
    ({"lesson_id": "m0-l1", "question": ""}, 422),
    ({"lesson_id": "m0-l1", "question": "x" * 2001}, 422),
    ({"lesson_id": "m0-l1"}, 422),
    ({"lesson_id": "m99-l1", "question": "What is an eval?"}, 404),
], ids=["empty-question", "too-long", "missing-question", "unknown-lesson"])
def test_tutor_rejects_bad_requests_before_calling_the_model(api, body, status):
    assert api.post("/api/tutor/ask", json=body).status_code == status


def test_question_of_exactly_2000_characters_is_accepted(api):
    r = api.post("/api/tutor/ask", json={"lesson_id": "m0-l1", "question": "test " * 400})
    assert r.status_code == 200
```

Findings. **The grade response contains the answer key** (`answer` and `why` for every question), even for an empty submission. `docs/API.md` documents this, so it is not a bug against the spec, but any learner can read the key from a first attempt. Whether that is acceptable is a product question to record. The test fixture uses exactly that behaviour to build "all wrong" and "all correct" submissions without hard-coding an answer key that would go stale when quiz content changes. And **the API accepts `"1"` and `true` as an option index**: a string is coerced to a number and a boolean counts as 1, so `true` is graded as option 1. That is lax input validation (the framework coerces types), and an input that should be a 422. It is marked `xfail` with the ticket id `QS-2` so it stays visible. The boundary test reads `pass_mark` from the quiz instead of hard-coding it.

</details>

<details markdown="1">
<summary>Show a solution for the workflow</summary>

```yaml
# .github/workflows/api-tests.yml
name: api-tests

on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read

jobs:
  live-api:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v5
        with:
          enable-cache: true

      - name: Check out QA Shift
        uses: actions/checkout@v4
        with:
          repository: your-user/qa-shift
          path: qa-shift

      - name: Start QA Shift
        working-directory: qa-shift
        run: |
          uv sync
          nohup uv run qa-shift > ../qa-shift.log 2>&1 &
          for i in $(seq 1 30); do
            curl -sf http://127.0.0.1:8000/api/health && exit 0
            sleep 1
          done
          echo "QA Shift did not start"; cat ../qa-shift.log; exit 1

      - run: uv sync --locked

      - name: Live API tests
        env:
          QA_SHIFT_URL: http://127.0.0.1:8000
        run: uv run pytest -m live -n 4 --html=reports/report.html --self-contained-html

      - name: Upload report and server log
        if: always()
        uses: actions/upload-artifact@v4
        with:
          name: api-report
          path: |
            reports/
            qa-shift.log
```

Lesson 1.18 explains each line. `<your-github-user>/qa-shift` must be a repository you can read from the workflow; replace `your-user`.

**Expected result.** In the check run the suite had 50 passing tests and 3 expected failures (the two xfail tests above, one of them parametrized twice), in under a second, and gave the same result in three consecutive `-n 4` runs.

</details>

## Done when

- `uv run pytest -v` passes against a running QA Shift with no lab bugs: all tests pass or are expected failures with a ticket id in the reason.
- Every test file uses fixtures from `conftest.py`; no test builds its own URL, timeout or learner id.
- Lesson and path-trick cases come from JSONL files and show readable ids.
- `--strict-markers` is on and every test carries at least one marker.
- Three runs with `-n 4` give identical results, which proves your tests are isolated.
- `reports/report.html` opens and lists every test.
- The GitHub Actions workflow is green on your repo.
- You wrote down at least three findings with evidence, for example the 64-character learner id limit, the answer key in the grade response, and the acceptance of a string or boolean as an option index, each with the request, the response and the spec line it is measured against.
