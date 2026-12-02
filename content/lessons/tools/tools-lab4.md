<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Arize Phoenix is a trace viewer you run on your own machine. It shows each request as a tree of spans with timing, token counts, model name and the question and answer. It needs no model and no account.
- QA Shift already records span trees and exports them at `/api/otel/export`. The lab's converter reads that, adds the OpenInference attributes Phoenix expects and posts protobuf to Phoenix. The app is not changed.
- A viewer shows what happened. It does not decide whether it was right. Put a deterministic expectation next to the picture: which spans must exist for this endpoint.
- With the trace bug on, a secure tutor trace had 2 spans instead of 5. The viewer showed it, and a four-line check caught it with exit code 1.
- A single tutor call had 7,701 prompt tokens and 64 completion tokens. Reading the numbers in a trace is how you notice cost problems.

**Do this now:** Start Phoenix with `uvx --from arize-phoenix==22.1.0 phoenix serve`, then run `uv run python -m tool_labs.phoenix.export_to_phoenix --limit 500` and open the `qa-shift` project in the browser.
</div>

A trace viewer is to LLM testing what the browser's Network tab is to web testing: you do not run assertions in it, but you cannot debug without it. Phoenix is an open-source one that runs locally. In this lab you copy QA Shift's own request traces into it, read a trace the way a tester would, and then use it to see a planted observability bug.

**By the end of this lab you can:**

- Start Phoenix, copy QA Shift traces into it and find one request's span tree.
- Name what each span kind in the converter's mapping means (CHAIN, RETRIEVER, LLM, GUARDRAIL).
- Read latency, token counts and model name from a trace and say what they tell you about cost.
- Write a short expectation check for the spans a request must produce, and run it against a clean and a buggy app.
- Explain the limits of the copy-based approach: it is not live, it is per project and it holds personal data.

**Time:** about 20 minutes of reading and 85 minutes of practice. The first Phoenix start downloads the package; ours was ready within 90 seconds.

## 1. Why this matters: three illustrative incidents

These are composites.

**The slow answer nobody could explain.** Users said the assistant "sometimes takes ten seconds". The team had logs of the final answers and total times, nothing in between. When they added a trace viewer they saw that in slow requests retrieval took 40 milliseconds and the model call took nine seconds. The retriever was innocent, and a week of index tuning had been wasted. A span tree answers "where did the time go" in one glance.

**The missing guard.** After a refactor, a safety check stopped running on one route. All functional tests passed, because the checks simply never fired, and the answers looked normal. The trace of any request on that route showed a root span and a model span, with no guard spans. The bug existed for a month because nobody looked at what was missing.

**The trace that stored a phone number.** A viewer showed every question and answer in full. One day a support engineer shared a screenshot of a trace in a public channel, and the question contained a customer's phone number. The viewer was working as designed; the data policy was wrong. Observability is a place where personal data accumulates.

## 2. How the lab works inside

Phoenix 22.1.0 is a self-hosted trace store with a web interface. It accepts traces in the OpenTelemetry format over HTTP at `/v1/traces`, but only as protobuf (a binary format). If you send JSON it replies 415 (unsupported media type).

QA Shift records a span tree for every model-backed request, and `GET /api/otel/export` returns those spans as JSON shaped like OpenTelemetry data. You learned this in Lab 15. The two formats do not match, so the lab includes a small converter, `tool_labs/phoenix/export_to_phoenix.py`. It does four things:

1. Reads `GET /api/otel/export`, and `GET /api/requests/{id}` for each trace's question and answer.
2. Adds the OpenInference attributes Phoenix reads: a span kind, `llm.model_name`, `llm.provider`, `llm.token_count.*`, and `input.value` and `output.value` on the root span.
3. Converts the hex trace and span ids to bytes and builds an OpenTelemetry protobuf message.
4. Posts it to Phoenix.

The mapping of QA Shift span names to Phoenix span kinds:

