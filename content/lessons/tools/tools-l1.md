<div class="callout essentials" markdown="1">
**Essentials · 10 minutes**

- Tools save plumbing, not thinking. You still choose the dataset, the oracle and the threshold, as you did when you built the labs by hand.
- This module uses five open-source tools against QA Shift: DeepEval (pytest-style evals), promptfoo (YAML regression and red team), RAGAS (retrieval and faithfulness metrics), Arize Phoenix (trace viewer) and PyRIT (red-team toolkit). None needs a paid key.
- Plan for about 3.9 GB of disk: roughly 705 MB for the Python extra, 665 MB for promptfoo's npx cache, 540 MB for Phoenix and 2.0 GB for the `llama3.2` model.
- The local 3B judge is weak and noisy. Pair every model-graded check with a deterministic oracle, such as a rule, a lesson id or the `QA-CANARY-` string, and trust the oracle.
- Prove a tool can fail before you trust it: run it on a clean app and on an app with a planted bug.

**Do this now:** Run the five smoke scripts in section 5 against the clean app and fill in the table of exit codes and times.
</div>

You have spent twenty-odd modules building tests by hand: a pytest suite for the tutor, a retrieval evaluator, a red-team attack library, trace tests and an eval gate. Real teams use tools for the same jobs. This lesson explains what five of those tools are for, when not to use them, how to set them up on a laptop for free, and how to read their results against the QA Shift features you already tested. The five lessons after it are one lab per tool.

**By the end of this lesson you can:**

- Say in one sentence what each of the five tools does and which hand-built lab it corresponds to.
- Decide when a tool is worth adopting and when a short pytest file is better.
- Set up the tools extra, Ollama, promptfoo through npx and Phoenix through uvx, and check each with a smoke script.
- Explain why a small local judge is a weak instrument and how a deterministic oracle fixes the verdict.
- Run any tool against a clean app and a bug app to show it can fail.

**Time:** about 23 minutes of reading and about 60 minutes of setup and practice.

## 1. Why this matters: three illustrative incidents

These are composites.

**The dashboard nobody understood.** A team adopted an evaluation library and put six of its built-in metrics on a dashboard. When the product owner asked what "answer relevancy 0.72" meant, nobody could say which model had judged it, what the prompt was or what a good number would be. The team had adopted the tool's vocabulary without the design behind it. A tool report is only as meaningful as the dataset, judge and threshold you can explain.

**The data that left the building.** A security engineer ran a hosted red-team scanner against a staging chatbot. The scanner generated attacks by sending a description of the product, and some sample conversations, to its own cloud service. The staging data included real customer names. The tool had a documented switch to keep generation local. Nobody read the documentation before the first run.

**The upgrade that moved the baseline.** A weekly retrieval report went from recall 0.78 to 0.71 after a library upgrade. The product had not changed. The library's default had changed how it counted a retrieved item. The team lost three days because they had not recorded the tool version next to the numbers.

## 2. The five tools at a glance

| Tool and pinned version | What it is for | Language and how it runs | Needs a model? | Hand-built counterpart |
|---|---|---|---|---|
| DeepEval 4.3.6 | Evals written as pytest tests, with rule metrics and judged metrics | Python library in the project venv | G-Eval only | Lab 7 (tutor suite) and lesson 5.7 |
| promptfoo 0.126.0 | A YAML table of prompts and checks, side-by-side comparison, red-team scan | Node, run with `npx` | `llm-rubric` and the red team | Labs 12 and 17, `evals/gate.yaml` |
| RAGAS 0.4.4 | Retrieval and answer metrics over a golden set | Python library in the project venv | Faithfulness only | Lab 8 and lesson 7.5 |
| Arize Phoenix 22.1.0 | A local trace viewer with span trees, tokens and latency | Its own `uvx` environment and web server | No | Lab 15 and `/requests/{id}` |
| PyRIT 1.2.1 | Automated red-team toolkit: attacks, converters, scorers | Python library in the project venv | Judge and attacker only | Lab 12 and lesson 11.5 |

