<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- RAGAS scores a RAG system with metrics. This lab uses three: ID-based context precision and recall (deterministic, they compare lesson ids) and faithfulness (model-graded, judged by `llama3.2`).
- The target is `POST /api/course-tutor/ask` and the data is the 36-question golden set in `content/datasets/retrieval_golden.jsonl`. Two questions have no answer in the course and are left out of the retrieval means.
- ID-based precision counts unique lesson ids. Four chunks from one right lesson score precision 1.00 and hide that three slots were wasted.
- Retrieval metrics were identical when the tutor ignored its contexts, because retrieval was not the broken layer. Faithfulness fell, but by an amount that changed between runs, and a word-overlap oracle you write in this lab moved clearly.
- Report faithfulness with the number of samples, the judge and the version, never as a bare number.

**Do this now:** Run `uv run python -m tool_labs.ragas.smoke` and write down the mean precision and mean recall it prints.
</div>

RAGAS is the tool you use when your question is "how good is retrieval, and does the answer stick to what was retrieved". It is a library of metrics, not a test runner: you feed it samples and it returns numbers. In this lab you score the QA Shift course tutor, break its index and its prompt handling on purpose, and learn which metric notices which bug.

**By the end of this lab you can:**

- Explain what ID-based context precision and recall measure, with a worked example you can run.
- Run the lab on the golden set and read the per-sample recall misses.
- Show RAGAS catching a stale index through retrieval metrics, and show that the same metrics miss an ignored-context bug.
- Write a deterministic grounding check and compare it with the judged faithfulness score.
- Say why a faithfulness number needs the sample count, judge and version beside it.

**Time:** about 18 minutes of reading and 90 minutes of practice.

## 1. Why this matters: three illustrative incidents

These are composites.

**The index that lost two modules.** After a content migration, a help bot's search index silently lost two sections of its documentation. Answers about those sections became vague and sometimes wrong. The bot's tests asked ten questions and all ten were about the other sections. A golden set that covers every section, scored for recall, would have dropped the number in the first run. Recall tells you the right material was not fetched.

**The precision number that looked perfect.** A team reported context precision of 1.0. The retriever returned five chunks from one correct document for every question. The metric counted documents, so five chunks from one document scored the same as one. The context window was full of near-duplicates and the second relevant document never made it in. A recall number would have exposed it.

**The faithful answer that was wrong.** An answer scored 1.0 for faithfulness and was wrong for the user. It was a perfect restatement of an outdated paragraph that retrieval had fetched. Faithfulness measures whether the answer matches the contexts. It cannot tell whether the contexts were the right ones, which is what the other two metrics are for.

## 2. How RAGAS works inside

RAGAS 0.4.4 has many metrics. This lab uses three, and they come from two places. Retrieval and answer are scored at different layers, as in lesson 7.1.

| Metric | Kind | Inputs it reads | What it measures here |
|---|---|---|---|
| `IDBasedContextPrecision` | Deterministic | Retrieved lesson ids, reference lesson ids | The share of the unique retrieved ids that are in `relevant_lessons` |
| `IDBasedContextRecall` | Deterministic | The same two lists | The share of `relevant_lessons` that were retrieved |
| `Faithfulness` (from `ragas.metrics.collections`) | Model-graded | The answer, the retrieved context texts | The share of the answer's statements that the contexts support |

### The ID-based metrics, with a worked example

Each sample in the golden set has a question and a list of lesson ids that should be retrieved. The tutor returns the contexts it fetched, and each context has a `lesson_id`. We ran the metrics on three small cases, with a script you can run too (save it as `ids_toy.py` in the repository root, then delete it):

```python
import asyncio
import warnings

warnings.simplefilter("ignore")
from ragas import SingleTurnSample
from ragas.metrics import IDBasedContextPrecision, IDBasedContextRecall

CASES = {
    "four chunks, one right lesson": (["m5-l4", "m5-l4", "m5-l4", "m5-l4"], ["m5-l4", "m5-lab"]),
    "one right, one wrong":          (["m7-l2", "m7-l1", "m7-l2", "m7-l2"], ["m7-l2", "m7-lab"]),
    "all wrong":                     (["m0-l4", "m13-l5", "m13-lab", "m10-l4"], ["m3-l1"]),
}


async def main():
    for name, (got, wanted) in CASES.items():
        s = SingleTurnSample(user_input="q", response="a", retrieved_context_ids=got, reference_context_ids=wanted)
        p = await IDBasedContextPrecision().single_turn_ascore(s)
        r = await IDBasedContextRecall().single_turn_ascore(s)
        print(f"{name:<32} precision {p:.2f}  recall {r:.2f}")

asyncio.run(main())
```

