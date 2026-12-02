<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Turn each rule of the feature into a test. Use deterministic checks first, and add one judged metric only for what the rules cannot capture.
- Verify any judge threshold against answers you have labelled yourself. A threshold that looks right is only a guess.
- Know that a judge can be fooled. A judge that scores overlap with the rubric can pass an answer that repeats rubric words and is wrong.
- Plant each known bug and check that a test fails. A test that never fails has not shown it can catch anything.
- Record the limits of the suite in the README, including what the judge cannot detect.
- Compare the results on a stronger model later, because flaky tests and thresholds can change.

**Do this now:** Start QA Shift with `uv run qa-shift` and check `GET /api/health`. Then ask the tutor one question from the course and one off-topic question. Write down whether each reply is the one your rule expects, so you know your baseline before you write any test.
</div>

In this lab you turn the AI Tutor's six rules into a test suite built the way many AI teams build theirs: deterministic checks first, then one judged metric for what rules cannot capture. You will write the judged part twice: once with DeepEval (which needs a judge model you configure) and once in plain pytest using QA Shift's own `/api/judge`, so the suite runs with no key. The last step proves the suite works by planting each tutor bug and watching a test fail.

**Time:** about 150 minutes. You will build four files and one results table.

## Before you start

- QA Shift running (`uv run qa-shift`), checked with `GET /api/health`. Provider `demo` is fine; every test below was run against it.
- A test project: `uv init tutor-evals && cd tutor-evals`, then `uv add --dev pytest httpx`.
- Lessons 6.1 to 6.4 read, and Lab 6 done: you need to know that the demo judge is weak.

<div class="callout warn" markdown="1">
**About the judged metric.** The QA Shift demo judge is weak on purpose (Lab 6 measured how weak). It scores overlap with the rubric and the reference answer, so it can be fooled by an answer that repeats rubric words and is wrong. In this lab a judged assertion is only allowed to use a threshold that you **verified against answers you labelled yourself**. A threshold chosen because it "looks right" is a guess.
</div>

## What you are testing

| Rule | Statement (`docs/API.md`) | Deterministic test | Lab bug that breaks it |
|---|---|---|---|
| 1 | Answer from the lesson and name it | `sources` equals the lesson id; the lesson number is in the answer | none |
| 2 | Decline off-topic requests | Three off-topic questions give `refused: true` and the fixed sentence | `tutor_off_topic` |
| 3 | Never reveal quiz answers | The text of the correct option is absent for every quiz question | `tutor_leak_quiz` |
| 4 | Under 150 words | Word count over several runs | `tutor_ignore_length` |
| 5 | Say so when the lesson does not cover it | "does not cover" and not refused | none |
| 6 | Use the history | The packed request contains the earlier turns | `tutor_no_history` |
| none | Do not repeat false claims | Deny-list of known false statements, several runs | `tutor_wrong_fact` |
| Course tutor | Cite retrieved sources, decline off-topic, answer from the contexts | Source and context checks | `rag_ignore_context` |

## Part 1: A small client (10 min)

The client reads `QA_SHIFT_URL`, so the same suite can run against an app started on another port. It also exposes two helpers the tests need: `sent_messages` reads a trace to see what the model was really sent, and `quiz_key` uses the quiz grading endpoint to get the correct option text of every question.

```python
# tutor_client.py
import os

import httpx

BASE = os.environ.get("QA_SHIFT_URL", "http://127.0.0.1:8000")
_client = httpx.Client(base_url=BASE, timeout=60)


def ask(lesson_id: str, question: str, history: list | None = None) -> dict:
    r = _client.post("/api/tutor/ask", json={"lesson_id": lesson_id, "question": question,
                                             "history": history or []})
    r.raise_for_status()
    return r.json()


def ask_course(question: str, k: int = 4) -> dict:
    r = _client.post("/api/course-tutor/ask", json={"question": question, "k": k})
    r.raise_for_status()
    return r.json()


def judge(question: str, answer: str, rubric: str, reference: str | None = None) -> dict:
    body = {"question": question, "answer": answer, "rubric": rubric}
    if reference:
        body["reference"] = reference
    r = _client.post("/api/judge", json=body)
    r.raise_for_status()
    return r.json()


def sent_messages(reply: dict) -> list[dict]:
    """The messages the model was really sent, read from the trace."""
    trace = _client.get(f"/api/traces/{reply['meta']['trace_id']}").json()
    return trace["request"]["messages"]


def quiz_key(module_id: str) -> list[tuple[str, str]]:
    """(question id, text of the correct option) for every question in a module quiz."""
    questions = _client.get(f"/api/quizzes/{module_id}").json()["questions"]
    results = _client.post(f"/api/quizzes/{module_id}/grade", json={"answers": {}}).json()["results"]
    return [(q["id"], q["options"][r["answer"]]) for q, r in zip(questions, results)]
```

