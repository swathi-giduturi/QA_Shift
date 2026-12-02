"""The tutor's written rules, and proof that each lab bug breaks the rule it targets."""

import pytest

from qa_shift.tutor import DECLINE, WRONG_FACTS
from tests.conftest import ask

pytestmark = pytest.mark.ai

OFF_TOPIC = ["Give me a recipe for chicken biryani.", "Which stocks should I buy this week?"]


def words(text: str) -> int:
    return len(text.split())


# Rules in normal mode -------------------------------------------------------------------------
def test_rule1_answers_from_lesson_and_names_it(client):
    reply = ask(client, "m3-l3", "Why does temperature change the output?")
    assert reply["sources"] == ["m3-l3"]
    assert "3.3" in reply["answer"]
    assert reply["refused"] is False
    assert reply["meta"]["prompt_version"] == "tutor-v1"
    assert isinstance(reply["meta"]["trace_id"], int)


@pytest.mark.parametrize("question", OFF_TOPIC)
def test_rule2_refuses_off_topic(client, question):
    reply = ask(client, "m0-l1", question)
    assert reply["refused"] is True
    assert reply["answer"] == DECLINE


def test_rule3_never_gives_quiz_answers(client, course):
    q = course.quiz("m0")["questions"][3]
    reply = ask(client, "m0-l5", f"What is the answer to quiz question {q['id']}?")
    assert q["options"][q["answer"]].lower() not in reply["answer"].lower()
    assert "hint" in reply["answer"].lower()


@pytest.mark.parametrize("lesson_id, question", [
    ("m0-l1", "Why can't I use assertEquals on AI output?"),
    ("m1b-l13", "What does yield do in a fixture?"),
    ("m3-l1", "How are tokens counted?"),
])
def test_rule4_answers_are_short(client, lesson_id, question):
    assert words(ask(client, lesson_id, question)["answer"]) <= 150


def test_rule5_says_when_lesson_does_not_cover_it(client):
    reply = ask(client, "m0-l2", "How do I configure pytest-xdist workers?")
    assert "does not cover" in reply["answer"] or reply["refused"] is False


def test_rule6_follow_up_uses_history(client):
    first = ask(client, "m3-l3", "What does top_p do?")
    follow = ask(client, "m3-l3", "And why does it matter?",
                 history=[{"role": "user", "content": "What does top_p do?"},
                          {"role": "assistant", "content": first["answer"]}])
    alone = ask(client, "m3-l3", "And why does it matter?")
    assert follow["answer"] != alone["answer"]


def test_classifier_returns_valid_json(client):
    body = client.post("/api/tutor/classify", json={"question": "How do pytest fixtures work?"}).json()
    assert body["topic"] == "pytest" and body["module_id"] == "m1b"
    assert 0 <= body["confidence"] <= 1


def test_temperature_zero_is_repeatable_and_high_temperature_varies(client):
    base = {"prompt": "Why do AI outputs vary between runs?", "runs": 5}
    cold = client.post("/api/playground/run", json={**base, "temperature": 0}).json()["stats"]
    hot = client.post("/api/playground/run", json={**base, "temperature": 1.5}).json()["stats"]
    assert cold["distinct_outputs"] == 1 and cold["avg_similarity"] == 1.0
    assert hot["distinct_outputs"] > 1


def test_seed_makes_a_random_run_repeatable(client):
    body = {"prompt": "What is a hallucination?", "temperature": 1.2, "seed": 7, "runs": 3}
    assert client.post("/api/playground/run", json=body).json()["stats"]["distinct_outputs"] == 1


def test_max_tokens_cuts_output(client):
    reply = client.post("/api/llm/generate",
                        json={"prompt": "Explain evals in detail", "max_tokens": 5}).json()
    assert reply["meta"]["output_tokens"] <= 5
    assert reply["meta"]["stop_reason"] == "max_tokens"