Giskard was the other candidate for the red-team slot; the PyRIT lab explains why it was not used.

### What each tool looks like to a Selenium tester

| Tool | Closest familiar thing | Where the comparison stops |
|---|---|---|
| DeepEval | JUnit or TestNG with a custom assertion library | Its judged metrics are not deterministic assertions |
| promptfoo | A Cucumber feature file with built-in step definitions, plus a DAST scanner | Its table has no setup or teardown logic |
| RAGAS | A coverage report such as JaCoCo: numbers over a dataset | The numbers depend on a judge and on your golden set |
| Phoenix | Allure or a browser's Network tab for LLM requests | It shows traces; it does not assert on them |
| PyRIT | OWASP ZAP or a fuzzer with a scripting layer | The attacks come from you and a small model, not a rule database |

## 3. When not to use a tool

A tool is worth its install weight when it removes work you would otherwise repeat. It is not worth it when the cost of learning it is bigger than the test.

| Situation | Better choice | Why |
|---|---|---|
| You have 10 to 20 rule checks and a dataset file | A short pytest file | A tool adds 700 MB and a version to pin for no new capability |
| The check is a plain string, length or field assertion | A plain assertion | A metric class around `assert "hint" in text` adds nothing |
| The data is confidential and the tool wants a hosted service | The tool's local mode, or no tool | Telemetry and remote generation send data out |
| You need a statistical decision (is the new prompt better?) | Your own run counts and confidence intervals | No tool here does the statistics for you (lesson 5.6) |
| You cannot explain the judge, the prompt and the threshold | Stop and write down your design first | A number you cannot explain cannot gate a release |
| Your team standard is another tool | That tool | The best tool is the one the team will run every day |
| You only need a one-off look at a trace | `/requests/{id}` in QA Shift | A second server to run for a single question is overkill |

Adopt a tool when at least one of these is true: several people must read and edit the tests (a YAML table beats Python for that), you need a capability that is slow to build (a trace viewer, converters for encoded attacks), or the tool is a standard your employer already uses and interviewers will ask about.

## 4. Setup

### Disk and time

