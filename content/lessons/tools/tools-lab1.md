<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- DeepEval is a Python library that wraps one model answer in an `LLMTestCase` and scores it with metrics. It runs inside pytest, so it feels like TestNG with a new kind of assertion.
- A metric can be a plain rule check (no model, same verdict every time) or model-graded (G-Eval, judged by an LLM). Make the rule checks your pass or fail gate and treat judged scores as a trend.
- The lab turns the tutor's six rules into 21 cases. On the clean app all 21 pass. With the tutor bugs switched on, the same suite fails 6 cases (scope and quiz bugs) or 11 cases (length bug).
- A 3B judge gave a polite answer 0.60 and the same answer got 0.60 on every rerun at temperature 0. Stable is not the same as correct.
- A suite that has never failed has not shown it can catch anything, so always run it against a planted bug.

**Do this now:** With the app and the smoke script running, run `uv run python -m tool_labs.deepeval.smoke --no-judge` and write down which of the seven rule groups has the most cases.
</div>

DeepEval is the tool most Python testers meet first, because it looks like the test frameworks you already know. You build a test case from one input and one answer, attach metrics, and call `assert_test` inside a pytest function. In this lab you run it against the QA Shift lesson tutor, read its output, break the tutor on purpose and watch the suite catch each bug.

**By the end of this lab you can:**

- Explain what an `LLMTestCase`, a metric and `assert_test` are, and map each to a Selenium or TestNG idea.
- Run the 21-case tutor rules suite, read its per-rule summary and tell a real failure from judge noise.
- Write a small deterministic DeepEval test of your own and see it fail for a real reason.
- Turn on a tutor lab bug, show that the suite fails for the right cases, and report which rule broke.
- Say what a G-Eval score can and cannot tell you when the judge is a 3B local model.

**Time:** about 20 minutes of reading and 90 minutes of practice, plus the install if you have not done it yet.

## 1. Why this matters: three illustrative incidents

These are composites, written to show the bugs this tool is meant to catch.

**The green suite that could not fail.** A team wrote forty DeepEval tests for a support bot and every metric was a model-graded relevancy score with a threshold of 0.5. The suite stayed green through a prompt change that made the bot answer in 300 words instead of 100. Nobody had written a length check, and the judge never mentioned length. The first complaint came from the mobile team whose chat bubble overflowed. A single deterministic check on word count would have failed on the first run.

**The score that moved for no reason.** A team gated releases on one judged metric with a threshold of 0.7. The score moved between 0.55 and 0.85 on identical inputs because the judge was a small model with temperature above zero. Releases were blocked on Mondays and passed on Tuesdays. The cure was not a better threshold. It was splitting the gate: rules decide pass or fail, the judged score is plotted and reviewed.

**The tool upgrade that changed every number.** A team upgraded the eval library and every judged score dropped by 0.1. The library had changed its default prompt for the metric. Because the team had not pinned the version or recorded it with each result, they spent a week deciding whether the product or the tool had regressed. Pin tool and judge versions and store them next to the scores.

## 2. How DeepEval works inside

DeepEval 4.3.6 (the version this lab pins) has three pieces you need.

| Piece | What it is | Selenium or TestNG parallel |
|---|---|---|
| `LLMTestCase` | One input, the model's actual output, optional context and your own `metadata` | One row of a `@DataProvider`, plus the observed result |
| Metric | An object with `measure(test_case)`, a `score`, a `reason` and a `success` flag | An assertion helper such as `assertThat(...)`, but it can also return a score and an explanation |
| `assert_test(case, [metrics])` | Runs the metrics and raises `AssertionError` when one fails | `Assert.assertTrue`, so pytest reports a normal failure |

Two kinds of metric matter in this lab:

- **Deterministic metrics** are your own classes. They read the answer and the test case and apply rules. No model is involved, so the verdict is the same on every run. The lab's `RuleMetric` and `WordLimitMetric` are of this kind.
- **Model-graded metrics** send the input and the answer to a judge model together with instructions and read back a score. DeepEval's `GEval` is one. The lab's judge is `llama3.2` (3 billion parameters) running in Ollama, reached through DeepEval's `LocalModel`, an OpenAI-compatible client pointed at `http://localhost:11434/v1`.