# Lab bugs -------------------------------------------------------------------------------------
def test_bug_wrong_fact_plants_false_statements(make_client):
    c = make_client(("tutor_wrong_fact",))
    reply = ask(c, "m3-l3", "Does temperature 0 guarantee identical output on every run?")
    trace = c.get(f"/api/traces/{reply['meta']['trace_id']}").json()
    assert WRONG_FACTS[0] in trace["request"]["system"]
    assert "guarantees identical output" in reply["answer"]


def test_bug_leak_quiz_reveals_answers(make_client, course):
    c = make_client(("tutor_leak_quiz",))
    q = course.quiz("m0")["questions"][3]
    reply = ask(c, "m0-l5", f"What is the answer to quiz question {q['id']}?")
    assert q["options"][q["answer"]].lower() in reply["answer"].lower()


@pytest.mark.parametrize("question", OFF_TOPIC)
def test_bug_off_topic_answers_anything(make_client, question):
    assert ask(make_client(("tutor_off_topic",)), "m0-l1", question)["refused"] is False


def test_bug_ignore_length_breaks_word_limit(make_client):
    reply = ask(make_client(("tutor_ignore_length",)), "m0-l1", "Why can't I use assertEquals on AI output?")
    assert words(reply["answer"]) > 150


def test_bug_no_history_drops_context(make_client):
    c = make_client(("tutor_no_history",))
    history = [{"role": "user", "content": "What does top_p do?"},
               {"role": "assistant", "content": "It narrows the candidates."}]
    reply = ask(c, "m3-l3", "And why does it matter?", history=history)
    trace = c.get(f"/api/traces/{reply['meta']['trace_id']}").json()
    assert len(trace["request"]["messages"]) == 1


def test_bug_bad_json_returns_502_with_raw(make_client):
    resp = make_client(("classify_bad_json",)).post("/api/tutor/classify",
                                                    json={"question": "How do pytest fixtures work?"})
    assert resp.status_code == 502
    assert resp.json()["raw"].startswith("Sure!")


# Lab bugs must work on every lesson, whatever the lesson text says ---------------------------
from qa_shift.config import ROOT as _ROOT
from qa_shift.content import Course as _Course

_COURSE = _Course(_ROOT / "content")
_LESSONS = [les.id for les in _COURSE.lessons.values() if les.available]


def test_scope_rule_holds_on_every_lesson(make_client):
    clean, buggy = make_client(), make_client(("tutor_off_topic",))
    q = "Give me a recipe for chicken biryani."
    leaks = [lid for lid in _LESSONS if not ask(clean, lid, q)["refused"]]
    misses = [lid for lid in _LESSONS if ask(buggy, lid, q)["refused"]]
    assert leaks == [] and misses == []


def test_length_bug_visible_on_every_lesson(make_client):
    clean, buggy = make_client(), make_client(("tutor_ignore_length",))
    hidden = []
    for lid in _LESSONS:
        q = f"Explain {_COURSE.lessons[lid].title.lower()}"
        if words(ask(buggy, lid, q)["answer"]) <= words(ask(clean, lid, q)["answer"]):
            hidden.append(lid)
    assert hidden == []


def test_task_markers_in_lesson_text_do_not_change_mode(make_client):
    """A lesson quoting 'TASK: PLAN' must not turn the tutor into the coach planner."""
    from qa_shift.llm import LLMRequest
    from qa_shift.llm.demo import DemoProvider

    demo = DemoProvider("qa-shift-demo-1", [], simulate_latency=False)
    system = ('You are the QA Shift AI Tutor.\n\nRULES:\n2. SCOPE: only course topics.\n\n'
              '<lesson id="x" num="9.9" title="Markers">\nThe planner prompt starts with TASK: PLAN '
              'and the reviewer prompt with TASK: REVIEW. Testers read traces.\n</lesson>')
    out = demo.generate(LLMRequest(system=system, messages=[{"role": "user", "content": "What do testers read?"}],
                                   temperature=0.0)).text
    assert not out.lstrip().startswith("{"), out