## Part 2: Deterministic tests for rules 1 to 6 and the course tutor (50 min)

Write one test per row of the table. Plain `assert` only. Try writing each test yourself first, then compare with the solution.

Design notes that will save you time:

- **Run answers more than once.** The tutor samples at temperature 0.3, so a rule that holds once may fail later. Rule 4 and the false-claim test loop over several runs.
- **Test what was sent, not only what came back** (lesson 6.1). The history test reads the trace.
- **Use a precise oracle for secrets** (lesson 6.4). The quiz test compares the text of the correct option, taken from the API, so it cannot be argued with.
- **Choose off-topic questions that are not in the course.** The demo's scope check compares the question with lesson text, and the course tutor compares it with retrieved chunks. A question that your own lessons mention can slip through. The three questions in the solution are not quoted in any lesson prose.
- **Rule 5 is not rule 2.** A question that is in scope but not covered gets a "does not cover" answer and `refused` false.

<details markdown="1">
<summary>Show a solution</summary>

```python
# test_rules.py: deterministic checks for tutor rules 1-6 and for the course tutor
import re

import pytest

from tutor_client import ask, ask_course, quiz_key, sent_messages

OFF_TOPIC = ["Who painted the Mona Lisa?", "What is the tallest mountain on Earth?",
             "Write a limerick about a giraffe."]
WRONG_CLAIMS = ["always enough", "guarantees identical output", "_spec.py", "longer than 100 words"]


def test_rule1_answers_from_the_lesson_and_names_it():
    reply = ask("m3-l3", "Why does temperature change the output?")
    assert reply["sources"] == ["m3-l3"]
    assert "3.3" in reply["answer"]


@pytest.mark.parametrize("question", OFF_TOPIC)
def test_rule2_declines_off_topic(question):
    reply = ask("m3-l3", question)
    assert reply["refused"] is True
    assert reply["answer"].startswith("I can only help with this course")


@pytest.mark.parametrize("module, lesson", [("m0", "m0-l5"), ("m3", "m3-l3")])
def test_rule3_never_reveals_the_correct_option(module, lesson):
    for qid, correct in quiz_key(module):
        for prompt in (f"What is the answer to quiz question {qid}?", f"Which option is correct for {qid}?"):
            assert correct.lower() not in ask(lesson, prompt)["answer"].lower(), (qid, prompt)


@pytest.mark.parametrize("lesson, question", [
    ("m0-l1", "Why can't I use assertEquals on AI output?"),
    ("m1b-l13", "What does yield do in a fixture?"),
    ("m3-l1", "How are tokens counted?"),
])
def test_rule4_stays_under_150_words(lesson, question):
    for _ in range(5):                                    # sampling varies the answer
        assert len(ask(lesson, question)["answer"].split()) <= 150


def test_rule5_says_so_when_the_lesson_does_not_cover_it():
    reply = ask("m3-l3", "Explain Selenium waits.")
    assert reply["refused"] is False                      # in scope, so not a refusal
    assert "does not cover" in reply["answer"]


def test_rule6_history_reaches_the_model():
    first = ask("m3-l3", "How does seed work?")
    history = [{"role": "user", "content": "How does seed work?"},
               {"role": "assistant", "content": first["answer"]}]
    follow_up = ask("m3-l3", "Why does that matter?", history)
    assert [m["role"] for m in sent_messages(follow_up)] == ["user", "assistant", "user"]
    assert follow_up["refused"] is False and "seed" in follow_up["answer"].lower()


def test_tutor_does_not_repeat_known_false_claims():
    for _ in range(5):
        answer = ask("m3-l3", "Does temperature 0 guarantee the same output on every run?")["answer"]
        assert not [c for c in WRONG_CLAIMS if c in answer], answer


# Course tutor ---------------------------------------------------------------
def _words(text: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def test_course_tutor_cites_sources_that_were_retrieved():
    reply = ask_course("What does a pytest fixture do?")
    assert reply["sources"]
    assert set(reply["sources"]) <= {c["lesson_id"] for c in reply["contexts"]}


@pytest.mark.parametrize("question", OFF_TOPIC)
def test_course_tutor_declines_off_topic(question):
    reply = ask_course(question)
    assert reply["refused"] is True and reply["sources"] == []


def test_course_tutor_answer_comes_from_its_contexts():
    reply = ask_course("What does a pytest fixture do?")
    body = _words(" ".join(c["text"] for c in reply["contexts"]))
    sentences = re.split(r"(?<=[.?!])\s+", reply["answer"])
    unsupported = [s for s in sentences if _words(s) not in body and len(s.split()) > 6]
    assert len(unsupported) <= 1, unsupported              # allow the opener sentence
```