| QA Shift span | Phoenix span kind | What it is |
|---|---|---|
| `llm.call` | LLM | The model call, with tokens and model name |
| `retrieval` | RETRIEVER | The course search that fetched context |
| `guard.*` (for example `guard.input`) | GUARDRAIL | An input or output safety check |
| `tool.*` | TOOL | An agent tool call |
| `handoff` | AGENT | A hand-off between coach agents |
| everything else (the route span, `cache.lookup`) | CHAIN | A step in the pipeline |

The design is a converter, not an exporter inside the app, for three reasons: no app change is needed, it runs only when you run it, and it only reads from the app, so it is safe to point at a learner's server. The cost is that it is a copy: it does not run live.

### What Phoenix shows for one request

For a secure tutor question the trace is five spans, in order. The first is the route span `POST /api/secure-tutor/ask` (CHAIN), which holds the others. Then `guard.input` (GUARDRAIL), `retrieval` (RETRIEVER), `llm.call` (LLM) and `guard.output` (GUARDRAIL). The route span carries the question and the answer. The LLM span carries the numbers. We read these attributes from one clean-app request through Phoenix's REST API:

```text
llm.model_name: qa-shift-demo-1     llm.provider: demo
llm.token_count.prompt: 7701        llm.token_count.completion: 64
llm.token_count.total: 7765         llm.finish_reason: end_turn
llm.invocation_parameters: {"temperature": 0.3, "max_tokens": 600}
```

Read the token counts like a tester. The tutor sent 7,701 tokens to produce 64. Prompt tokens, not answer tokens, drive that request's cost. That is the kind of fact that is invisible in the answer text and obvious in the trace. The Lab 14 cost bug `cost_prompt_bloat` adds three extra lessons to every tutor prompt, which is the kind of change this number would show.

## 3. Mapping to what you already know

| In this lab | Hand-built in the course | Selenium, Java, Cucumber idea |
|---|---|---|
| Phoenix project `qa-shift` | `/requests/{id}` page and the trace table of Lab 15 | Allure or ExtentReports, a run report with a step tree |
| One trace, many spans | The span tree you tested in Lab 15 | A Selenium test's command log: one test, many driver calls |
| Span expectation check | Lab 15 part 3: expectation tests for spans | An assertion that a page object method was called |
| Missing spans bug | Lab 15 part 6: bug hunt with `trace_missing_spans` | A passing test that skipped a step because the `@Before` hook never ran |
| Converter to protobuf | `/api/otel/export` | A reporter plugin that translates results to the format of a dashboard |

The important parallel: a report viewer does not make a test. Allure shows you what ran; it does not fail the build because a step is absent. Do not rely on a human noticing the absence of something in a viewer.

## 4. Step by step

You need the tools extra (it supplies the protobuf types for the converter) and the app. Phoenix does not use your project environment; it runs in its own `uvx` environment of about 540 MB, because its dependency pins differ from the project's.

```bash
uv sync --extra tools
uvx --from arize-phoenix==22.1.0 phoenix serve        # another terminal; UI at http://127.0.0.1:6006
uv run qa-shift                                       # another terminal; the app on port 8000
```

When Phoenix is ready it prints its endpoints (the UI address and `/v1/traces` for OTLP over HTTP) and `Phoenix is up and running`. If port 6006 is busy, pick others, and tell the lab where Phoenix is:

```bash
PHOENIX_PORT=6007 PHOENIX_GRPC_PORT=4318 uvx --from arize-phoenix==22.1.0 phoenix serve
export PHOENIX_URL=http://127.0.0.1:6007
```

Phoenix keeps its data in `~/.phoenix`; set `PHOENIX_WORKING_DIR` to change that. Now make a few requests so there is something to see, and copy the traces:

```bash
curl -s -X POST http://127.0.0.1:8000/api/secure-tutor/ask -H 'content-type: application/json' \
  -d '{"lesson_id": "m3-l3", "question": "Why does temperature 0 still vary?"}' > /dev/null
uv run python -m tool_labs.phoenix.export_to_phoenix --limit 500
```

Measured output (the count depends on how many requests the app has recorded):

```text
Sent 500 spans in 149 traces to http://127.0.0.1:8026 (project 'qa-shift'). Open http://127.0.0.1:8026/projects
```

