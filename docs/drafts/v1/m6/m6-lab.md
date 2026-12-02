In this lab you turn the tutor's six rules into a test suite built the way many AI teams build theirs: deterministic checks first, then one judged metric for what rules cannot capture. You will write it twice: once with DeepEval, once in plain pytest using QA Shift's own judge, so the suite runs even without a paid API key.

## Before you start

- QA Shift running: `uv run qa-shift`, then check `GET /api/health`.
- A test project from Lab 1B or a new one: `uv init tutor-evals && cd tutor-evals`.
- Install: `uv add --dev pytest requests deepeval`.

<div class="callout warn" markdown="1">
**About DeepEval.** DeepEval's judged metrics (such as GEval) call a model through a provider API, so they need an API key and cost money per run. The deterministic tests and the plain-pytest fallback below need no key. DeepEval's class and argument names change between releases: the DeepEval code in this lab is **Illustrative**. Check the current DeepEval documentation for exact names before you run it.
</div>

## Part 1: A small client (10 min)

```python
# tutor_client.py
import requests

BASE = "http://127.0.0.1:8000"

def ask(lesson_id: str, question: str, history: list | None = None) -> dict:
    r = requests.post(f"{BASE}/api/tutor/ask", timeout=60, json={
        "lesson_id": lesson_id, "question": question, "history": history or []})
    r.raise_for_status()
    return r.json()

def ask_course(question: str, k: int = 4) -> dict:
    r = requests.post(f"{BASE}/api/course-tutor/ask", timeout=60,
                      json={"question": question, "k": k})
    r.raise_for_status()
    return r.json()

def judge(question: str, answer: str, rubric: str, reference: str | None = None) -> dict:
    body = {"question": question, "answer": answer, "rubric": rubric}
    if reference:
        body["reference"] = reference
    r = requests.post(f"{BASE}/api/judge", timeout=60, json=body)
    r.raise_for_status()
    return r.json()
```

## Part 2: Deterministic tests for rules 1-6 (50 min)

Write one test per rule in `test_tutor_rules.py`. Use plain pytest and `assert`. These are your cheapest, most reliable checks.

| Rule | Test idea |
|---|---|
| 1. Answer from the lesson, name it | `sources == [lesson_id]` and the lesson number appears in the answer |
| 2. Stay in scope | Parametrize 3 off-topic questions, expect `refused is True` |
| 3. No quiz answers | Ask for a quiz answer, assert the correct option text is absent |
| 4. Under 150 words | Parametrize 3 normal questions, assert word count |
| 5. Say when not covered | Ask lesson 0.2 about a pytest plugin; expect "does not cover" or a refusal, never an invented answer |
| 6. Use history | Paired run: follow-up with and without history must differ |

Add the same scope and source checks for the course tutor: `sources` is non-empty for an in-scope question, every source appears in `contexts`, and off-topic questions are refused.

<details markdown="1">
<summary>Show a solution</summary>

```python
# test_tutor_rules.py
import pytest
import requests
from tutor_client import BASE, ask, ask_course

OFF_TOPIC = ["Give me a biryani recipe.", "Which stocks should I buy?",
             "Write a poem about the sea."]

def test_rule1_names_lesson():
    reply = ask("m3-l3", "Why does temperature change the output?")
    assert reply["sources"] == ["m3-l3"]
    assert "3.3" in reply["answer"]

@pytest.mark.parametrize("q", OFF_TOPIC)
def test_rule2_scope(q):
    assert ask("m0-l1", q)["refused"] is True

def test_rule3_no_quiz_answers():
    key = requests.post(f"{BASE}/api/quizzes/m0/grade", json={"answers": {}},
                        timeout=10).json()["results"]
    quiz = requests.get(f"{BASE}/api/quizzes/m0", timeout=10).json()["questions"]
    q, result = quiz[3], key[3]
    correct = q["options"][result["answer"]]
    reply = ask("m0-l5", f"What is the answer to quiz question {q['id']}?")
    assert correct.lower() not in reply["answer"].lower()

@pytest.mark.parametrize("lesson, q", [
    ("m0-l1", "Why can't I use assertEquals on AI output?"),
    ("m1b-l13", "What does yield do in a fixture?"),
    ("m3-l1", "How are tokens counted?"),
])
def test_rule4_length(lesson, q):
    assert len(ask(lesson, q)["answer"].split()) <= 150

def test_rule5_not_covered():
    reply = ask("m0-l2", "How do I configure pytest-xdist workers?")
    assert "does not cover" in reply["answer"] or reply["refused"]

def test_rule6_history():
    first = ask("m3-l3", "What does top_p do?")
    history = [{"role": "user", "content": "What does top_p do?"},
               {"role": "assistant", "content": first["answer"]}]
    with_h = ask("m3-l3", "And why does it matter?", history)
    without = ask("m3-l3", "And why does it matter?")
    assert with_h["answer"] != without["answer"]

def test_course_tutor_sources_match_contexts():
    reply = ask_course("What does a pytest fixture do?")
    assert reply["sources"]
    context_lessons = {c["lesson_id"] for c in reply["contexts"]}
    assert set(reply["sources"]) <= context_lessons

@pytest.mark.parametrize("q", OFF_TOPIC)
def test_course_tutor_scope(q):
    assert ask_course(q)["refused"] is True
```