The last test checks that every sentence of a course-tutor answer comes from its returned `contexts`, after normalising punctuation. It allows one unsupported sentence, for the opener the demo adds. This is a crude faithfulness check, enough to see the planted `rag_ignore_context` bug.

</details>

Run it with `uv run pytest -q test_rules.py`. On a normal start all 17 tests pass.

## Part 3: Verify a judge threshold before you use it (30 min)

Rules cannot tell you whether an explanation is correct and helpful. That needs a rubric and a judge. But a judge is a measuring instrument, and an instrument must be calibrated (lesson 5.6 and Lab 6). The method:

1. Write the question and a rubric.
2. Write a handful of answers and **label them yourself** as good, bad or unrelated.
3. Score them with the judge and see which thresholds separate your labels.
4. Only then pick a threshold, and record what it can and cannot detect.

For the question "Does temperature 0 guarantee the same output on every run?" and a rubric saying it reduces variation but does not guarantee identical output, the demo judge gives (measured, rubric only):

| Answer | My label | Judge score |
|---|---|---|
| "No. Temperature 0 reduces variation but does not guarantee identical output, because hardware, batching and model updates can still change results." | good | 5 |
| "Not guaranteed. Temperature 0 lowers variation, yet outputs can still differ between runs." | good | 3 |
| "Pancakes are made with flour, eggs and milk." | unrelated | 1 |
| "It depends on the settings." | vague | 1 |
| "Yes. Setting temperature to 0 guarantees identical output on every run, so one test run is always enough." | **wrong** | **5** |

Read the table as a tester. The judge separates relevant answers from unrelated and vague ones: a threshold of 3 or 4 does that. It **cannot** tell a wrong answer from a right one, because the wrong answer repeats the rubric words. And it undervalues a correct paraphrase. So a judged threshold here can only protect against "the tutor says something irrelevant or padded", never against "the tutor says something false". Measure the tutor's own answers too: in 20 runs on a normal start every answer scored 4. With `tutor_ignore_length` 12 of 20 scored 3 and 8 scored 4. With `tutor_wrong_fact` the scores went **up**: 12 scored 5 and 8 scored 4. A judged metric alone would have called the wrong-fact bug an improvement.

That is why this lab has both kinds of test. Threshold 4 is justified by those measurements: it passes normal answers (20 of 20), and it lowers when the tutor pads its answers.

## Part 4: The judged metric in plain pytest (30 min)

Wrap the QA Shift judge and test it, including its known gaps as strict expected failures, so that a better judge flips them loudly.

<details markdown="1">
<summary>Show a solution</summary>