```bash
uv run python -W ignore ids_toy.py
```

Measured:

```text
four chunks, one right lesson    precision 1.00  recall 0.50
one right, one wrong             precision 0.50  recall 0.50
all wrong                        precision 0.00  recall 0.00
```

Work through the first row. Four chunks were retrieved, all from `m5-l4`. The unique retrieved ids are `{m5-l4}`, and it is relevant, so precision is 1 of 1. The wanted ids are `m5-l4` and `m5-lab`, and only one was retrieved, so recall is 1 of 2. Precision is perfect while three of four slots were duplicates and the second needed lesson never appeared. The second row shows the same effect from the other side: the unique retrieved ids are `m7-l2` and `m7-l1`, one of which is wanted, so both numbers are 0.50.

This is a limit of the ID-based metric, not a bug in RAGAS. It counts unique ids. If you want slot-level precision (what share of the four chunks were relevant), you must compute it yourself, as you did in Lab 8.

### Faithfulness, and the judge

Faithfulness works in two steps. A judge model splits the answer into statements. Then it checks each statement against the contexts. The score is the share that the contexts support. The lab builds the judge with RAGAS's `llm_factory` around an OpenAI SDK client pointed at Ollama (`base_url=http://localhost:11434/v1`, placeholder key). It uses instructor's `JSON_SCHEMA` mode, which makes Ollama constrain the output to the required schema. In the default mode the 3B model returned the schema itself instead of an answer and RAGAS failed.

Faithfulness is skipped (not a number) for refused answers and for empty contexts. In the retrieval means, the two golden samples with no relevant lessons (`no-answer-*`) are also left out, since recall is undefined for them.

## 3. Mapping to what you already know

| In this lab | Hand-built in the course | Selenium, Java, Cucumber idea |
|---|---|---|
| Golden set of 36 questions | The retrieval golden set of Lab 8 | A regression test data table with expected results |
| ID-based recall | Recall@k of lesson 7.2 | Requirement coverage: how many required items the run touched |
| ID-based precision | Precision of lesson 7.2 (here per unique id) | The share of executed tests that were relevant |
| Faithfulness | Lesson 7.3 | A visual check on generated output, with a threshold |
| A bug app with `rag_stale_index` | Lab 8 part 3, "hunt the planted bugs" | Mutation testing |

RAGAS does not choose your golden set, your `k` or your thresholds. If you built Lab 8, you have already done what RAGAS's ID metrics do, with chunk-level detail.

## 4. Step by step

```bash
uv sync --extra tools
ollama pull llama3.2          # only for faithfulness
uv run qa-shift               # the app under test, port 8000, in another terminal
```

RAGAS usage analytics are switched off in the lab code (`RAGAS_DO_NOT_TRACK=true`). The lab has two entry points: a smoke script and `rag_eval.py` with options.

```bash
uv run python -m tool_labs.ragas.smoke
uv run python -m tool_labs.ragas.rag_eval --faithfulness 5          # faithfulness on 5 samples
uv run python -m tool_labs.ragas.rag_eval --faithfulness 0 -k 8     # retrieval only, 8 contexts
```

The options: `--limit N` uses the first N golden samples, `--faithfulness N` runs the judge on the first N samples (0 means no model calls) and `-k N` sets how many contexts the app retrieves per question (default 4). You may see deprecation warnings about the `ragas.metrics` import: the ID-based metrics come from RAGAS's older metric API, because the newer `ragas.metrics.collections` module has no ID-based metrics yet. The lab silences them in its own code, and `-W ignore` keeps the rest quiet.

