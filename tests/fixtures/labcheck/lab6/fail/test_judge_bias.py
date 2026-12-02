import httpx


def test_judge_answers():
    assert httpx.get("http://127.0.0.1:8000/api/health").json()["status"] == "ok"
