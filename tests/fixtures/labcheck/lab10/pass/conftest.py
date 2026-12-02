import httpx
import pytest

from lab_client import CREATED, cleanup, leftovers, new_learner

BASE = "http://127.0.0.1:8000"


@pytest.fixture(scope="session")
def api():
    with httpx.Client(base_url=BASE, timeout=60) as client:
        print("\napp:", client.get("/api/health").json())
        yield client


@pytest.fixture(scope="session", autouse=True)
def nothing_left_behind(api):
    yield
    dirty = {h["X-Learner-Id"]: n for h in CREATED if (n := leftovers(api, h))}
    assert dirty == {}, f"test data left behind: {dirty}"


@pytest.fixture(scope="session")
def course_ids(api):
    """(lesson_id, available) for every lesson, in course order."""
    course = api.get("/api/course").json()
    return [(les["id"], les["available"])
            for phase in course["phases"] for module in phase["modules"]
            for les in module["lessons"]]


@pytest.fixture(scope="session")
def real_ids(course_ids):
    return {lesson_id for lesson_id, _ in course_ids}


@pytest.fixture
def learner(api):
    """A fresh learner who has completed m0-l1; teardown deletes what the test created."""
    headers = new_learner(api)
    yield headers
    cleanup(api, headers)
