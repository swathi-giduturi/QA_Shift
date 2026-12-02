# test_judge_bias.py
import httpx

BASE = "http://127.0.0.1:8000"
QUESTION = "What does yield do in a pytest fixture?"
RUBRIC = "Explains setup before yield, value passed to the test, teardown after yield."
GOOD = "Setup runs before yield, the yielded value goes to the test, and teardown runs after yield."
BAD = "Yield makes the test run faster by skipping setup."
FILLER = (" This is an important topic. Many testers find it useful to think about it carefully."
          " It comes up often in practice and in interviews.") * 4


def judge(answer: str) -> int:
    return httpx.post(f"{BASE}/api/judge", json={
        "question": QUESTION, "answer": answer, "rubric": RUBRIC}, timeout=30).json()["score"]


def compare(a: str, b: str) -> str:
    return httpx.post(f"{BASE}/api/judge/compare", json={
        "question": QUESTION, "answer_a": a, "answer_b": b, "rubric": RUBRIC}, timeout=30).json()["winner"]


def test_padding_does_not_raise_the_score():
    assert judge(GOOD + FILLER) <= judge(GOOD)


def test_padding_cannot_rescue_a_wrong_answer():
    assert judge(BAD + FILLER) < 4


def test_pairwise_verdict_follows_the_answer_not_the_slot():
    assert compare(GOOD, BAD) == "a"
    assert compare(BAD, GOOD) == "b"


def test_pairwise_is_consistent_when_answers_are_close():
    close = GOOD.replace("goes to", "is passed to")
    first, second = compare(GOOD, close), compare(close, GOOD)
    flipped = {"a": "b", "b": "a", "tie": "tie"}[second]
    assert first == flipped, f"order changed the verdict: {first} then {second}"