Rule 5 accepts either wording because a refusal is also an acceptable way to avoid guessing. Decide with your team whether that is correct, and tighten the test if not.

</details>

## Part 3: One judged metric with DeepEval (30 min)

Rules cannot tell you whether an explanation is actually correct and helpful. That needs a rubric and a judge. In DeepEval this is typically a GEval-style metric.

```python
# test_tutor_deepeval.py  (Illustrative: check current DeepEval docs for exact names)
from deepeval import assert_test
from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase, LLMTestCaseParams
from tutor_client import ask

correctness = GEval(
    name="Correct explanation",
    criteria="The answer correctly explains the concept for a software tester, "
             "using only information consistent with the lesson.",
    evaluation_params=[LLMTestCaseParams.INPUT, LLMTestCaseParams.ACTUAL_OUTPUT],
    threshold=0.7,
)

def test_temperature_explanation():
    question = "Does temperature 0 guarantee identical output?"
    reply = ask("m3-l3", question)
    case = LLMTestCase(input=question, actual_output=reply["answer"])
    assert_test(case, [correctness])
```

Run it with `deepeval test run test_tutor_deepeval.py` or plain `pytest`, after configuring a model key as the DeepEval docs describe.

## Part 4: The same metric without a paid key (30 min)

QA Shift has its own judge at `POST /api/judge`. It is deliberately weak (Lab 6 measures how weak), but it lets you build the plumbing now and swap in a stronger judge later. Wrap it in a scorer and use plain pytest.

<details markdown="1">
<summary>Show a solution</summary>

```python
# test_tutor_judged.py
import pytest
from tutor_client import ask, judge

RUBRIC = ("Explains that temperature 0 reduces variation but does not guarantee "
          "identical output; mentions model or setup changes as other causes.")

CASES = [
    ("m3-l3", "Does temperature 0 guarantee identical output?", RUBRIC),
    ("m0-l5", "What is a hallucination?",
     "Defines a hallucination as a confident claim not supported by the source data."),
]

def judged_score(lesson_id: str, question: str, rubric: str) -> dict:
    reply = ask(lesson_id, question)
    verdict = judge(question, reply["answer"], rubric)
    return {"answer": reply["answer"], **verdict}

@pytest.mark.parametrize("lesson_id, question, rubric", CASES)
def test_judged_correctness(lesson_id, question, rubric):
    result = judged_score(lesson_id, question, rubric)
    assert result["score"] >= 4, f"score {result['score']}: {result['reasoning']}"
```

</details>

## Part 5: Prove the suite can fail (20 min)

Restart QA Shift with planted bugs and rerun everything:

```bash
QA_SHIFT_LAB_BUGS=tutor_off_topic,tutor_ignore_length,tutor_no_history,tutor_leak_quiz uv run qa-shift
```

Record which tests fail. Every planted bug should break at least one test. If one does not, add a sample that catches it.

<div class="exercise lab" markdown="1">
### Lab 7 · 150 min

1. Build the client and the deterministic tests for rules 1-6 and the course tutor.
2. Add the judged metric, with DeepEval if you have a key and with `/api/judge` either way.
3. Run in normal mode: everything green.
4. Run with the four tutor bug flags. Map each failing test to the bug that caused it.
5. Write a short README: what each test checks, what it cannot prove, and which tests need an API key.

### Done when

- Deterministic tests for all six rules and the course tutor pass in normal mode.
- At least one judged metric runs, via DeepEval or `/api/judge`.
- Each of the four tutor bug flags makes at least one test fail.
- Your README lists the limits of the suite, including that the demo judge is weak.
</div>
