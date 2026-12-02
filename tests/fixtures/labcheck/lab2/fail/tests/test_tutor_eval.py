import requests


def test_tutor_answers():
    r = requests.post("http://127.0.0.1:8000/api/tutor/ask",
                      json={"lesson_id": "m0-l1", "question": "What does temperature control?"})
    assert r.status_code == 200
