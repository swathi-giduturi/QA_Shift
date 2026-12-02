import httpx


def test_agent_answers():
    body = {"goal": "What have I completed?"}
    assert httpx.post("http://127.0.0.1:8000/api/agent/run", json=body).status_code == 200
