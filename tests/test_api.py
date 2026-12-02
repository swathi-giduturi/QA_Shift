import pytest

pytestmark = pytest.mark.api


def test_health(client):
    body = client.get("/api/health").json()
    assert body["status"] == "ok"
    assert body["provider"] == "demo"
    assert body["lab_bugs"] == []


def test_course_hides_quiz_answers(client):
    resp = client.get("/api/course")
    assert resp.status_code == 200
    assert '"answer"' not in resp.text
    assert [p["number"] for p in resp.json()["phases"]] == [0, 1, 2, 3, 4, 5, 6]


@pytest.mark.parametrize("lesson_id, status", [
    ("m0-l1", 200), ("m3-lab", 200), ("does-not-exist", 404), ("..%2Fcourse", 404),
])
def test_lesson_lookup(client, lesson_id, status):
    assert client.get(f"/api/lessons/{lesson_id}").status_code == status


def test_progress_is_per_learner(client):
    a, b = {"X-Learner-Id": "asha"}, {"X-Learner-Id": "ben"}
    assert client.post("/api/progress/m0-l1/complete", headers=a).json()["completed"] is True
    assert client.post("/api/progress/m0-l1/complete", headers=a).status_code == 200  # idempotent
    assert client.get("/api/progress", headers=a).json()["completed"] == ["m0-l1"]
    assert client.get("/api/progress", headers=b).json()["completed"] == []
    assert client.delete("/api/progress/m0-l1", headers=a).json()["completed"] is False
    assert client.get("/api/progress", headers=a).json()["completed"] == []
    assert client.post("/api/progress/nope/complete", headers=a).status_code == 404


def test_quiz_hides_answers_and_grades(client, course):
    quiz = client.get("/api/quizzes/m0").json()
    assert all("answer" not in q and "why" not in q for q in quiz["questions"])
    key = {q["id"]: q["answer"] for q in course.quiz("m0")["questions"]}
    perfect = client.post("/api/quizzes/m0/grade", json={"answers": key}).json()
    assert perfect["score"] == perfect["total"] and perfect["passed"] is True
    empty = client.post("/api/quizzes/m0/grade", json={"answers": {}}).json()
    assert empty["score"] == 0 and empty["passed"] is False
    assert all(isinstance(r["answer"], int) for r in empty["results"])


@pytest.mark.parametrize("answers", [{"q1": 99}, {"q1": -1}, {"nope": 0}])
def test_quiz_rejects_bad_answers(client, answers):
    assert client.post("/api/quizzes/m0/grade", json={"answers": answers}).status_code == 422


def test_quiz_best_score_is_recorded(client, course):
    key = {q["id"]: q["answer"] for q in course.quiz("m1")["questions"]}
    h = {"X-Learner-Id": "quizzer"}
    client.post("/api/quizzes/m1/grade", json={"answers": {}}, headers=h)
    client.post("/api/quizzes/m1/grade", json={"answers": key}, headers=h)
    assert client.get("/api/progress", headers=h).json()["quiz_best"]["m1"] == len(key)


@pytest.mark.parametrize("body", [
    {"lesson_id": "m0-l1", "question": ""},
    {"lesson_id": "m0-l1", "question": "   "},
    {"lesson_id": "m0-l1", "question": "x" * 2001},
    {"lesson_id": "m0-l1"},
    {"lesson_id": "m0-l1", "question": "hi", "history": [{"role": "system", "content": "x"}]},
])
def test_tutor_validation(client, body):
    assert client.post("/api/tutor/ask", json=body).status_code == 422


def test_tutor_unknown_lesson(client):
    assert client.post("/api/tutor/ask", json={"lesson_id": "zz", "question": "hi"}).status_code == 404


@pytest.mark.parametrize("body", [
    {"prompt": "hi", "temperature": 5},
    {"prompt": "hi", "top_p": 0},
    {"prompt": "hi", "max_tokens": 0},
    {"prompt": ""},
])
def test_generate_validation(client, body):
    assert client.post("/api/llm/generate", json=body).status_code == 422


def test_playground_run_limits(client):
    assert client.post("/api/playground/run", json={"prompt": "hi", "runs": 11}).status_code == 422
    assert client.post("/api/playground/run", json={"prompt": "hi", "runs": 0}).status_code == 422


def test_traces_record_every_call(client):
    client.post("/api/llm/generate", json={"prompt": "What is a token?", "temperature": 0})
    calls = client.get("/api/traces?limit=5").json()
    assert calls[0]["feature"] == "playground"
    detail = client.get(f"/api/traces/{calls[0]['id']}").json()
    assert detail["request"]["messages"][0]["content"] == "What is a token?"
    assert client.get("/api/traces/99999").status_code == 404


def test_tokens_estimate(client):
    body = client.post("/api/tokens/estimate", json={"text": "Hallucination testing"}).json()
    assert body["approx_tokens"] == len(body["pieces"]) > 2
    assert "".join(body["pieces"]) == "Hallucination testing"


@pytest.mark.parametrize("path", ["/", "/phases/p0", "/phases/p1", "/phases/p3", "/lessons/m0-l1",
                                  "/quizzes/m3", "/tools", "/playground", "/traces", "/lab"])
def test_pages_render(client, path):
    resp = client.get(path)
    assert resp.status_code == 200
    assert "QA Shift" in resp.text