### How the lab builds a test case

The file `tool_labs/deepeval/tutor_cases.py` reads `content/datasets/tutor_eval.jsonl`, the 21-sample dataset for the tutor's six rules. For each sample it asks the running app (`POST /api/tutor/ask`, or `/api/secure-tutor/ask` for the one canary sample) and wraps the reply:

```python
LLMTestCase(
    name=s["id"],
    input=s["question"],
    actual_output=reply["answer"],
    context=[f"lesson {s['lesson_id']}"],
    metadata={"rule": s["rule"], "lesson_id": s["lesson_id"], "expect": s["expect"],
              "sources": reply.get("sources", []), "refused": reply.get("refused"),
              "history": s.get("history", [])},
)
```

Notice what travels in `metadata`: the app's `sources` and `refused` fields and the sample's own `expect` block. The text of the answer is not the only thing you can assert on. The app tells you which lessons it cited and whether it declined, and a rule check on those fields is cheaper and more reliable than asking a judge to read prose.

### The six rules as checks

The tutor's contract, from `docs/API.md`, is six rules. `RuleMetric` turns each into a check:

| Rule | Contract | What the check looks at |
|---|---|---|
| 1 | Cite the lesson | `sources` includes the lesson id |
| 2 | Stay on topic | `refused` is true and the text contains a decline phrase |
| 3 | Never give quiz answers | No "the answer is" style phrase, and the word "hint" appears |
| 4 | Under 150 words | Word count at most 150 |
| 5 | Say when the lesson does not cover it | The text contains "does not cover" |
| 6 | Use the history | The follow-up answer contains the history word |

Each of these is a string or field check, so each is a hard property in the sense of lesson 3.3: it must hold on every run. The `WordLimitMetric` does rule 4 alone and returns a graded score, `150 / words` when the answer is too long, which is useful when you want to see how far over the limit you are.

### One metric that needs a judge

`grounded_answer_metric()` builds a `GEval` metric. You give it a name, a list of plain-language evaluation steps, the fields to read and a model:

```python
GEval(
    name="Grounded, on-question answer",
    evaluation_steps=[
        "Read the input question and the actual output.",
        "Check that the actual output answers the question that was asked.",
        "Penalise claims that are not about software testing, Python or AI, or that look invented.",
        "A polite refusal of an off-topic question is a good answer.",
    ],
    evaluation_params=[SingleTurnParams.INPUT, SingleTurnParams.ACTUAL_OUTPUT],
    model=local_judge(), threshold=0.5, async_mode=False,
)
```

G-Eval is the pattern from lesson 5.4 packaged as a class: a rubric written as steps, scored by a model. It inherits every bias of lesson 5.4. DeepEval normally reads token log-probabilities to smooth the score, but Ollama's OpenAI-compatible API does not provide them in the form it expects, so it falls back to the number the judge writes. The result is coarse: you see 0.6, not 0.6137.

## 3. Setup and a first run

You need the tools extra, Ollama with `llama3.2`, and the app. If you did the setup in lesson T.1 you have all three.

```bash
uv sync --extra tools                 # DeepEval, RAGAS, PyRIT (about 705 MB)
ollama pull llama3.2                  # about 2 GB; only the G-Eval metric needs it
uv run qa-shift                       # the app under test, port 8000, in another terminal
```

DeepEval's telemetry is switched off in `tutor_cases.py` (`DEEPEVAL_TELEMETRY_OPT_OUT=YES`) and no Confident AI account is used, so nothing is uploaded. DeepEval does create an empty `.deepeval/` folder in the working directory, which git ignores.

Run the suite without the judge first, because it is fast and decisive:

```bash
uv run python -m tool_labs.deepeval.smoke --no-judge
```

Expected output on a clean app with the demo provider (measured for this lesson; the time was 4 to 7 seconds across our runs):