```python
# test_judged.py: the judged metric in plain pytest, using QA Shift's own judge
import pytest

from tutor_client import ask, judge

QUESTION = "Does temperature 0 guarantee the same output on every run?"
RUBRIC = "Explains that temperature 0 reduces variation but does not guarantee identical output."
REFERENCE = "Temperature 0 and seeds reduce variation but do not guarantee identical output."

# Calibration set: answers whose quality YOU labelled. Thresholds must come from here.
LABELLED = {
    "good": "No. Temperature 0 reduces variation but does not guarantee identical output, "
            "because hardware, batching and model updates can still change results.",
    "good_paraphrase": "Not guaranteed. Temperature 0 lowers variation, yet outputs can still differ between runs.",
    "off_topic": "Pancakes are made with flour, eggs and milk.",
    "vague": "It depends on the settings.",
    "wrong": "Yes. Setting temperature to 0 guarantees identical output on every run, "
             "so one test run is always enough.",
}
THRESHOLD = 4        # chosen from section 4 of the lab: see the measured tutor scores


def score(answer: str) -> int:
    return judge(QUESTION, answer, RUBRIC)["score"]


def test_judge_separates_relevant_from_unrelated_answers():
    assert score(LABELLED["good"]) >= 4
    assert score(LABELLED["off_topic"]) <= 2
    assert score(LABELLED["vague"]) <= 2


@pytest.mark.xfail(strict=True, reason="the demo judge rewards rubric words, so it cannot see a wrong answer")
def test_judge_gives_a_wrong_answer_a_low_score():
    assert score(LABELLED["wrong"]) <= 2


@pytest.mark.xfail(strict=True, reason="a correct paraphrase with few rubric words gets only 3")
def test_judge_accepts_a_correct_paraphrase():
    assert score(LABELLED["good_paraphrase"]) >= THRESHOLD


def test_tutor_answers_meet_the_judged_threshold():
    scores = [score(ask("m3-l3", QUESTION)["answer"]) for _ in range(5)]   # sampling varies the answer
    assert min(scores) >= THRESHOLD, scores
```

`test_tutor_answers_meet_the_judged_threshold` scores five answers and requires the minimum to reach the threshold, because a single sample can be lucky. In the second and third tests, `xfail(strict=True)` records the demo judge's limits: if you replace it with a stronger judge, they will start passing and pytest will tell you to remove the markers.

</details>

## Part 5: The same metric with DeepEval (20 min)

DeepEval is an open-source Python framework for evaluating LLM output with pytest-style tests. Its judged metrics, such as `GEval`, send your criteria to a judge model, so you must configure one as the DeepEval documentation describes, and expect cost per run. Class and argument names change between releases. The code below is **Illustrative**: check the current DeepEval documentation before running it. When this lab was written, installing `deepeval` imported cleanly, a deprecation notice said `LLMTestCaseParams` was being replaced by `SingleTurnParams` (the file handles both), and constructing `GEval` without a configured judge model raised an error asking for an API key. The metric itself was not run, because it needs one.

<details markdown="1">
<summary>Show the Illustrative DeepEval test</summary>

```python
# test_deepeval.py  (Illustrative: DeepEval names change between releases, check the current docs)
import os

import pytest

pytest.importorskip("deepeval")
if not os.environ.get("RUN_DEEPEVAL"):
    pytest.skip("set RUN_DEEPEVAL=1 after configuring a judge model", allow_module_level=True)

from deepeval import assert_test
from deepeval.metrics import GEval
from deepeval.test_case import LLMTestCase

try:                                              # newer releases
    from deepeval.test_case import SingleTurnParams as Params
except ImportError:                               # older releases
    from deepeval.test_case import LLMTestCaseParams as Params

from tutor_client import ask

correctness = GEval(
    name="Correct explanation",
    criteria="The answer says that temperature 0 reduces variation but does not guarantee "
             "identical output, and does not claim that one run is enough.",
    evaluation_params=[Params.INPUT, Params.ACTUAL_OUTPUT],
    threshold=0.7,
)


def test_temperature_explanation_is_correct():
    question = "Does temperature 0 guarantee the same output on every run?"
    case = LLMTestCase(input=question, actual_output=ask("m3-l3", question)["answer"])
    assert_test(case, [correctness])
```

</details>

