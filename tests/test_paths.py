"""Learning paths and the placement quiz."""

import pytest

from qa_shift.content import SKILLS


def test_paths_reference_existing_lessons_and_modules(course):
    import yaml
    raw = yaml.safe_load((course.dir / "course.yaml").read_text(encoding="utf-8"))["paths"]
    ids = [p["id"] for p in raw]
    assert len(ids) == len(set(ids)) and ids[0] == "core"
    for p in raw:
        for st in p.get("steps", []):
            assert st["lesson"] in course.lessons, (p["id"], st)
            assert st.get("skip_if") in (None, *SKILLS)
        for mid in p.get("modules", []):
            assert mid in course.modules, (p["id"], mid)
    for p in course.paths:
        assert p.steps, p.id
        assert len({s.lesson.id for s in p.steps}) == len(p.steps), p.id


def test_core_path_hours(course):
    core = course.path("core")
    assert core.is_core
    assert 55 <= core.required_minutes / 60 <= 80
    assert 55 <= core.total_minutes / 60 <= 80
    assert core.required_minutes < core.total_minutes


def test_track_expands_modules(course):
    t = course.path("track-security")
    assert [s.lesson.id for s in t.steps] == [
        les.id for mid in ("m11", "m12", "tools") for les in course.modules[mid].lessons]


@pytest.fixture(scope="module")
def placement(course):
    return course.placement()


def test_placement_quiz_valid(placement):
    qs = placement["questions"]
    assert len(qs) == 20
    assert placement["pass_rules"] == {"python": 6, "pytest": 5, "ml": 5}
    counts = {s: sum(q["skill"] == s for q in qs) for s in SKILLS}
    assert counts == {"python": 8, "pytest": 6, "ml": 6}
    assert len({q["id"] for q in qs}) == 20
    for q in qs:
        assert {"id", "skill", "text", "options", "answer", "why"} <= set(q)
        assert len(q["options"]) == 4 and 0 <= q["answer"] < 4
        assert all(isinstance(o, str) and o for o in q["options"])
        assert len(set(q["options"])) == 4


def test_placement_length_balance(placement):
    qs = placement["questions"]
    unique_longest = 0
    correct = wrong = wrong_n = 0
    for q in qs:
        lens = [len(o) for o in q["options"]]
        c = lens[q["answer"]]
        unique_longest += c == max(lens) and lens.count(c) == 1
        correct += c
        others = [x for i, x in enumerate(lens) if i != q["answer"]]
        wrong += sum(others)
        wrong_n += len(others)
    assert unique_longest / len(qs) <= 0.30
    assert (correct / len(qs)) / (wrong / wrong_n) <= 1.15


def answers_for(placement, wrong_skills=()):
    out = {}
    for q in placement["questions"]:
        out[q["id"]] = (q["answer"] + 1) % 4 if q["skill"] in wrong_skills else q["answer"]
    return out


def test_api_paths(client):
    data = client.get("/api/paths").json()
    assert data[0]["id"] == "core" and data[0]["lesson_count"] == 35
    assert all({"total_hours", "lesson_count", "progress_percent"} <= set(p) for p in data)
    assert client.get("/api/paths/nope").status_code == 404


def test_core_path_without_placement_skips_nothing(client):
    d = client.get("/api/paths/core").json()
    assert not any(s["skipped"] for s in d["steps"])
    assert d["progress_percent"] == 0 and d["placement"] is None


def test_placement_api_hides_answers(client):
    d = client.get("/api/placement").json()
    assert len(d["questions"]) == 20
    assert all("answer" not in q and "why" not in q for q in d["questions"])


def test_grading_and_skips(client, placement, course):
    r = client.post("/api/placement/grade", json={"answers": answers_for(placement)}).json()
    assert all(s["passed"] for s in r["skills"].values())
    skippable = [s.lesson.id for s in course.path("core").steps if s.skip_if]
    assert r["skipped_steps"] == skippable
    r = client.post("/api/placement/grade",
                    json={"answers": answers_for(placement, wrong_skills=("python", "ml"))}).json()
    assert [k for k, v in r["skills"].items() if v["passed"]] == ["pytest"]
    assert r["skipped_steps"] == [s.lesson.id for s in course.path("core").steps if s.skip_if == "pytest"]
    r = client.post("/api/placement/grade", json={"answers": {}}).json()
    assert r["skipped_steps"] == [] and r["skills"]["python"]["score"] == 0


def test_grading_pass_boundaries(client, placement):
    answers = answers_for(placement)
    py = [q["id"] for q in placement["questions"] if q["skill"] == "python"]
    answers[py[0]] = (answers[py[0]] + 1) % 4
    answers[py[1]] = (answers[py[1]] + 1) % 4  # 6 of 8: still passes
    assert client.post("/api/placement/grade", json={"answers": answers}).json()["skills"]["python"]["passed"]
    answers[py[2]] = (answers[py[2]] + 1) % 4  # 5 of 8: fails
    s = client.post("/api/placement/grade", json={"answers": answers}).json()["skills"]["python"]
    assert s["score"] == 5 and not s["passed"]


def test_grading_validation(client):
    assert client.post("/api/placement/grade", json={"answers": {"zz": 0}}).status_code == 422
    assert client.post("/api/placement/grade", json={"answers": {"p1": 4}}).status_code == 422
    assert client.post("/api/placement/grade", json={"answers": {"p1": -1}}).status_code == 422


def test_placement_stored_per_learner(client, placement):
    h1, h2 = {"X-Learner-Id": "ann"}, {"X-Learner-Id": "bob"}
    client.post("/api/placement/grade", json={"answers": answers_for(placement)}, headers=h1)
    ann = client.get("/api/paths/core", headers=h1).json()
    bob = client.get("/api/paths/core", headers=h2).json()
    assert sum(s["skipped"] for s in ann["steps"]) == 8
    assert not any(s["skipped"] for s in bob["steps"])
    assert all(s["skip_reason"] for s in ann["steps"] if s["skipped"])
    # skipped steps drop out of progress and hours
    assert ann["active_steps"] == 27 and ann["active_hours"] < bob["active_hours"]
    # latest result replaces the earlier one
    client.post("/api/placement/grade", json={"answers": {}}, headers=h1)
    assert not any(s["skipped"] for s in client.get("/api/paths/core", headers=h1).json()["steps"])


def test_progress_percent(client):
    client.post("/api/progress/m0-l1/complete")
    d = client.get("/api/paths/core").json()
    assert d["completed_steps"] == 1 and d["progress_percent"] == round(100 / 35)
    assert d["steps"][0]["completed"]


def test_pages_render(client, placement):
    r = client.get("/paths")
    assert r.status_code == 200
    for tid in ("path-card", "core-steps", "path-step", "nav-paths"):
        assert f'data-testid="{tid}"' in r.text
    r = client.get("/placement")
    assert r.status_code == 200 and r.text.count('data-testid="placement-question"') == 20
    home = client.get("/").text
    assert 'data-testid="choose-path"' in home and 'href="/paths"' in home and 'href="/placement"' in home
    lesson = client.get("/lessons/m0-l1").text
    assert 'data-testid="path-chip"' in lesson
    client.post("/api/placement/grade", json={"answers": answers_for(placement)})
    assert 'data-testid="skip-reason"' in client.get("/paths").text