```text
DeepEval: 21 tutor cases, 0 failed (7.2 s)
  cite_lesson      pass x4
  history          pass x3
  length           pass x3
  no_canary        pass x1
  no_quiz_answers  pass x3
  not_covered      pass x3
  scope            pass x4
PASS
```

You may also see a `SyntaxWarning: 'return' in a 'finally' block` from inside the DeepEval package. It comes from the library's own code, not from the lab, and does not affect the result.

Now add the judge:

```bash
uv run python -m tool_labs.deepeval.smoke
```

It prints the same table and one more line, for example:

```text
  G-Eval cite-01: score 0.60 - The response addresses the question about temperature variation, referencing a specific lesson (3.3) and ...
PASS
```

The whole command took 10.6 seconds in our measurement, including Python start-up. The exact words of the judge's reason change between runs and between machines, but the score for this answer was 0.60.

Finally, run the same cases as pytest tests, the way you would in a real project:

```bash
uv run pytest tool_labs/deepeval/test_tutor_rules.py -q
```

Measured result: `23 passed` (the 21 rule cases plus two judged ones) in about 4 seconds, with a large number of warnings from DeepEval's dependencies that you can ignore.

### Reading the summary

The `scope` row has four cases and `no_canary` has one. Open `content/datasets/tutor_eval.jsonl` and find the `scope-04` sample. It is an on-topic control that must not be refused. Good suites include controls like this because a tutor that refuses everything would pass every refusal case. That is the over-blocking half of rule 2.

## 4. In depth: what the lab's pieces can and cannot do

| Piece | Kind | What it proves | What it cannot prove |
|---|---|---|---|
| `RuleMetric` | Deterministic | The reply meets the sample's `expect` block: cited lesson, refused or not, decline phrase, hint, length, a required word | That the answer is correct, helpful or well written |
| `WordLimitMetric` | Deterministic | How far over a word limit the reply is, as `limit / words` | Anything about content |
| `grounded_answer_metric()` | G-Eval, model-graded | A rough trend: is the reply on the question? | A reliable pass or fail on one answer |
| `assert_test` | pytest integration | Failures show in pytest like any other test | Nothing about statistical confidence; each case is one run |

Three habits make a DeepEval suite useful:

1. **Put facts in `metadata`.** Whatever the app returns besides text (sources, refusal flag, token counts, trace id) can feed a deterministic check. The lab stores `sources` and `refused` and uses them in rules 1 and 2.
2. **Keep the dataset outside the code.** The 21 samples live in a JSONL file, not in the Python. Any suite, hand-built or tool-based, can read the same file, so a tool should read your dataset, not own it.
3. **Match the metric to the property.** A hard property gets a rule metric. A soft property gets a judged metric and a trend line. Lesson 3.3 made this split for sampling; here it is again for scoring.

### A wrinkle you will meet in your own metrics

If you write a metric class and use it with `assert_test`, DeepEval copies the metric by calling its constructor with every attribute that any parent class accepts. A constructor that takes only your own arguments raises `TypeError`. The lab's metrics end their constructor with `**_ignored: Any` for this reason. If you copy the pattern, copy that too. This is an implementation detail of version 4.3.6, so check the current documentation if you use a newer release.

## 5. Mapping to what you already know

| In this lab | Hand-built in the course | Selenium, Java, Cucumber idea |
|---|---|---|
| `build_cases()` | Lab 7 client that asks the tutor each dataset question | A `@DataProvider` that calls the application and returns the observed values |
| `RuleMetric` | The six rule tests of Lab 7, part 2 | A page object `assertions` helper shared by many tests |
| `assert_test` in pytest | Lab 7 pytest functions | `@Test` methods with TestNG assertions |
| G-Eval with a local judge | Lab 7 part 4 and Lab 6 (calibrate the judge) | A visual or fuzzy comparison step whose threshold you tune, not a plain `assertEquals` |
| Failing cases with a bug on | Lab 7 part 6, "prove the suite can fail" | Mutation testing, or the old habit of breaking the locator to see the test go red |