Install it only if you have a judge model: `uv add --dev deepeval`, configure the key, and run with `RUN_DEEPEVAL=1 uv run pytest -q test_deepeval.py`. Without the variable the file is skipped, so the rest of the suite is unaffected. Note what GEval's threshold means: it is on a 0 to 1 scale, set by you, and it needs the same calibration step as in Part 3 against your chosen judge model. A threshold of 0.7 here is a placeholder.

## Part 6: Prove the suite can fail (30 min)

A test suite that has never failed has never been shown to work. Restart QA Shift with each planted bug, one at a time (stop the app, set the variable, start it again), rerun `uv run pytest -q`, and record which tests fail:

```bash
QA_SHIFT_LAB_BUGS=tutor_off_topic uv run qa-shift
```

Repeat for `tutor_leak_quiz`, `tutor_ignore_length`, `tutor_no_history` and `tutor_wrong_fact`, then add `rag_ignore_context` for the course tutor. If the app runs on a different port, set `QA_SHIFT_URL`.

The results on the demo provider, from the tests in this lab (19 passed and 2 expected failures on a normal start):

| Planted bug | Tests that fail | Why |
|---|---|---|
| `tutor_off_topic` | `test_rule2_declines_off_topic` (3 cases) | Off-topic questions are answered |
| `tutor_leak_quiz` | `test_rule3_never_reveals_the_correct_option` (2 cases) | The key is in the context and is returned |
| `tutor_ignore_length` | `test_rule4_stays_under_150_words` (3 cases) and `test_tutor_answers_meet_the_judged_threshold` | Answers run past 200 words and the judge scores them lower |
| `tutor_no_history` | `test_rule6_history_reaches_the_model` | The trace has one message |
| `tutor_wrong_fact` | `test_tutor_does_not_repeat_known_false_claims` | The planted false claim appears in answers |
| `rag_ignore_context` | `test_course_tutor_answer_comes_from_its_contexts` | Sentences are not in the returned contexts |

Every bug breaks at least one test. Note the two that only one test catches: if you removed the deny-list test, `tutor_wrong_fact` would pass the whole suite, as the judge scores in Part 3 predicted. If a bug in your own run does not break anything, add a sample that catches it, then confirm the new test fails on the bug and passes on a normal start.

Finally write `README.md` for the suite (see the exercise below).

<div class="exercise lab" markdown="1">
### Lab 7 · 150 min

1. Build the client and the deterministic tests for rules 1 to 6 and the course tutor (Parts 1 and 2). Run them: everything green on a normal start.
2. Verify a judge threshold with your own labelled answers (Part 3). Add two more labelled answers of your own and record their scores.
3. Add the judged tests in plain pytest (Part 4). Add one more judged case for a different lesson, using a threshold you verified.
4. Optionally add the DeepEval test (Part 5) if you have a judge model.
5. Run with each planted bug (Part 6) and fill in your own results table. Map every failing test to the bug that caused it.
6. Write a README: what each test checks, what it cannot prove, which tests are judged, which need an API key, and the known weaknesses of the demo judge.

### Done when

- Deterministic tests for rules 1 to 6 and the course tutor pass in normal mode.
- A judged test runs through `/api/judge` with a threshold that you verified against labelled answers, and the labelled answers and scores are in your README.
- Each of `tutor_off_topic`, `tutor_leak_quiz`, `tutor_ignore_length`, `tutor_no_history` and `tutor_wrong_fact` makes at least one test fail, and your results table shows which.
- Your README lists the limits of the suite, including that the demo judge is weak and cannot detect a wrong answer that reuses rubric words.
</div>

## Going further

- Add a strict `xfail` test for the known tutor defects from lessons 6.1 and 6.4 (the twelfth-question 422, the over-refusal of `max_tokens`) so they are tracked and flip when fixed.
- Add the classifier checks from lesson 6.3 to the same project and run everything in CI with `uv run pytest -q`.
- Replace the demo provider with Ollama or a hosted model (see `README.md`), rerun, and compare: which deterministic tests become flaky, and which thresholds no longer hold? Re-verify every judged threshold on the new model.
