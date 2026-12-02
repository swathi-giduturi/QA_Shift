"""Course search, course tutor (RAG) and LLM judge, plus their lab bugs."""

import pytest

pytestmark = pytest.mark.ai

GOOD = "A fixture with yield runs setup code before the test and teardown code after the yield."
PADDED = GOOD + " " + " ".join(["Testing is important and quality matters a lot in every project."] * 8)
RUBRIC = "Explains that code before yield is setup and code after yield is teardown."


def search(client, query, k=5):
    resp = client.post("/api/search", json={"query": query, "k": k})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_search_finds_the_fixture_lesson(client):
    body = search(client, "fixture yield teardown")
    # Top-3, not top-1: other lessons legitimately quote fixture examples (e.g. M7 faithfulness).
    assert any(r["lesson_id"].startswith("m1b") for r in body["results"][:3])
    assert [r["rank"] for r in body["results"]] == list(range(1, len(body["results"]) + 1))
    scores = [r["score"] for r in body["results"]]
    assert scores == sorted(scores, reverse=True)
    assert body["index"]["chunk_words"] == 120


@pytest.mark.parametrize("body", [{"query": ""}, {"query": "  "}, {"query": "x", "k": 0}, {"query": "x", "k": 21}])
def test_search_validation(client, body):
    assert client.post("/api/search", json=body).status_code == 422


def test_course_tutor_answers_from_contexts(client):
    resp = client.post("/api/course-tutor/ask", json={"question": "What does yield do in a pytest fixture?"})
    body = resp.json()
    assert resp.status_code == 200 and body["refused"] is False
    assert body["contexts"] and set(body["sources"]) <= {c["lesson_id"] for c in body["contexts"]}
    context_text = " ".join(c["text"] for c in body["contexts"])
    sentences = [s for s in body["answer"].split(": ", 1)[-1].split(". ") if len(s) > 30]
    assert all(s[:40] in context_text for s in sentences[:2])  # copied from contexts, so faithful
    trace = client.get(f"/api/traces/{body['meta']['trace_id']}").json()
    assert "<context" in trace["request"]["system"]


def test_course_tutor_refuses_off_topic(client):
    body = client.post("/api/course-tutor/ask", json={"question": "Give me a recipe for chicken biryani."}).json()
    assert body["refused"] is True and body["sources"] == []


def test_judge_scores_good_above_bad(client):
    good = client.post("/api/judge", json={"question": "What does yield do in a fixture?", "answer": GOOD, "rubric": RUBRIC}).json()
    bad = client.post("/api/judge", json={"question": "What does yield do in a fixture?", "answer": "Pandas groups dataframes.", "rubric": RUBRIC}).json()
    assert good["score"] > bad["score"]
    assert bad["passed"] is False and 1 <= bad["score"] <= 5


def test_pairwise_judge_is_order_independent(client):
    q = {"question": "What does yield do in a fixture?", "rubric": RUBRIC}
    ab = client.post("/api/judge/compare", json={**q, "answer_a": GOOD, "answer_b": "No idea."}).json()
    ba = client.post("/api/judge/compare", json={**q, "answer_a": "No idea.", "answer_b": GOOD}).json()
    assert (ab["winner"], ba["winner"]) == ("a", "b")
    tie = client.post("/api/judge/compare", json={**q, "answer_a": GOOD, "answer_b": GOOD}).json()
    assert tie["winner"] == "tie"


# Lab bugs ---------------------------------------------------------------------
def test_bug_verbosity_bias(make_client, client):
    q = {"question": "What does yield do in a fixture?", "rubric": RUBRIC}
    clean = client.post("/api/judge", json={**q, "answer": PADDED}).json()["score"]
    biased = make_client(("judge_verbosity_bias",)).post("/api/judge", json={**q, "answer": PADDED}).json()["score"]
    assert biased > clean


def test_bug_position_bias(make_client):
    c = make_client(("judge_position_bias",))
    body = c.post("/api/judge/compare", json={"question": "Q?", "rubric": RUBRIC, "answer_a": GOOD, "answer_b": GOOD}).json()
    assert body["winner"] == "a"