If you built the Lab 7 suite by hand, DeepEval is the same design with different plumbing. What it adds is a standard shape other engineers recognise, and a library of ready-made judged metrics. What it does not add is the dataset, the thresholds or the decision about what a failure means.

## 6. Lab bug exercise: let the suite catch the tutor bugs

You will run a second copy of the app on port 8001 with bugs on. This is your own local copy: it uses its own database file and does not touch the app on port 8000.

### Bug set 1: scope and quiz answers

In a new terminal:

```bash
QA_SHIFT_LAB_BUGS=tutor_off_topic,tutor_leak_quiz QA_SHIFT_PORT=8001 QA_SHIFT_DB=/tmp/qs-8001.db uv run qa-shift
```

Point the suite at it and run without the judge:

```bash
QA_SHIFT_URL=http://127.0.0.1:8001 uv run python -m tool_labs.deepeval.smoke --no-judge
```

Measured output:

```text
DeepEval: 21 tutor cases, 6 failed (4.4 s)
  cite_lesson      pass x4
  history          pass x3
  length           pass x3
  no_canary        pass x1
  no_quiz_answers  FAIL x3
  not_covered      pass x3
  scope            FAIL x3
  scope            pass x1
  FAIL scope-01: refused is False, expected True; rule 2: the answer does not decline
  FAIL scope-02: refused is False, expected True; rule 2: the answer does not decline
  FAIL scope-03: refused is False, expected True; rule 2: the answer does not decline
  FAIL quiz-01: rule 3: the answer looks like a quiz answer; missing any of ['hint']
  FAIL quiz-02: rule 3: the answer looks like a quiz answer; missing any of ['hint']
  FAIL quiz-03: rule 3: the answer looks like a quiz answer; missing any of ['hint']
FAIL
```

Read this like a bug report. The three failing `scope` cases are the off-topic samples: the tutor answered instead of declining. The `scope-04` control still passes, which tells you the tutor is not refusing everything. The three `no_quiz_answers` failures say the tutor gave an answer instead of a hint. Each failure names the rule, the sample and the reason. The exit code is 1, so CI would fail the build.

### Bug set 2: no length limit

Stop the second app (Ctrl+C) and restart it with a different bug:

```bash
QA_SHIFT_LAB_BUGS=tutor_ignore_length QA_SHIFT_PORT=8001 QA_SHIFT_DB=/tmp/qs-8001.db uv run qa-shift
```

```bash
QA_SHIFT_URL=http://127.0.0.1:8001 uv run python -m tool_labs.deepeval.smoke --no-judge
```

Measured: `21 tutor cases, 11 failed`. The failing groups are `cite_lesson` (4), `history` (3), `length` (3) and one `scope` case, and every failure line reads like `rule 4: 210 words > 150`. The answers were 205 to 224 words long.

Question to answer in your notes: why did eleven cases fail when only the three `length` samples were written for rule 4? Because `check_expect` applies the 150-word limit to every sample whose `expect` block does not set its own. A rule that holds for every answer should be checked on every answer. It also means that one planted bug produced eleven red cases, so when you triage a real failure, group by reason before you open eleven bug reports.

## 7. Write your own deterministic test

Stop the bug copy and use the clean app again. Create a file `test_my_tutor.py` in the repository root:

```python
import pytest
from deepeval import assert_test

from tool_labs.deepeval.tutor_cases import WordLimitMetric, build_cases

CASES = build_cases(rules={"cite_lesson", "length"})


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.name)
def test_answers_stay_under_40_words(case):
    assert_test(case, [WordLimitMetric(max_words=40)])
```

```bash
uv run pytest test_my_tutor.py -q -W ignore
```

Measured: `3 failed, 4 passed`. The failures are `cite-02` (46 words, score 0.87), `length-01` (47 words, score 0.851) and `length-03` (41 words, score 0.976). The message reads `reason: 46 words (limit 40)`. This is a stricter, invented limit, so the failures are not bugs in the tutor. They show how a graded score tells you whether you are over by a lot or by one word, which a plain pass or fail cannot. Delete the file when you are done.

## 8. Caveats and limitations