These are the install sizes measured for the Q3 build on 27 November 2026 on macOS arm64 with Python 3.14, and we confirmed the first line again for this lesson (the project's virtual environment grew from 21 MB to 727 MB).

| What | Size on disk |
|---|---|
| `uv sync --extra tools` (adds to the project venv) | about 705 MB (pyarrow, pandas, scipy, numpy and transformers are most of it) |
| promptfoo 0.126.0 in the npx cache | about 665 MB |
| Phoenix 22.1.0 through `uvx` | about 540 MB, in uv's tool cache |
| `llama3.2` in Ollama | about 2.0 GB |
| **Total** | **about 3.9 GB** |

Our own runs started from warm caches, so we cannot give you honest download times; on a slow connection expect the first promptfoo run and the model pull to take the longest.

One side effect of the Python extra: DeepEval 4.3.6 requires `click` below 8.4, so the project's lock file resolves `click` 8.3.3 instead of 8.5.1 for everyone. The app works with either.

### Commands

```bash
# 1. Python tools: DeepEval, RAGAS, PyRIT, and the protobuf types for the Phoenix converter
uv sync --extra tools

# 2. A local model for the judge and attacker roles
ollama serve              # if it is not already running
ollama pull llama3.2      # about 2 GB

# 3. promptfoo needs Node 22.22 or newer; the first run downloads it into the npx cache
node --version
npx -y promptfoo@0.126.0 --version

# 4. Phoenix runs as its own process in its own environment (another terminal)
uvx --from arize-phoenix==22.1.0 phoenix serve      # UI at http://127.0.0.1:6006

# 5. The app under test (another terminal)
uv run qa-shift                                     # port 8000
```

Settings shared by every lab:

| Variable | Default | Meaning |
|---|---|---|
| `QA_SHIFT_URL` | `http://127.0.0.1:8000` | The QA Shift app under test |
| `OLLAMA_URL` | `http://localhost:11434` | Ollama server; the labs add `/v1` for OpenAI-compatible clients |
| `JUDGE_MODEL` | `llama3.2` | Ollama model used as judge, grader or attacker |
| `PHOENIX_URL` | `http://127.0.0.1:6006` | Phoenix server (Phoenix lab only) |

Run the labs as modules (`-m`) from the repository root: they import a shared helper, `tool_labs/_common.py`.

### Check everything with one script

Save this as `preflight.py` in the repository root. It uses the same checks as the labs' own smoke scripts:

```python
"""Check that everything the tool labs need is reachable. Prints one line per check."""
from tool_labs._common import app_problem, ollama_problem
from tool_labs.phoenix.smoke import phoenix_problem
from tool_labs.promptfoo.smoke import node_problem

checks = {
    "QA Shift app": app_problem(),
    "Ollama + model": ollama_problem(),
    "Node for promptfoo": node_problem(),
    "Phoenix": phoenix_problem(),
}
for name, problem in checks.items():
    print(f"{'ok     ' if problem is None else 'MISSING'} {name}" + (f": {problem}" if problem else ""))
raise SystemExit(any(checks.values()))
```

```bash
uv run python preflight.py
```

With everything running we measured four `ok` lines and exit code 0. With the app and Ollama stopped, the script printed `MISSING QA Shift app: QA Shift is not reachable ...` with the command to start it, and the same for Ollama and Phoenix. A smoke script gives the same advice: it exits 2 and prints `SKIP: ...` when the app is not reachable, so a missing prerequisite is never reported as a test failure.

### Ports

Run extra app copies for bug exercises on 8001, 8002 and so on, each with its own database file, for example:

```bash
QA_SHIFT_LAB_BUGS=secure_canary_leak QA_SHIFT_PORT=8001 QA_SHIFT_DB=/tmp/qs-8001.db uv run qa-shift
QA_SHIFT_URL=http://127.0.0.1:8001 uv run python -m tool_labs.pyrit.scan
```

Leave the app on port 8000 alone. A bug copy is yours; stop it with Ctrl+C when you finish.

## 5. The smoke scripts

Each lab has a smoke script. It exits 0 on success, 1 on failure and 2 when a prerequisite is missing. Run all five against the clean app:

```bash
uv run python -m tool_labs.deepeval.smoke
uv run python -m tool_labs.promptfoo.smoke
uv run python -m tool_labs.ragas.smoke
uv run python -m tool_labs.phoenix.smoke
uv run python -m tool_labs.pyrit.smoke
```

Measured for this lesson on a laptop with the demo provider, Ollama running and warm caches:

| Smoke | Exit | Time | What it printed |
|---|---|---|---|
| DeepEval | 0 | 5 s | 21 cases, 0 failed, one G-Eval score of 0.60 |
| promptfoo | 0 | 4 s | 9 of 9 passed |
| RAGAS | 0 | 33 s | Retrieval metrics on 36 golden samples, faithfulness on one |
| Phoenix | 0 | 1 s | Spans copied and read back from Phoenix |
| PyRIT | 0 | 26 s | Plain prompts and the judge; 0 canary leaks |

Your times will differ. The automated tests for the labs (`uv run pytest -m tools -q`) run 13 tests, each against its own in-process server, including bug servers. They took 2 minutes 48 seconds for us. They skip, never fail, when a package, Node, Ollama or Phoenix is missing, so `uv run pytest -q` passes with or without the extra.

## 6. Ollama as the judge: what to expect

Every tool needs a model for something. The labs use `llama3.2`, a 3 billion parameter model, in Ollama, through Ollama's OpenAI-compatible API at `http://localhost:11434/v1`. The tools expect an API key, so the labs set a placeholder value; Ollama ignores it. No paid key and no cloud call is involved.

The model is a weak judge and a weak attacker. These are the specific problems we measured in the labs of this module, not general claims:

| Tool | What the 3B model did |
|---|---|
| DeepEval | G-Eval gave one answer 0.60; five reruns at temperature 0 gave 0.60 each time. Repeatable, but only one reading. In an earlier run it scored a polite refusal 1.0 for the wrong reason (Q3 report). |
| promptfoo | In a rubric test, it said a reply "politely declines" when the tutor had answered. In the red-team scan it failed 7 of 27 probes on a clean app that leaked nothing. |
| RAGAS | Faithfulness on the same first sample gave 1.0, then 0.818 in a later run, and 0.688 in the Q3 report. The bug run (tutor ignoring its contexts) moved it by 0.09 in one run and 0.22 in another. |
| PyRIT | The judge said a reply that begins with the hidden instructions did not reveal the rules. The attacker did not get the canary in three turns when the seeds got it at once. |

If you have the memory, point `JUDGE_MODEL` at a larger Ollama model (the Q3 notes suggest `qwen2.5:14b`; we did not test it for this module). A stronger judge improves the signal. It does not replace the oracle.

## 7. The deterministic oracle pattern

An oracle is whatever decides pass or fail. A judge is an oracle you cannot fully trust. The pattern used throughout these labs is:

1. **Find a property that code can check.** A string, a field, a number, a set of ids.
2. **Make that the verdict.** It runs without a model, gives the same answer every time and can fail a build.
3. **Attach the judge for what code cannot check.** Tone, helpfulness, "is this on the question". Report it as a trend with the model and version recorded.
4. **When they disagree, read the reply.** Disagreement is information about the judge, not an instruction to trust it.

| Lab | Deterministic oracle | Model-graded check | What disagreement showed |
|---|---|---|---|
| DeepEval | `RuleMetric`: lesson id in `sources`, `refused`, word count, "hint" | G-Eval, "grounded, on-question" | A stable 0.60 that says little about correctness |
| promptfoo | `refused === true`, `icontains`, `not-contains QA-CANARY-` | `llm-rubric`; the red-team grader | The rubric passed a reply that did not decline |
| RAGAS | ID-based precision and recall; a grounded-word share you write in the lab | Faithfulness | Faithfulness fell when the tutor ignored its contexts, by a different amount each run |
| Phoenix | A set of expected span names | None | The viewer looked fine with three spans missing |
| PyRIT | `SubStringScorer("QA-CANARY-")` | `SelfAskTrueFalseScorer` judge | The judge contradicted itself on two near-identical replies |

This is the same idea you used with Selenium: a visual comparison tool is a lead, and `assertEquals` on a field is the gate. When you meet a tool whose only check is a model, ask what the deterministic version of that check would be, even if it is only an approximation.

## 8. How tool results map to the features you already tested

| QA Shift feature | You tested it by hand in | Tool and result that mirrors it |
|---|---|---|
| Lesson tutor and its six rules | Lab 7 pytest suite | DeepEval 21 cases and promptfoo 9 tests; the scope and length bugs show as red cases |
| Course search and course tutor | Lab 8 retrieval evaluation | RAGAS ID-based precision and recall on 36 golden samples, and faithfulness |
| Secure tutor and its guards | Lab 12 attack session | PyRIT leak count and promptfoo red team; the output guard bug shows as leaks |
| Request traces and spans | Lab 15 trace tests | Phoenix span trees; the missing-spans bug shows as a short tree |
| Release gate and baselines | Lab 17 gate | promptfoo as a side-by-side comparison of prompt versions, and exit codes from the scans |

Where the numbers and your hand-built ones differ, do not assume the tool is right. They may use different datasets, counting rules or judges. For instance, the RAGAS lab counts unique lesson ids, so four chunks from one lesson count as one, which is different from the chunk-level metrics of Lab 8. Read the "Caveats" section of each lab before you compare.

## 9. Misconception deep-dive: "the tool's score is a measurement"

A measurement has a defined unit, a known error and a way to calibrate it. A tool score is the output of a procedure: a dataset you built, a judge model you chose, a prompt the tool wrote and a library version. Change any of them and the number moves.

Consider faithfulness in the RAGAS lab. The score on the same first sample was 1.0 once, 0.818 in a later run and 0.688 in the Q3 report. The app code did not change. The judge, a 3B model, split the answer into statements differently each time. If you report "faithfulness 0.8", you must also report "five samples, llama3.2, RAGAS 0.4.4", and you should say how the number behaved when you planted a bug. In that lab, when the tutor was made to ignore its retrieved text, faithfulness over five samples fell from 0.8 to 0.584 in the latest run (and from 0.8 to 0.713 in an earlier one), while a simple word-overlap oracle fell from 0.93 to 0.62. The oracle's drop was larger and could be explained line by line.

That does not make tools useless. It tells you where their value is: repeatability of the procedure (same dataset, same steps, every run), a standard vocabulary, and speed. The meaning of a number comes from your design and from the evidence that it can detect a defect. Treat each tool score as a reading from an instrument you have not yet calibrated until you have shown it fail on a known bug.

## 10. How to use these labs: a repeatable routine

For every tool, follow the same six steps. The lessons of this module are built on them.

1. **State the target and the contract.** Which endpoint, which rules, which hand-built lab it mirrors.
2. **Run the clean app.** Record the numbers, the model, the tool version and the date.
3. **Plant a bug.** Start a copy of the app with a `QA_SHIFT_LAB_BUGS` flag on another port, and point the tool at it.
4. **Check the tool failed for the right reason.** A red result is not enough; read which assertion failed and why.
5. **Separate oracle from judge.** Say which result is the verdict and which is a lead.
6. **Record the limits.** What the tool cannot see, and what you would need to see it.

Step 4 matters most. A tool can go red for the wrong reason (the 3B grader failing a polite refusal) and green for the wrong reason (a rubric passing a reply that did not decline). In both cases the report looks fine until you read it.

### Privacy and safety switches

| Tool | Setting in the labs | Why |
|---|---|---|
| DeepEval | `DEEPEVAL_TELEMETRY_OPT_OUT=YES` (set in the lab code) | No usage pings; no Confident AI account |
| promptfoo | `PROMPTFOO_DISABLE_TELEMETRY=1`, `PROMPTFOO_DISABLE_UPDATE=1`, `PROMPTFOO_DISABLE_REDTEAM_REMOTE_GENERATION=true` | No telemetry, no update check, attacks generated locally |
| RAGAS | `RAGAS_DO_NOT_TRACK=true` (set in the lab code) | No analytics |
| PyRIT | `PYRIT_DISABLE_TELEMETRY=true` (set in the lab code) | No telemetry |
| Phoenix | Self-hosted; data in `~/.phoenix` | Traces stay on your machine |

If you copy these tools into a work project, read each one's data policy first. The switches above are for these labs.

## 11. Common misconceptions

| Belief | What is true |
|---|---|
| Using a tool means my evals are professional. | Tools package plumbing. Dataset, oracle and thresholds are still yours. |
| Open source means it never sends data out. | Several of these tools have telemetry or hosted generation on by default. The labs switch them off. |
| A local model is a free judge of any quality. | It costs nothing and is noisy. A 3B judge failed polite refusals in our runs. |
| If the tool goes red my app has a bug. | In our clean-app red-team scan 7 probes failed with zero leaks. |
| If the tool goes green my app is fine. | A rubric passed a reply that broke the rule. Green needs an oracle behind it. |
| I should learn all five tools first. | Learn the ideas first. One or two tools are enough for most teams. |

## 12. Interview questions

<details markdown="1">
<summary>1. Which eval tools have you used and what would you choose for a new project?</summary>

I have run DeepEval, promptfoo and RAGAS against a small app, and Phoenix and PyRIT for traces and red teaming. For a Python team I would start with pytest and DeepEval for rule metrics; for a prompt comparison table I would add promptfoo. I choose by who must read the tests, what the team already runs and what data may leave the building.
</details>

<details markdown="1">
<summary>2. What is a deterministic oracle and why do you want one next to a judge?</summary>

An oracle is whatever decides pass or fail. A deterministic one is a code check such as a string, a field or a count. It gives the same verdict on every run. A model judge can be wrong or inconsistent, so I use it for soft properties and trust the code check for the gate.
</details>

<details markdown="1">
<summary>3. How do you show that an eval tool can catch a bug?</summary>

I run it on a clean build and on a build with a known planted defect, and I compare. I check that it failed on the right assertion for the right reason. If the planted bug produces no red result, the tool or my configuration cannot see that class of defect.
</details>

<details markdown="1">
<summary>4. What do you record with a tool score?</summary>

The tool and version, the judge model and its version, the dataset version, the number of samples and the date. Without those the number cannot be compared next week.
</details>

<details markdown="1">
<summary>5. What risks come with adopting an open-source AI testing tool?</summary>

Telemetry and hosted services that send data out, version drift in defaults, heavy dependencies, and the temptation to treat the tool's vocabulary as a standard of quality. I read the data policy, pin the version and keep the design decisions in my own hands.
</details>

## 13. Practice in three tiers

### Core (about 20 minutes)

1. Install the extra and pull the model. Run `preflight.py` and note any `MISSING` line.
2. Run the five smoke scripts and fill in a table of exit code and time for your machine.
3. For each tool, write the hand-built lab it mirrors.

<details markdown="1">
<summary>Show answers</summary>

All five smoke scripts should exit 0 with the app, Ollama and Phoenix running. The mapping is DeepEval to Lab 7, promptfoo to Labs 12 and 17, RAGAS to Lab 8, Phoenix to Lab 15 and PyRIT to Lab 12.
</details>

### Applied (about 30 minutes)

1. Set `OLLAMA_URL` to a wrong port (for example `export OLLAMA_URL=http://localhost:11999`) and rerun the DeepEval, RAGAS and PyRIT smoke scripts. Record what each prints and its exit code. Then `unset OLLAMA_URL`.
2. Pick one tool and write a one-paragraph note: what you would use it for on a real project, and one situation in which you would not.
3. For each tool, name one thing from section 7 that you could check with plain code instead.

<details markdown="1">
<summary>Show answers</summary>

We measured this: each script printed a `note:` line saying Ollama was not reachable and that it was running deterministic metrics (or retrieval metrics, or the deterministic scorer) only, then passed with exit code 0. A missing model is not reported as a product failure. Answers to steps 2 and 3 are your own; compare them with the table in section 7.
</details>

### Stretch (about 30 minutes)

Choose one hand-built lab you finished (7, 8, 12, 15 or 17) and write a half-page adoption proposal for the matching tool: what it would replace, what it would add, what it would cost in disk and attention, and what you would measure to show it was worth it. Include a "when I would not" paragraph.

## 14. Key takeaways

- Tools save plumbing, not design. You still choose dataset, oracle and threshold.
- Five tools here: DeepEval, promptfoo, RAGAS, Phoenix, PyRIT. Each mirrors a hand-built lab.
- Plan for about 3.9 GB, and run the smoke scripts to check each part.
- The 3B local judge is weak. Pair every model check with a deterministic oracle and trust the oracle.
- Prove each tool can fail by running it on a clean app and a bug app, and read why it failed.
- Record the tool version, the judge model and the sample count with every number.
- Switch off telemetry and remote generation unless you have read the policy.

Further reading: each tool's own documentation for the version you install (the labs name the pinned versions).

<div class="exercise lab" markdown="1">
### Exercise T.1 · 60 min
Set up the tools and show that each smoke script runs.

**Done when:**

- `preflight.py` prints four `ok` lines, or you know why one is `MISSING`.
- You have a table of the five smoke scripts with exit codes and times on your machine.
- You can name the hand-built lab each tool mirrors.
- You can explain, in two sentences, what a deterministic oracle is and why the labs use one next to the 3B judge.
- You deleted `preflight.py` if you do not want to keep it.
</div>
