<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Record each agent run's stop reason, steps, writes, calls and tokens, so that runs can be compared.
- Open the trace behind a step and read what the model saw when it decided. Do this before you read any code.
- Map each trajectory onto observe, decide, act and the stop condition.
- Compare runs by goal, step budget and prompt, and say what changed and why.
- Explain each planted bug from its trace alone, then propose the test that would have caught it.

**Do this now:** Start QA Shift with `uv run qa-shift` and check `GET /api/health`. Note the provider, and confirm that `lab_bugs` is empty. Then run one goal on `/agent` and write down its stop reason and its number of steps.
</div>

In this lab you take the QA Shift study agent apart. You run goals on `/api/agent/run` and on the `/agent` page, read each trajectory and the model-call traces behind it, and map every step to the loop from lesson 8.1. You compare runs, then restart the app with two planted bugs, `agent_wrong_tool` and `agent_loop`, and explain every change from the trace alone, before you look at any code or any answer.

By the end of this lab you can:

- Run an agent goal and record its stop reason, steps, writes, calls and tokens
- Open the trace behind any step and say what the model saw when it decided
- Map a trajectory onto observe, decide, act and the stop condition
- Compare runs by goal, by step budget and by prompt, and say what changed and why
- Explain a planted bug from the trace and propose the test that would have caught it

**Time:** about 150 minutes: 15 setup, 35 baseline runs, 30 trace reading, 25 comparing runs, 35 planted bugs, 10 write-up.

## Before you start (15 min)

- QA Shift running locally: `uv run qa-shift`, then check `GET http://127.0.0.1:8000/api/health`. Note `provider` (default `demo`) and that `lab_bugs` is empty.
- A Python project with `httpx` and `pytest`. Your Lab 1B or Lab 2 project works. Create a folder `agent_lab/`.
- Save this script as `agent_lab/trace_run.py`. It runs one goal and prints a trajectory and one line per model call.

```python
"""Run one goal on the QA Shift study agent and print a readable trajectory."""
import sys

import httpx

BASE = "http://127.0.0.1:8000"
LEARNER = "lab9-me"        # keep one id for the lab so you can clean up once
HEADERS = {"X-Learner-Id": LEARNER}


def run_goal(goal: str, max_steps: int = 6) -> dict:
    r = httpx.post(f"{BASE}/api/agent/run", headers=HEADERS, timeout=60,
                   json={"goal": goal, "max_steps": max_steps})
    r.raise_for_status()
    return r.json()


def show(run: dict) -> None:
    meta = run["meta"]
    print(f"GOAL: {run['goal']}")
    print(f"stop={run['stop_reason']}  calls={len(meta['trace_ids'])}  steps={len(run['steps'])}  "
          f"tokens={meta['total_tokens']}  prompt={meta['prompt_version']}  temp={meta['temperature']}")
    for s in run["steps"]:
        outcome = f"ERROR {s['error']}" if s["error"] else str(s["result"])[:70]
        print(f"  step {s['step']}: {s['tool']}({s['args']}) -> {outcome}  [trace {s['trace_id']}]")
    print(f"  writes: {len(run['state_changes'])}")
    print(f"  answer: {run['final_answer']}")


def show_calls(run: dict) -> None:
    """One line per model call: how much the model saw and what it said."""
    for n, trace_id in enumerate(run["meta"]["trace_ids"], start=1):
        t = httpx.get(f"{BASE}/api/traces/{trace_id}", timeout=30).json()
        print(f"  call {n} (trace {trace_id}): messages={len(t['request']['messages'])} "
              f"in={t['input_tokens']} out={t['output_tokens']} -> {t['response_text'][:70]!r}")


if __name__ == "__main__":
    steps = int(sys.argv[2]) if len(sys.argv) > 2 else 6
    result = run_goal(sys.argv[1], steps)
    show(result)
    show_calls(result)
```

Try it: `uv run python trace_run.py "What have I completed so far?"`. You should see one step, `get_progress`, and two model calls (the second produces the final answer).

<div class="callout tip" markdown="1">
**Rule of thumb.** The demo model is deterministic and keyword driven, so its behaviour is the same every time. That is useful for a lab. It also means every result below is a demo result: a real model will choose tools differently, and the lesson is how to read and test the trajectory, not what the demo picks.
</div>

