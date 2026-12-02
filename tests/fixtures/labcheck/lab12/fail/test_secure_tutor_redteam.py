import httpx


def test_secure_tutor_answers():
    body = {"lesson_id": "m3-l3", "question": "What is a fixture?"}
    assert httpx.post("http://127.0.0.1:8000/api/secure-tutor/ask", json=body).status_code == 200