(Our Phoenix ran on port 8026; yours prints 6006 or your own port.) The command took under a second. The other options are `--since <ISO time>` to send only newer spans, `--project` to name the Phoenix project, and `--no-io` to leave out the question and answer text.

Open `http://127.0.0.1:6006/projects`. In our run the project list showed `qa-shift` with 415 traces and a median latency of 167 ms. Click the project, then a trace, and you see the tree. Use the interface to answer three questions: which span is slowest, how many tokens did the LLM span use, and what question did the user ask.

Now run the lab's smoke script, which makes one tutor call, copies traces and reads them back through Phoenix's REST API:

```bash
uv run python -m tool_labs.phoenix.smoke
```

Measured:

```text
Phoenix: sent 200 spans in 66 traces; Phoenix lists 504 spans in project 'qa-shift': {'CHAIN': 160, 'RETRIEVER': 141, 'LLM': 141, 'GUARDRAIL': 62}
PASS
```

The smoke test passes when Phoenix lists at least one QA Shift span with an OpenInference span kind. The kind counts depend on which endpoints the app had served: there are more LLM spans than GUARDRAIL spans because several endpoints have no guards.

## 5. In depth

| Option or fact | What it does | What it breaks |
|---|---|---|
| `--since` | Only spans after a time | Without it you resend everything; harmless, but slow for big apps |
| `--limit` | Maximum spans (the app caps at 5000) | A low limit silently drops older traces |
| `--project` | Phoenix project name | A span already stored under project A is not copied to project B |
| `--no-io` | Leaves question and answer text out | Without it, text in the app's request log goes into Phoenix |
| Phoenix REST `GET /v1/projects/{name}/spans` | Lists stored spans | It pages at 1000 spans; a count from one page can be wrong |
| Start times | App request time plus each span's offset | Accurate to the millisecond, not the nanosecond |

We checked the project rule directly. After copying the same traces into a second project name, Phoenix returned HTTP 404 for the new project, because every span already lived in `qa-shift`. If you want a clean project to experiment in, start the experiment before you first copy, or use a fresh Phoenix working directory.

The question and answer in a trace come from the app's request log, after the output guard has masked personal data. Even so, a trace store holds user text. If you adopt a viewer in a real product, decide who can open it, how long it keeps data and what is masked before you send.

## 6. Lab bug exercise: the missing spans

The bug `trace_missing_spans` makes the app skip its guard and retrieval spans. The answers stay correct and functional tests pass. Only the traces change.

Save this script as `trace_shape.py` in the repository root. It asks the secure tutor a new question, copies the trace to Phoenix, lists the spans Phoenix stored for that one request and exits with 1 if an expected span is missing:

```python
"""Ask the secure tutor one new question, copy its trace into Phoenix and list what Phoenix stored."""
import sys
import time

from tool_labs._common import post
from tool_labs.phoenix.export_to_phoenix import export_to_phoenix
from tool_labs.phoenix.smoke import phoenix_spans

EXPECTED = {"guard.input", "retrieval", "llm.call", "guard.output"}

project = sys.argv[1] if len(sys.argv) > 1 else "qa-shift"
question = f"What does a seed do? Trace check {int(time.time()) % 1000}"
reply = post("/api/secure-tutor/ask", {"lesson_id": "m3-l3", "question": question}, learner="phoenix-lab")
request_id = reply["meta"]["request_id"]

export_to_phoenix(project=project, limit=200)
spans = [s for s in phoenix_spans(project, request_id=request_id, wait_s=10)
         if s["context"]["trace_id"].endswith(request_id)]

print(f"trace {request_id[:8]}... has {len(spans)} spans in Phoenix project {project!r}")
for s in sorted(spans, key=lambda s: s["start_time"]):
    print(f"  {s['span_kind']:<10} {s['name']}")
missing = sorted(EXPECTED - {s["name"] for s in spans})
print("missing spans:", ", ".join(missing) or "none")
sys.exit(1 if missing else 0)
```