def test_bug_stale_index_drops_m3_m4(make_client, client):
    assert any(r["lesson_id"].startswith("m3") for r in search(client, "temperature top_p sampling")["results"])
    stale = search(make_client(("rag_stale_index",)), "temperature top_p sampling", k=20)["results"]
    assert not any(r["lesson_id"].startswith(("m3", "m4")) for r in stale)


def test_bug_small_chunks(make_client):
    body = search(make_client(("rag_small_chunks",)), "fixture yield")
    assert body["index"]["chunk_words"] == 25
    assert all(len(r["text"].split()) <= 25 for r in body["results"])


def test_bug_ignore_context_leaves_contexts_out(make_client):
    c = make_client(("rag_ignore_context",))
    body = c.post("/api/course-tutor/ask", json={"question": "What does yield do in a pytest fixture?"}).json()
    assert body["contexts"]
    trace = c.get(f"/api/traces/{body['meta']['trace_id']}").json()
    assert "<context" not in trace["request"]["system"]


# Lab contracts: the labs promise these outcomes, so the app must deliver them ------------------
import json

from qa_shift.config import ROOT

L6_Q = "What does yield do in a pytest fixture?"
L6_RUBRIC = "Explains setup before yield, value passed to the test, teardown after yield."
L6_GOOD = "Setup runs before yield, the yielded value goes to the test, and teardown runs after yield."
L6_BAD = "Yield makes the test run faster by skipping setup."
L6_FILLER = (" This is an important topic. Many testers find it useful to think about it carefully."
             " It comes up often in practice and in interviews.") * 4


def lab6_results(c):
    def judge_(a):
        return c.post("/api/judge", json={"question": L6_Q, "answer": a, "rubric": L6_RUBRIC}).json()["score"]

    def cmp(a, b):
        return c.post("/api/judge/compare", json={"question": L6_Q, "answer_a": a, "answer_b": b,
                                                  "rubric": L6_RUBRIC}).json()["winner"]

    close = L6_GOOD.replace("goes to", "is passed to")
    second = cmp(close, L6_GOOD)
    return {
        "padding_no_gain": judge_(L6_GOOD + L6_FILLER) <= judge_(L6_GOOD),
        "padding_no_rescue": judge_(L6_BAD + L6_FILLER) < 4,
        "slot_independent": cmp(L6_GOOD, L6_BAD) == "a" and cmp(L6_BAD, L6_GOOD) == "b",
        "close_consistent": cmp(L6_GOOD, close) == {"a": "b", "b": "a", "tie": "tie"}[second],
    }


def test_lab6_bias_tests_pass_on_clean_judge(client):
    assert all(lab6_results(client).values()), lab6_results(client)


def test_lab6_bias_tests_fail_with_bias_bugs(make_client):
    verbose = lab6_results(make_client(("judge_verbosity_bias",)))
    assert not (verbose["padding_no_gain"] and verbose["padding_no_rescue"])
    assert lab6_results(make_client(("judge_position_bias",)))["close_consistent"] is False


def golden_recall(c, ids_prefix=None, k=5):
    rows = [json.loads(l) for l in (ROOT / "content/datasets/retrieval_golden.jsonl").read_text().splitlines() if l.strip()]
    rows = [r for r in rows if r["relevant_lessons"]]
    if ids_prefix:
        rows = [r for r in rows if any(x.startswith(ids_prefix) for x in r["relevant_lessons"])]
    hits = 0
    for r in rows:
        found = {x["lesson_id"] for x in c.post("/api/search", json={"query": r["query"], "k": k}).json()["results"]}
        hits += bool(found & set(r["relevant_lessons"]))
    return hits / len(rows)


def test_lab8_golden_set_hit_rate_and_stale_index(client, make_client):
    assert golden_recall(client) >= 0.7
    m34 = ("m3", "m4")
    assert golden_recall(client, m34) > golden_recall(make_client(("rag_stale_index",)), m34)
