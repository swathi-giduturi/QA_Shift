from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from qa_shift.config import ROOT, Settings
from qa_shift.content import Course
from qa_shift.main import create_app

# Lab reference solutions and weak samples are learner artefacts, run only by the lab checkers.
collect_ignore_glob = ["fixtures/*"]


@pytest.fixture(scope="session")
def course() -> Course:
    return Course(ROOT / "content")


@pytest.fixture
def make_client(tmp_path: Path):
    """Build a client with chosen lab bugs. Tutor temperature 0 keeps answers repeatable."""

    def _make(bugs: tuple[str, ...] = (), temperature: float = 0.0, rate_limit: int = 100_000,
              demo_latency: bool = False) -> TestClient:
        settings = Settings(
            db_path=tmp_path / f"qs-{'-'.join(bugs) or 'clean'}.db",
            lab_bugs=frozenset(bugs),
            tutor_temperature=temperature,
            demo_latency=demo_latency,
            rate_limit=rate_limit,  # high, so only the rate-limit tests ever see a 429
        )
        return TestClient(create_app(settings))

    return _make


@pytest.fixture
def client(make_client) -> TestClient:
    return make_client()


def ask(client: TestClient, lesson_id: str, question: str, history=None) -> dict:
    resp = client.post("/api/tutor/ask",
                       json={"lesson_id": lesson_id, "question": question, "history": history or []})
    assert resp.status_code == 200, resp.text
    return resp.json()