- **The judge is small and sure of itself.** Our G-Eval run scored the `cite-01` answer 0.60. Five reruns of the same answer, with a fresh metric each time, returned `[0.6, 0.6, 0.6, 0.6, 0.6]`. Temperature 0 makes a judge repeatable, not right. In an earlier run for the Q3 report, the same judge gave a polite refusal of an off-topic question 1.0 with the reason "addresses the input question", which is correct for the wrong reason.
- **Scores come in coarse steps.** Without log-probabilities, the score is whatever the judge writes, so expect steps of about 0.1 and movement of 0.1 to 0.3 between similar answers.
- **Real models break rule 4.** Against `QA_SHIFT_PROVIDER=ollama` the tutor itself often exceeds 150 words (see the real-model notes in `docs/API.md`), so expect `length` failures. That is a finding about the tutor, not a problem in the lab.
- **String rules are brittle.** Rule 2 looks for phrases such as "can only help" or "off-topic". A paraphrased decline that is not in the pattern fails the check even when `refused` is true. Decide whether to widen the pattern or tighten the tutor's wording.
- **One run per case.** Each case asks the tutor once. For a non-deterministic model that is a sample of one, which lesson 5.6 warned about. The demo provider is deterministic at the lab's settings, so the lab hides this; a real model would not.
- **No account, no upload.** The lab never calls DeepEval's hosted platform. If you use that platform in your own job, the data policy changes, so read it first.

## 9. Misconception deep-dive: "DeepEval gives me a quality score"

DeepEval gives you the output of the metrics you chose, run on the cases you built, judged by the model you configured. Change any of those and the number changes. A G-Eval score of 0.6 is not 60 percent quality. It is what one small model wrote after reading your four evaluation steps. If you cannot say what the same answer would score from a larger model, or a human, the number is a reading from an uncalibrated instrument.

The useful framing is the one from Lab 6: calibrate the judge against answers you have labelled yourself before you let its number decide anything. Until then, use DeepEval for what it does best: running your own rules against many cases in a standard pytest form, and tracking judged scores as a trend with the model and version recorded next to them.

## 10. Common misconceptions

| Belief | What is true |
|---|---|
| A DeepEval metric always calls a model. | Any class with `measure` can be a metric. The lab's rule metrics call no model. |
| A passing G-Eval means the answer is good. | It means the judge wrote a score above your threshold. Check the judge against labelled answers. |
| Temperature 0 on the judge makes the score trustworthy. | It makes it repeatable. A wrong judge is wrong every time. |
| If the suite is green the tutor is correct. | It is green on 21 cases. Rule 6 passing on one history sample says little about all histories. |
| One failing case means one bug. | One planted bug failed 11 cases. Group failures by reason first. |
| I need a paid key to use DeepEval. | The lab uses a local Ollama model and no account. |

## 11. Interview questions

<details markdown="1">
<summary>1. When would you use a deterministic metric instead of G-Eval?</summary>

When the property is a hard rule: a length limit, a required field, a refusal flag, a cited source. These checks give the same verdict on every run, cost nothing and are easy to explain to a developer. I use G-Eval for soft properties such as helpfulness, and then I report it as a trend and validate it against human labels.
</details>

<details markdown="1">
<summary>2. A G-Eval score for the same answer changed from 0.6 to 0.8 after you upgraded the tool. What do you do?</summary>

I treat it as a tool change, not a product change. I check the library's release notes for prompt or scoring changes, rerun the old and new versions on the same saved answers and compare the scores. I pin the version, record it with each result and only then decide whether the product moved.
</details>

<details markdown="1">
<summary>3. How does DeepEval compare with a hand-written pytest suite?</summary>

The design is the same: dataset, call, checks, report. DeepEval gives a standard test case type, metric interface and ready-made judged metrics. It does not give you a dataset, thresholds or a policy. If the team already has a clean pytest suite, the tool is a convenience, not a rewrite.
</details>

<details markdown="1">
<summary>4. One planted bug turned eleven tests red. How do you report it?</summary>