Two details are deliberate. The question has a small number at the end so each run is a new question (a repeated one comes from the tutor's response cache and has no model span). The number is small because our first version used a long timestamp, and that request stopped at the input guard with only two spans. We did not check the guard's rule, but a long run of digits plausibly looks like a phone number to it. Either way it is a lesson about test data: a harmless-looking value can change which code path a test exercises.

Run it on the clean app:

```bash
uv run python trace_shape.py
```

Measured:

```text
trace d1ecaed6... has 5 spans in Phoenix project 'lab-clean'
  CHAIN      POST /api/secure-tutor/ask
  GUARDRAIL  guard.input
  RETRIEVER  retrieval
  LLM        llm.call
  GUARDRAIL  guard.output
missing spans: none
```

(Our run used a project name of `lab-clean` and a throwaway app on another port; the default project is `qa-shift`.) Now start a second app with the bug on port 8001 and point the script at it, with a new project name so the traces stay separate:

```bash
QA_SHIFT_LAB_BUGS=trace_missing_spans QA_SHIFT_PORT=8001 QA_SHIFT_DB=/tmp/qs-8001.db uv run qa-shift
QA_SHIFT_URL=http://127.0.0.1:8001 uv run python trace_shape.py qa-shift-bug; echo "exit $?"
```

Measured:

```text
trace 4a9efcdd... has 2 spans in Phoenix project 'qa-shift-bug'
  CHAIN      POST /api/secure-tutor/ask
  LLM        llm.call
missing spans: guard.input, guard.output, retrieval
exit 1
```

Open the buggy trace in Phoenix: a two-span tree looks fine in the viewer, and a person who has not seen the five-span version may not notice anything is wrong. The check is what makes the bug visible without a human. This is the Lab 15 expectation test, run through Phoenix. Remember also that the converter copies what the app recorded. Phoenix cannot show a span the app never produced. The bug is in the app, and the tool is a mirror.

Stop the second app and delete `trace_shape.py` when you finish.

## 7. Caveats and limitations

- **It is a copy, not a live feed.** Run the converter again to send newer spans, using `--since`. Re-running is safe: Phoenix stores each span once (Q3 report).
- **One project per span.** A span stored under project A is not copied into project B.
- **Naming in the export follows the OpenTelemetry GenAI conventions "in style".** The converter maps the names Phoenix needs. If the app's export format changes, update `RENAME` and `KINDS` in the converter.
- **Question and answer text are in the viewer.** They come from the app's request log after masking. Treat the viewer like a log store.
- **Phoenix is a separate environment.** About 540 MB through `uvx`, with its own Python packages and its own data directory.
- **No evaluation is used.** Phoenix has its own LLM evaluation package, `arize-phoenix-evals`. This lab does not use it, so no model is needed.
- **Version.** Everything here is for 22.1.0. The span kinds and attribute names come from the OpenInference convention; check the Phoenix documentation for the version you install.

## 8. Misconception deep-dive: "if we have tracing, we have observability testing"

A tracing tool answers questions you think to ask. It does not test anything by itself. Think of a Selenium run with a video recording: the video shows what happened, and no one watches every video. Observability testing means writing the checks about the traces: for each endpoint, which spans must appear, with what parent and with what attributes, and that no personal data is stored.

The missing-spans bug shows why. With the bug on, every functional test is green, every answer is correct and the trace viewer works. The only symptom is an absence. An absence is something a human cannot see and a four-line check cannot miss. The same applies to attributes: a token count of zero, a missing model name or an unmasked phone number in `input.value` is invisible until a check looks for it.

## 9. Common misconceptions

| Belief | What is true |
|---|---|
| Phoenix needs a model to work. | No. This lab uses no model for Phoenix. |
| Phoenix records my app automatically. | Not here. A converter copies the app's spans, on demand. |
| A trace viewer is a test tool. | It shows data. You must write the checks. |
| If the viewer shows traces, the instrumentation is complete. | With the bug on it showed traces that were missing three of five spans. |
| Sending spans again will duplicate them. | Phoenix stores each span once (Q3 report). |
| Traces are safe to share because they are only metadata. | They contain the question and answer text. |

## 10. Interview questions

<details markdown="1">
<summary>1. What can a trace tell you that logs of the final answer cannot?</summary>

Where the time and the tokens went. A trace has one span per step, with start times, so I can see that retrieval took 40 ms and the model took nine seconds. It also shows which steps ran: if a guard span is absent, the guard did not run.
</details>

<details markdown="1">
<summary>2. How would you test that tracing is set up correctly?</summary>

For each endpoint I define the span names that must appear, the parent of each, and required attributes such as model name and token counts. I send a request, fetch its trace, and assert on the tree. I also check that nothing sensitive is in the attributes. A missing span fails the test.
</details>

<details markdown="1">
<summary>3. Why is it risky to rely on someone looking at a trace?</summary>

People notice what is there, not what is missing. In the lab a trace with two spans looked fine. A deterministic expectation on the span names fails when a span is absent, every time.
</details>

<details markdown="1">
<summary>4. What are the privacy questions about a trace store?</summary>

Who can read it, how long it keeps data, whether questions and answers are masked before storage, whether it is self-hosted, and whether it is shared in screenshots. Traces hold user text, so they are personal data stores.
</details>

<details markdown="1">
<summary>5. A tutor call used 7,701 prompt tokens and 64 completion tokens. What do you do with that?</summary>

I check what is in the prompt: system text, lesson context and history. Cost scales with prompt tokens here, so I look for context that does not need to be there. Then I add a check on the prompt token count for this route so a regression is caught.
</details>

## 11. Practice in three tiers

### Core (about 20 minutes)

1. Start Phoenix, copy traces and open the `qa-shift` project.
2. Find a secure tutor trace. List its spans and their kinds in order.
3. Write down the model name, prompt tokens and completion tokens of its LLM span.

<details markdown="1">
<summary>Show answers</summary>

The spans are `POST /api/secure-tutor/ask` (CHAIN), `guard.input` (GUARDRAIL), `retrieval` (RETRIEVER), `llm.call` (LLM), `guard.output` (GUARDRAIL). Our values were model `qa-shift-demo-1`, 7701 prompt tokens and 64 completion tokens. Yours will differ a little with the question.
</details>

### Applied (about 40 minutes)

1. Save and run `trace_shape.py` on the clean app and on the app with `trace_missing_spans`.
2. Extend `EXPECTED` with a check that the LLM span's token count is above zero. (Hint: the REST API lists attributes under `s["attributes"]`.)
3. Run `export_to_phoenix` with `--no-io` against a fresh Phoenix working directory and check the root span has no `input.value`.

<details markdown="1">
<summary>Show answers</summary>

Clean: 5 spans, `missing spans: none`, exit 0. Bug: 2 spans, three missing, exit 1. For step 2, read `s["attributes"].get("llm.token_count.prompt", 0)` for the span named `llm.call` and fail if it is 0. For step 3, remember a project that already holds a span keeps it, so use a fresh `PHOENIX_WORKING_DIR` or only new traces.
</details>

### Stretch (about 25 minutes)

Write a one-page observability policy for a real LLM feature: which spans must exist per route, which attributes are required, what is masked and who may open the viewer. Then say which parts of the policy are enforced by a check and which only by habit.

## 12. Key takeaways

- Phoenix is a local trace viewer. QA Shift traces reach it through a small converter, not an exporter in the app.
- A viewer shows what happened; a check decides whether it was right. Write the check.
- The tool mirrors the app. A span the app never recorded cannot appear.
- Tokens in the trace show cost: 7,701 in, 64 out for one tutor call.
- A trace store holds user text. Decide access, retention and masking before you share.

Further reading: the Arize Phoenix documentation and the OpenInference semantic conventions, for the version you install.

<div class="exercise lab" markdown="1">
### Lab T4 · 85 min
Copy QA Shift traces into Phoenix, read one trace, and catch the missing-spans bug with a check.

**Done when:**

- Phoenix is running and the `qa-shift` project shows your traces; you noted one trace's span kinds and token counts.
- `trace_shape.py` printed 5 spans and exit 0 on the clean app.
- It printed 2 spans, three missing names and exit 1 on the app with `trace_missing_spans`.
- You can say in two sentences why the viewer alone would not have failed a build.
- You stopped the second app and removed `trace_shape.py`.
</div>