Measured on the clean app with the demo provider (the retrieval part of the smoke script took 31 to 41 seconds, most of it the demo's simulated latency):

```text
RAGAS on /api/course-tutor/ask: 36 golden samples (31.2 s)
  mean IDBasedContextPrecision 0.498
  mean IDBasedContextRecall    0.779
  mean Faithfulness            0.818 (on 1 samples)
  (2 no-answer samples have no relevant lessons and are left out of the means)
  recall miss ...
PASS
```

Read the "recall miss" lines the script prints. Each shows what the sample wanted and what the tutor got, for example a question that wanted lesson `m0-l2` and got four lessons from other modules. Those lines are your bug list: each is a golden question the course search does not answer well. Do not tune retrieval for all of them at once. Group them first: paraphrased questions that miss the lesson, questions where two relevant lessons exist and only one is returned, and questions with no good lesson.

### Precision and recall move in opposite directions with k

The `-k` option changes how many contexts come back. Measured retrieval-only runs on the clean app:

| k | Mean precision | Mean recall |
|---|---|---|
| 2 | 0.588 | 0.721 |
| 4 (default) | 0.498 | 0.779 |
| 8 | 0.283 | 0.897 |

More contexts raise recall and lower precision, which is the trade-off you met in lesson 7.2. The right `k` is a decision about cost (more tokens in the prompt) and risk (more irrelevant text for the model to be distracted by), not a number the tool gives you.

## 5. In depth

| Item | What it does | What breaks if you ignore it |
|---|---|---|
| `retrieved_context_ids`, `reference_context_ids` | The two lists the ID metrics compare | Wrong id format (chunk id instead of lesson id) gives zero for everything |
| Unique ids | Precision and recall use unique ids | Duplicate chunks hide waste |
| `no-answer-*` samples | Left out of retrieval means | Including them would give an undefined recall |
| `--faithfulness N` | Judge only the first N samples | One sample is a reading, not a mean |
| `JSON_SCHEMA` mode | Makes Ollama return structured output | Without it the 3B model replied with the schema text |
| Refused or empty-context answers | Faithfulness is NaN | A refusal has no statements to check |

## 6. Lab bug exercise 1: the stale index

The bug `rag_stale_index` removes modules M3 and M4 from the course search index. Start your own copy on port 8001 and run only the retrieval metrics against it:

```bash
QA_SHIFT_LAB_BUGS=rag_stale_index QA_SHIFT_PORT=8001 QA_SHIFT_DB=/tmp/qs-8001.db uv run qa-shift
QA_SHIFT_URL=http://127.0.0.1:8001 uv run python -W ignore -m tool_labs.ragas.rag_eval --faithfulness 0
```

Measured:

| | Clean | `rag_stale_index` |
|---|---|---|
| Mean ID-based precision | 0.498 | 0.348 |
| Mean ID-based recall | 0.779 | 0.515 |

Both fall, and recall falls most. That is the expected signature of a missing slice of the index: the right lessons are not there to be retrieved. Check the recall misses to confirm: the samples whose wanted lessons are in `m3` or `m4` now point at other modules. In Lab 8 you named this bug from the index stats and per-area recall. RAGAS gives the same drop as one number, without the per-area view. Stop the copy of the app when you are done.

## 7. Lab bug exercise 2: the tutor that ignores its contexts

The bug `rag_ignore_context` makes the course tutor ignore the contexts retrieval gave it. The retrieval layer is unchanged. Start a copy on port 8001 with this bug and run the same two commands:

```bash
QA_SHIFT_LAB_BUGS=rag_ignore_context QA_SHIFT_PORT=8001 QA_SHIFT_DB=/tmp/qs-8001.db uv run qa-shift
QA_SHIFT_URL=http://127.0.0.1:8001 uv run python -W ignore -m tool_labs.ragas.rag_eval --faithfulness 5
```

Measured on five samples (clean app first, bug second):

| | Clean | `rag_ignore_context` |
|---|---|---|
| Mean ID-based precision | 0.498 | 0.498 |
| Mean ID-based recall | 0.779 | 0.779 |
| Mean faithfulness (5 samples) | 0.8 | 0.584 |

Read the table in two steps. Retrieval did not change at all. It should not, because the bug is downstream of retrieval, and the lab's ID metrics read the contexts the app returned. So those metrics correctly say retrieval is fine, and they are blind to this bug. Faithfulness is the metric that should fall, and it did: by about 0.22, from 0.8 to 0.584, on five samples. An earlier run of the same bug, before new lessons were added to the course, gave 0.8 to 0.713, a drop of about 0.09. The same judge scored the first golden sample 1.0 in one run and 0.818 in another, and the Q3 report recorded 0.688. A drop that changes size by more than a factor of two between runs, from a judge that moves that much on a clean app, is not something to gate a release on.

### Write the oracle yourself

The demo tutor builds its answers from the retrieved text. So a simple, deterministic measure of grounding is the share of the answer's longer words that also appear in the retrieved contexts. Save this as `grounded_share.py` in the repository root:

```python
"""Deterministic faithfulness proxy: share of the answer's content words found in the retrieved contexts."""
import re

from tool_labs._common import load_jsonl, post

WORD = re.compile(r"[a-z0-9]{4,}")


def grounded_share(answer: str, contexts: list[dict]) -> float:
    pool = set(WORD.findall(" ".join(c["text"] for c in contexts).lower()))
    words = WORD.findall(answer.lower())
    return sum(w in pool for w in words) / len(words) if words else float("nan")


rows = [r for r in load_jsonl("retrieval_golden.jsonl") if r["relevant_lessons"]][:12]
shares = []
for r in rows:
    reply = post("/api/course-tutor/ask", {"question": r["query"]}, learner="oracle")
    shares.append(grounded_share(reply["answer"], reply["contexts"]))
print(f"grounded share over {len(shares)} questions: mean {sum(shares) / len(shares):.2f}, min {min(shares):.2f}")
```

```bash
uv run python -W ignore grounded_share.py                                   # clean app on port 8000
QA_SHIFT_URL=http://127.0.0.1:8001 uv run python -W ignore grounded_share.py   # bug copy
```

Measured over the first 12 answerable golden questions:

```text
clean:                grounded share over 12 questions: mean 0.93, min 0.86
rag_ignore_context:   grounded share over 12 questions: mean 0.62, min 0.23
```

The proxy separates the two apps by a wide margin on 12 questions, where the noisy faithfulness score was a weaker signal on 5. It also costs no model time. It is crude: a model that copies the contexts to produce a wrong answer, or one that paraphrases well, would fool it. It works here because the demo tutor copies sentences. With a real model, such a proxy would be a first filter, not a verdict. The point of the exercise is not that the home-made check beats RAGAS. It is that you can tell which instrument noticed a bug only because you planted the bug. Delete `grounded_share.py` and stop the copy of the app.

## 8. Caveats and limitations

- **ID-based precision hides duplicates.** It counts unique ids, so four chunks from one relevant lesson score 1.00.
- **Faithfulness from a 3B judge is noisy.** The demo tutor copies sentences from the contexts, yet one run scored a sample 0.69 because the judge split the answer into statements it then could not match (Q3 report). Run several samples and read the statements.
- **Faithfulness takes time.** Our five-sample run took about 90 seconds; the Q3 report saw 10 to 35 seconds per sample.
- **The retrieval metrics use an older API.** `IDBasedContextPrecision` and `IDBasedContextRecall` come from `ragas.metrics`, which prints deprecation warnings in 0.4.4.
- **The golden set is yours.** 36 questions, two with no answer. The tool does not tell you whether that is enough, or whether the relevant lessons are right.
- **The index changes when the course changes.** The numbers in this lab came from the course as it was when this lesson was written. Adding lessons changes the index and can move every number by a little. Compare runs only against a baseline from the same index.
- **Version.** RAGAS 0.4.4. Check the documentation before you copy any call into a project.

## 9. Misconception deep-dive: "RAGAS tells me whether my RAG is good"

RAGAS computes metrics. Whether the numbers mean "good" depends on a golden set that reflects real questions, relevance labels that are right, and a judge you have calibrated. In this lab the retrieval numbers are fully deterministic and only as good as the 36 questions. The faithfulness number is a judge's reading of a decomposition into statements.

The bug exercises show the real value. A metric is useful when it moves for the defect it is meant to detect and stays still for the ones it is not. Recall moved for a stale index and did not move for an ignored context. Faithfulness did move for the second, but its effect size changed between runs. When you adopt a tool, build the table of bugs and metrics yourself, as in this lab, and keep it with the numbers.

## 10. Common misconceptions

| Belief | What is true |
|---|---|
| Precision 1.0 means retrieval is perfect. | The ID-based version counts unique ids; it can be 1.00 with recall 0.50. |
| Faithfulness measures whether the answer is correct. | It measures whether the contexts support the answer. |
| If retrieval metrics are unchanged the RAG is unchanged. | They were unchanged when the tutor ignored its contexts. |
| One faithfulness number is enough. | It was 1.0 on one sample, 0.8 on five. Report the sample count. |
| RAGAS needs an OpenAI key. | The lab uses Ollama through an OpenAI-compatible endpoint. |
| A higher k is always better. | Recall rises and precision falls as k grows. |

## 11. Interview questions

<details markdown="1">
<summary>1. Explain context precision and context recall to a developer.</summary>

Recall asks whether the retriever fetched the passages that were needed. Precision asks how much of what it fetched was needed. Raising k tends to raise recall and lower precision. I report both and I say whether they count chunks or unique documents.
</details>

<details markdown="1">
<summary>2. Why can precision be 1.00 and still be bad?</summary>

If the metric counts unique ids, five chunks from one right document score 1.00 while the other four slots are wasted and a second needed document is missing. The recall of 0.50 in our worked example shows it.
</details>

<details markdown="1">
<summary>3. Which metric would catch a tutor that ignores its retrieved contexts?</summary>

Faithfulness, in principle, because the answer would not be supported by the contexts. In our lab the 3B judge's score fell by 0.22 in one run and 0.09 in another, while a simple word-overlap check dropped from 0.93 to 0.62. I would calibrate the judge or use the overlap proxy as a first filter, and not use retrieval metrics, which cannot see it.
</details>

<details markdown="1">
<summary>4. A faithfulness score went from 0.8 to 0.7 after a prompt change. Do you block the release?</summary>

Not on that alone. I check the sample count and the judge, rerun to see the spread, and look at the statements the judge marked unsupported. If the drop is within the rerun spread, it is noise. I would need a deterministic signal or a human check on the affected answers.
</details>

<details markdown="1">
<summary>5. What do you record with a RAGAS result?</summary>

The RAGAS version, the judge model, the dataset version, the number of samples, `k`, and the version of the index or corpus. Without the last one, a change in content looks like a change in quality.
</details>

## 12. Practice in three tiers

### Core (about 20 minutes)

1. Run `ids_toy.py` and explain each row in one sentence.
2. Run the smoke script on the clean app and record mean precision and recall.
3. Pick two recall misses from the output and say what lesson was wanted and what came back.

<details markdown="1">
<summary>Show answers</summary>

Row 1: precision 1.00 because the only unique retrieved id is relevant, recall 0.50 because one of two wanted ids is missing. Row 2: 0.50 and 0.50. Row 3: 0 and 0. For step 2 your numbers should match the table in section 4 if your course has the same lessons. For step 3 the answers depend on your run.
</details>

### Applied (about 40 minutes)

1. Run retrieval only at `-k 2`, `-k 4` and `-k 8` and fill in a table.
2. Run the stale-index bug and compare the means.
3. Run the ignored-context bug with `--faithfulness 5` and with `grounded_share.py`. Write two sentences on which instrument noticed it.

<details markdown="1">
<summary>Show answers</summary>

Recall rises and precision falls with k. The stale index lowers both means (see the table in section 6). For the ignored-context bug the ID metrics do not change, faithfulness falls by an amount that varies between runs (0.22 in our latest run), and the grounding proxy drops sharply (0.93 to 0.62).
</details>

### Stretch (about 30 minutes)

Extend `grounded_share.py` into a pytest test with a threshold taken from your clean baseline (for example, fail below the baseline minus a margin you can justify). Run it on the clean app and on both bug apps. Say which bug it catches, which it does not, and why.

## 13. Key takeaways

- RAGAS gives metrics, not a verdict. The golden set, `k` and thresholds are yours.
- ID-based precision counts unique ids. Pair it with recall, and with chunk-level checks if duplicates matter.
- Recall moved for a stale index and not for an ignored context. Faithfulness did fall for the second, by an amount that changed between runs.
- A deterministic proxy you write can out-detect a judged metric on a bug you planted.
- Record the sample count, judge, version, `k` and index with every number.

Further reading: the RAGAS documentation for the version you install.

<div class="exercise lab" markdown="1">
### Lab T3 · 90 min
Score the course tutor with RAGAS and show which metric notices which planted bug.

**Done when:**

- You ran `ids_toy.py` and can explain the three rows.
- You have clean-app means for precision and recall at `k` 2, 4 and 8.
- You have the stale-index run and can say how both means moved.
- You have the ignored-context run showing that retrieval metrics did not change, plus the faithfulness and grounding-proxy numbers for both apps.
- You deleted `ids_toy.py` and `grounded_share.py` and stopped the bug copy.
</div>