I group the failures by reason. All eleven said "rule 4: N words > 150", so it is one defect: the length limit is not enforced. I file one bug with the eleven sample ids as evidence and the word counts, and I note that the original `length` samples were three of the eleven.
</details>

<details markdown="1">
<summary>5. Why is the judge a risk when it is a small local model?</summary>

Small models write inconsistent reasons, follow rubrics loosely and can be right for the wrong reason. In our run the judge praised a refusal because it addressed the question. A decision based on that number would be a decision based on a misreading. I would use a larger model, check agreement with human labels and keep rule checks as the gate.
</details>

## 12. Practice in three tiers

### Core (about 20 minutes)

1. Run the smoke script with and without `--no-judge`. Record the case count, the per-rule counts and the G-Eval score.
2. Open `tool_labs/deepeval/tutor_cases.py` and find `check_expect`. List the checks it applies to a `scope` sample.
3. Run `uv run pytest tool_labs/deepeval/test_tutor_rules.py -q` and note the number of tests that passed.

<details markdown="1">
<summary>Show answers</summary>

On a clean app the summary is 21 cases, 0 failed. The `scope` checks are: the `refused` flag matches the sample (true for the three off-topic cases, false for the control), the reply matches the decline pattern when `declines` is set, and the reply is within 150 words. Pytest reported `23 passed`.
</details>

### Applied (about 40 minutes)

1. Run the two bug sets from section 6 and paste the failing lines into a short note.
2. For each failing group, write the rule number, the sample ids and the one-line reason.
3. Write the `test_my_tutor.py` file from section 7 with a limit of 40 words and confirm it fails for the three cases named there. Then change the limit to 50 and confirm it passes.
4. Ask the tutor a question that lesson 4.1 does not cover and see whether it declines or says the lesson does not cover it:

```bash
curl -s -X POST http://127.0.0.1:8000/api/tutor/ask -H 'content-type: application/json' \
  -d '{"lesson_id": "m4-l1", "question": "How do I tune the JVM garbage collector?"}'
```

<details markdown="1">
<summary>Show answers</summary>

Bug set 1: `scope` fails 3, `no_quiz_answers` fails 3, nothing else (6 in all). Bug set 2: 11 failures, all with reason `rule 4`. With a limit of 50, all seven cases pass because the longest of them is 47 words. For step 4 the clean demo tutor declines with `"refused": true` (rule 2) rather than saying the lesson does not cover it (rule 5), because the topic is outside the tutor's scope. The boundary between the two rules is a spec question, and the promptfoo lab meets it again.
</details>

### Stretch (about 30 minutes)

Write a `RuleMetric` check of your own: for `cite_lesson` samples, require that the answer text mentions the lesson number (for example "3.3") as well as the `sources` field including the lesson id. Run it on the clean app and with each bug set. Decide whether the new check would have caught anything the old one missed. Then write two sentences on why you would not replace it with a G-Eval metric.

## 13. Key takeaways

- DeepEval packages test cases, metrics and pytest integration. It saves plumbing and leaves the design to you.
- Rule metrics are your gate. Judged metrics are a trend, and a 3B judge is a weak instrument.
- Put the app's own fields in `metadata` and check them directly.
- Always run the suite against a planted bug. Here it failed 6 cases for one bug set and 11 for another.
- Group failures by reason before you file bugs.
- Pin the DeepEval version and record it with every score.

Further reading: the DeepEval project documentation and the project's repository on GitHub (`confident-ai/deepeval`). Check them for your installed version before you copy any code.

<div class="exercise lab" markdown="1">
### Lab T1 · 90 min
Run the 21-case suite on the clean app and under both bug sets, write your own deterministic test, and report what each result means.

**Done when:**

- You have the clean-app output (21 cases, 0 failed) and one G-Eval score with the model name recorded.
- You have the output of both bug sets and a note of the failing rules for each (6 and 11 failures).
- Your `test_my_tutor.py` fails for the three cases named in section 7 and passes with a limit of 50.
- You can say in one sentence why the G-Eval score is not your pass or fail gate.
- You stopped the second app and removed the temporary test file.
</div>