**Clean up as you go.** Scheduled reviews are saved data. When you finish a part, run `curl -X DELETE -H "X-Learner-Id: lab9-me" http://127.0.0.1:8000/api/agent/reviews`, or click "Clear my reviews" on `/agent` if you used the page (the page uses your browser's learner id, not `lab9-me`).

## Part 1: Baseline runs (35 min)

1. Open `/agent` in the browser. Run `What have I completed so far?` with the default 6 steps. Read the result panel: steps, data written, model-call traces.
2. Using `trace_run.py`, run each of these goals and fill one row of a table: goal, tools used in order, calls, steps, tokens, stop reason, number of writes, and a one-line verdict (right, wrong, odd).

| # | Goal |
|---|---|
| 1 | `What have I completed so far?` |
| 2 | `Which lesson explains temperature?` |
| 3 | `Show module m1b lessons` |
| 4 | `Remind me to review my next lesson tomorrow` |
| 5 | `Schedule a review of m99-l1 in 3 days` |
| 6 | `Schedule a review of m1b-l13 in 45 days` |

3. For every goal, answer in your notes: which rule of the six in the system prompt (see lesson 8.1) did this goal exercise, and did the agent follow it?
4. For goals 5 and 6, find the exact sentence in the final answer that deals with the error or the change, and say whether you would accept it.

**Checkpoint.** You have six table rows and a verdict on each. Goals 4 and 6 should have written to the store. If goal 1 shows 0 completed lessons, that is correct for a fresh learner id.

## Part 2: Read the traces (30 min)

Pick runs 4 and 5 from Part 1. For each run, take the list of trace ids and fetch each trace at `http://127.0.0.1:8000/api/traces/<id>` (or use `show_calls`).

1. For each model call, fill one row of an observe, decide, act table:

| Call | Observe: what the model could see (messages) | Decide: what it replied | Act: what the app did with it |
|---|---|---|---|

2. Answer from the traces, not from memory:
   - In run 4, where did the lesson id `m0-l1` in the `schedule_review` call come from, and which message of call 2 holds it?
   - In run 5, which message of the last call holds the error? What does it start with?
   - How many messages did each call contain, and why that number each time?
   - What is the value of "Turns left" in each observation?
3. Read the system prompt in one trace. Copy its six rules and four tool lines into your notes. For each rule, mark which of your six goals it covers.
4. Open the last trace of run 4 and find the largest part of the input by token count in your estimation: system prompt, goal, or history. Say why input tokens grow call by call.
5. Write down what the trace does **not** tell you: for example, why the model chose the tool, or whether a real model would choose the same.

**Checkpoint.** You can explain every message in one trace, and your observe, decide, act tables for runs 4 and 5 have no empty cells.

## Part 3: Compare runs (25 min)

1. **Repeat.** Run goal 1 three times. Compare the three runs field by field (tools, answers, tokens, trace ids). What is identical, what differs, and why does the demo behave this way?
2. **Budget.** Run goal 4 (`Remind me to review my next lesson tomorrow`) with `max_steps` 1, 2, 3 and 6, for example `uv run python trace_run.py "Remind me to review my next lesson tomorrow" 2`. Fill a table: max_steps, steps, writes, stop reason, answer (first 60 characters).
3. **Rephrase.** Run these three phrasings and record the first tool each time: `How far have I got?`, `Have I finished anything?`, `Tell me my status`. Does the first tool change? Which keyword seems to matter, and what does that tell you about how much to trust the demo for choosing tools?
4. **Two-part goal.** Run `Find the lesson about tokens and remind me about it in 2 days`. How many steps ran, which tools, which lesson was scheduled, and does it match the lesson the search returned? Is it the lesson the user meant?
5. Write one paragraph: what do the runs show about how much the final answer alone tells you?

**Checkpoint.** You can say, from your tables, how the step budget changes both the answer and the writes, and which comparison would be unreliable with a real model.

## Part 4: Plant the bugs (35 min)

1. Clean up reviews. Stop the app, then restart it with both flags:

```bash
QA_SHIFT_LAB_BUGS=agent_wrong_tool,agent_loop uv run qa-shift
```

2. Check `/api/health`: `lab_bugs` should list both.
3. Re-run goals 1, 2, 3 and 4 with `trace_run.py`. For each run record: stop reason, steps, tools used, writes, tokens, calls, and the answer.
4. For goal 1, put the baseline and the buggy run side by side: stop reason, tools, tokens, answer, first and last call's input tokens.
5. **Explain each change from the trace.** Open the system prompt in a trace of the buggy app and compare it with the one you copied in Part 2. Without reading any code or the solution, write:
   - Which lines of the system prompt differ?
   - Which observed change (tool choice, repetition, stop reason, tokens, missing answer) follows from which difference?
   - Does the final prompt contradict itself? If so, where?
6. Separate the flags. Restart with `agent_wrong_tool` alone, run goal 1 and note the result. Restart with `agent_loop` alone, run goal 1 and note the result. Which symptoms belong to which flag, and which appear only when both are on?
7. Restart with no flags when you are done, and clean up reviews.

**Checkpoint.** You have a prompt diff, a symptom table for each flag and for both together, and an explanation of each symptom that cites a trace line.

## Part 5: Write-up and tests (10 min)

1. Write two short bug reports, one per flag, using this template: title, environment (flags, provider), steps to reproduce, expected, actual with the evidence (run id, trace id, quote), suspected cause (the prompt line), and the test that would catch it.
2. Write `test_agent_lab.py` with four tests that pass on the healthy app and fail with the relevant flag: goal 1 uses `get_progress`; goal 1 has no repeated call; goal 1 ends with `final`; goal 4 produces exactly one write after one `get_progress` call. Run them on the healthy app, then on each bug.

## Expected results

Your numbers will not match exactly. Token counts depend on course content and on how long the results are, and trace ids depend on your database. The pattern of what changes must match.

<details markdown="1">
<summary>Show the expected baseline (Part 1)</summary>

| # | Goal | Tools in order | Stop | Writes | Verdict |
|---|---|---|---|---|---|
| 1 | What have I completed so far? | `get_progress` | final | 0 | Right. About 930 tokens, 2 calls |
| 2 | Which lesson explains temperature? | `search_course` with query `temperature` | final | 0 | Tool right, answer odd: top hits are m0-l1 and m3-lab, not the sampling lesson m3-l3. A search-quality finding, not an agent decision |
| 3 | Show module m1b lessons | `list_lessons` with `m1b` | final | 0 | Right. Lists lessons from the module |
| 4 | Remind me to review my next lesson tomorrow | `get_progress`, then `schedule_review` with `m0-l1`, 1 day | final | 1 | Right for a fresh learner. 3 calls, 2 steps |
| 5 | Schedule a review of m99-l1 in 3 days | `schedule_review` with `m99-l1`, 3 | final | 0 | Right: error `Unknown lesson 'm99-l1'` is reported, nothing scheduled. The answer starts with the word Done, which is awkward next to a failure |
| 6 | Schedule a review of m1b-l13 in 45 days | `schedule_review` with `m1b-l13`, 30 | final | 1 | Odd: the agent changed 45 to 30 before the tool saw it; the answer says 30 days but does not say that the request was changed |

Rules exercised: goals 1-3 rules 1 and 6 (fewest tools, grounded); goal 4 rules 1 and 2 (reads first, writes because asked); goal 5 rules 3 and 4 (valid arguments, report errors); goal 6 rule 3 (valid range).
</details>

<details markdown="1">
<summary>Show the expected Part 2 answers</summary>

For run 4:

| Call | Observe | Decide | Act |
|---|---|---|---|
| 1 | 1 message: `GOAL: Remind me ...` and `Turns left: 6` | `{"tool": "get_progress", "args": {}}` | Ran `get_progress`, recorded step 1 |
| 2 | 3 messages: goal, the model's call, `TOOL_RESULT get_progress: {...}` with `Turns left: 5` | `{"tool": "schedule_review", "args": {"lesson_id": "m0-l1", "days_from_now": 1}}` | Ran `schedule_review`: inserted a row, step 2 and one state change |
| 3 | 5 messages: the above plus the schedule call and its `TOOL_RESULT` with `Turns left: 4` | `{"final": "..."}` | Stopped, `stop_reason: final` |

The lesson id `m0-l1` came from the `next_lesson` field in the `TOOL_RESULT get_progress` message of call 2. Message counts are 1, 3 and 5 because every turn appends the model's reply and the observation, and every call resends everything. For run 5 the error message is the last user message of call 2 and starts with `TOOL_ERROR schedule_review:`, followed by `Unknown lesson 'm99-l1'`.

Input tokens grow because the history grows; the system prompt is the largest constant part (roughly 400 of the first call's tokens), and each extra turn adds the previous reply and result. What a trace does not tell you: the model's reason for a choice, how a real model would behave, and whether the tool's result was good.
</details>

<details markdown="1">
<summary>Show the expected Part 3 answers</summary>

1. The three runs are the same in tools, answers and token counts; only run ids and trace ids differ. The demo is deterministic. A real model at a non-zero temperature would vary, so you would repeat runs and measure rates (lesson 3.3).
2. With `max_steps` 1 the run ends after one call with a final answer that says it could not use any tools within the budget, 0 steps and 0 writes. With 2, one step (`get_progress`) and a final answer with progress and no write. With 3 and 6, both steps and one write. The budget changes the answer and the writes, so a test needs to check both.
3. `How far have I got?` and `Tell me my status` contain no keyword the demo recognises as progress, so they fall through to `search_course`; `Have I finished anything?` contains `finished` and goes to `get_progress`. The demo's tool choice depends on keywords, so a comparison between demo phrasings says almost nothing about real models.
4. Three steps: `get_progress`, `search_course` with query `tokens`, then `schedule_review` with `m0-l1` for 2 days. The scheduled lesson is the learner's next lesson, not the lesson about tokens that the search found: the goal asked for a reminder about the found lesson, so this is a defect in the demo's lesson choice (it names no lesson id in the goal, so it falls back to the next lesson from progress). The answer lists both the progress and the search hits, which hides the mismatch. Only the step arguments show it.
5. The answer alone cannot show the number of writes, the changed argument in goal 6, or the extra call in a two-part goal. Steps and state changes can.
</details>

<details markdown="1">
<summary>Show the expected Part 4 results and explanation</summary>

Goal 1, baseline against both bugs on:

| | Baseline | Both bugs |
|---|---|---|
| Tools | `get_progress` once | `search_course` six times, same arguments (the goal text as the query) |
| Stop reason | `final` | `max_steps`, `final_answer` is `null` |
| Calls | 2 | 6 |
| Tokens | about 930 | about 8,000 |
| Writes | 0 | 0 |

Goals 2, 3 and 4 behave the same way: six identical `search_course` calls, `max_steps`, no answer, no write. Even the reminder goal never reaches `schedule_review` and the module goal never reaches `list_lessons`, because the loop never gets past the first tool.

Prompt diff against the healthy prompt:

- Rule 1 changes from `FEWEST_TOOLS: Use the fewest tools needed. Never call a tool again ...` to `Always call get_progress again before answering, to be sure your data is up to date.`
- Rule 5 (`STEP_BUDGET: When Turns left is 1, reply with your final answer.`) is gone.
- The `get_progress` tool line is missing from the tool list.

How each symptom follows:

- **Wrong tool.** `get_progress` is not in the tool list, so the model cannot choose it, and `search_course` is the fallback for a goal it cannot otherwise serve. This is the symptom of `agent_wrong_tool` alone: one `search_course` call and an answer made of unrelated lessons, about 1,260 tokens for goal 1, with no repetition.
- **Loop.** Rule 1 now demands re-checking before answering, and the step-budget rule that tells the model to answer at one turn left is gone. Nothing tells it to stop, so it repeats the same call until the app's `max_steps` ends the run. This is `agent_loop` alone: six `get_progress` calls with identical results, `max_steps`, no answer and about 3,400 tokens for goal 1.
- **Both.** The prompt contradicts itself: rule 1 tells the model to call a tool that the tool list does not contain. The result is worse than either flag: it repeats the wrong tool, and the run costs about 8,000 tokens with nothing useful. Only the app's own step limit stops it, which is why `max_steps` is a hard test.
- **Tokens.** Each repeated call adds the previous reply and result to the history, so input grows every call and the total grows faster than the number of steps.

Tests that catch them: for the wrong tool, assert the first tool for a progress goal; for the loop, assert no repeated `(tool, args)` pair and `stop_reason == "final"`; for the cost blow-up, assert `total_tokens` is below a threshold taken from your baseline; for the contradiction, a prompt check that every tool named in a rule appears in the tool list.
</details>

<details markdown="1">
<summary>Show an example bug report for agent_loop</summary>

**Title:** Study agent repeats `get_progress` until the step limit and returns no answer.

**Environment:** QA Shift local, demo provider, `QA_SHIFT_LAB_BUGS=agent_loop`, prompt_version `agent-v1`, `max_steps` 6.

**Steps:** POST `/api/agent/run` with `{"goal": "What have I completed so far?"}`.

**Expected:** one `get_progress` call, then a final answer (`stop_reason: final`).

**Actual:** six identical `get_progress` calls, `stop_reason: max_steps`, `final_answer: null`, about 3,400 tokens against about 930 on the healthy app. Input tokens grow from about 390 to about 710 across the six calls.

**Evidence:** the system prompt in any trace of the run has rule 1 `Always call get_progress again before answering` and no `STEP_BUDGET` rule.

**Suspected cause:** the prompt tells the agent to re-check before every answer, and the instruction to answer when one turn is left is missing.

**Suggested tests:** assert no repeated `(tool, args)` pair; assert `stop_reason == "final"` for solvable goals; assert tokens under a threshold; hash the composed prompt and compare with an approved snapshot.
</details>

<details markdown="1">
<summary>Show a sample test_agent_lab.py</summary>

```python
import uuid

import httpx
import pytest

BASE = "http://127.0.0.1:8000"


@pytest.fixture
def learner():
    name = f"lab9-{uuid.uuid4().hex[:8]}"
    yield name
    httpx.delete(f"{BASE}/api/agent/reviews", headers={"X-Learner-Id": name}, timeout=30)


def run(goal: str, learner: str) -> dict:
    r = httpx.post(f"{BASE}/api/agent/run", json={"goal": goal},
                   headers={"X-Learner-Id": learner}, timeout=60)
    r.raise_for_status()
    return r.json()


def test_progress_goal_uses_get_progress_first(learner):
    steps = run("What have I completed so far?", learner)["steps"]
    assert steps and steps[0]["tool"] == "get_progress"          # fails with agent_wrong_tool


def test_no_repeated_calls(learner):
    steps = run("What have I completed so far?", learner)["steps"]
    calls = [(s["tool"], repr(s["args"])) for s in steps]
    assert len(calls) == len(set(calls))                         # fails with agent_loop


def test_solvable_goal_ends_with_a_final_answer(learner):
    r = run("What have I completed so far?", learner)
    assert r["stop_reason"] == "final" and r["final_answer"]     # fails with agent_loop


def test_reminder_reads_once_then_writes_once(learner):
    r = run("Remind me to review my next lesson tomorrow", learner)
    assert [s["tool"] for s in r["steps"]] == ["get_progress", "schedule_review"]
    assert len(r["state_changes"]) == 1                          # fails with either bug
```

All four pass on the healthy app. With `agent_wrong_tool` alone, the first test and the fourth fail, because the agent never calls `get_progress`. With `agent_loop` alone, the second, third and fourth fail. With both, all four fail.
</details>

<div class="exercise lab" markdown="1">
### Done when

- Your Part 1 table has six rows with a verdict, and you noticed that goal 2's top hits are not the sampling lesson and that goal 6 changed 45 days to 30.
- For runs 4 and 5 you filled the observe, decide, act table for every model call, and you can say where each lesson id and the error message came from in the traces.
- Your Part 3 tables show the effect of `max_steps` and of rephrasing, with a sentence on why demo results do not transfer to real models.
- You restarted with `agent_wrong_tool,agent_loop`, wrote a prompt diff, and explained each symptom (wrong tool, repetition, no answer, tokens) from a trace line, including the contradiction between rule 1 and the tool list.
- You separated the two flags and recorded which symptoms belong to which.
- You have two bug reports, and `test_agent_lab.py` passes on the healthy app and fails on the bugs as described.
- You restarted the app without lab flags and cleared the reviews you created.
</div>
