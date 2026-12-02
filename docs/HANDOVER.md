# QA Shift: handover summary

Written 2026-12-02 so that work can continue in a new Claude session or another account.
Paste the "First message" block below into the new session, or point it at this file.

## First message for a new session

```text
This is the QA Shift project. Read docs/HANDOVER.md first, then docs/WORK_QUEUE.md (token and
model policy) and the last 20 lines of docs/SESSION_NOTES.md. Do not read lessons or the whole
codebase until a task needs them. Then wait for my instruction.
```

## What the project is

A course for testers with a manual and Selenium/Java/Cucumber background and no AI knowledge, to
move into AI QA (testing LLM apps, RAG, agents, monitoring, security). It is delivered as a
FastAPI app called QA Shift. The app's own AI features are the test targets, and each has planted
"lab bugs" that are off by default and switched on with `QA_SHIFT_LAB_BUGS`.

- Repository: https://github.com/swathi-giduturi/QA_Shift (private, branch `main`)
- Start the app: see `STARTUP_GUIDE.md`
- Stack: FastAPI, Jinja2 templates, plain JavaScript, SQLite, uv, pytest. Python 3.11 or newer.

## State on 2026-12-02

Everything planned is built and pushed. The automatic work queue (R1, Q1 to Q10) is finished.

| Area | State |
|---|---|
| Course | Phases 0 to 6, 25 modules, 152 lesson and lab files, a quiz per module, placement quiz, 9 learning paths (core about 60 h, full about 301 h) |
| App features | AI tutor, classifier, playground, traces, RAG course tutor, LLM judge, study agent, career coach, guardrails and secure tutor, feedback grader, streaming, cache, cost, monitoring and drift, eval CI gate, test generator with mutation scoring, synthetic data, classic ML triage model, multimodal and voice endpoints, lab checkers, completion record |
| Model providers | `demo` (offline, default), `ollama` (llama3.2 tested), `anthropic` (written, never run with a real key) |
| Lab bugs | 57 flags in `qa_shift/config.py`; mystery mode covers 28 features and 52 eligible flags |
| Tool labs | DeepEval, promptfoo, RAGAS, Phoenix, PyRIT, MCP server, browser agent, supply-chain checks, WER |
| Tests | 19 test files. Last full run: 455 passed, 4 skipped, before the final module (`mmv`) was added. After it, targeted tests passed (128). |
| Exports | One standalone HTML file per phase in `exports/` |

Phase layout (module ids):

| Phase | Modules |
|---|---|
| p0 Bridge | m0, m1, m1b |
| p1 How AI actually works | m2, mlt, m3, m4 |
| p2 Evaluating LLM apps | m5, m6, m7 |
| p3 Agents and multi-agent systems | m8, m9, m10 |
| p4 Safety, security and performance | m11, m12, m13 |
| p5 Production and monitoring | m14, m15, m16 |
| p6 AI for testing and capstone | m17, mmv, tools, m18, capstone, ref |

## Where to look

| File | Use it for |
|---|---|
| `docs/SESSION_NOTES.md` | Full history, one dated line per finished item |
| `docs/WORK_QUEUE.md` | Queue of finished items, the token and model policy, items that need the owner |
| `docs/BACKLOG.md` | Everything not done |
| `docs/API.md` | Specification and measured numbers for every feature |
| `docs/COMPETITIVE_ANALYSIS.md` | Comparison with 40 free courses, gaps and recommendations |
| `content/CONTENT_GUIDE.md` | Rules every lesson and quiz must follow |
| `docs/drafts/REWRITE_BRIEF.md` | Brief used for lesson writers |
| `content/course.yaml` | Phases, modules, lessons, minutes, learning paths |
| `docs/session/` | Session archives: `qa-shift-session-full-2026-12-02.zip` (coordinator log, 61 helper transcripts, tool results, memory) and an early one up to 2026-11-24 |
| `docs/agents/` | All 104 helper briefs, the scheduled prompts and follow-ups, and how to reuse them |
| `docs/WHO_IS_THIS_FOR.md`, `docs/HOW_THIS_IS_BUILT.md` | Audience and build history |

## Rules to keep

1. Never publish which bugs a mystery seed selects, in lessons, docs, hints or tests.
2. Lab bugs must never run on a hosted or shared copy. Learners run their own local copy.
3. No lab may need a paid API key. The demo model must always be enough.
4. In lessons, attack, off-topic and insult strings appear only inside code blocks.
5. Never write a literal `TASK: ` marker in a lesson (the demo model reads it as an instruction).
6. Every lesson starts with an Essentials box. Quiz options are balanced in length, so the longest
   option is not a giveaway. Tests enforce both.
7. Use measured numbers. Run each command shown in a lesson, and label anything not verified.
8. Keep the owner's personal details out of anything sent to an external service.
9. Commit and push only when the owner asks.
10. The practice app runs on port 8000 with default settings. Helpers use other ports and never restart it.

## How the work was run (and the token policy)

A coordinator session launched one background helper per queue item, then verified and closed it:
targeted tests, restart the app, `uv run python scripts/export_html.py`, one line in
`docs/SESSION_NOTES.md`, mark the item done in `docs/WORK_QUEUE.md`.

Usage limits were hit several times. The policy in `docs/WORK_QUEUE.md` now applies:

- Helpers use Sonnet by default. Opus only for a hard app build that Sonnet has failed at.
- One helper at a time, with a narrow brief that names the exact files to read and caps the scope
  (at most 4 lessons of 3,000 to 3,500 words) and the report length.
- If a helper stops near the end, the coordinator finishes the remainder itself.
- Run targeted tests on close-out; run the full suite once per item, in the background.

## What is left

Needs the owner:

| Item | Note |
|---|---|
| Pilot with 2 or 3 learners | The recommended next step. Nobody outside the build has used the course. Check time labels, stuck points, and Windows (PowerShell commands were never run). |
| Expert review | Priority: security module m11, regulation lesson 12.4, the ISTQB maps in `ref`, and rules of thumb the lessons flag as unverified. |
| Claude provider test | Needs an Anthropic API key and a little spend. |
| Short videos | Optional. |

Small technical items:

- Run the full suite once more: `uv run pytest -q -m "not tools"`.
- 4 browser tests skip until `uv sync --extra browser` and `uv run playwright install chromium`.
- The GitHub Actions workflow in `.github/workflows/evals.yml` has never run on GitHub.
- `tests/fixtures/labcheck/lab8` holds baseline numbers that depend on the number of lessons;
  update them when lessons are added. The RAGAS numbers in the tool labs shift for the same reason.

Known content gaps:

- No hands-on LLM fine-tuning; it is explained in words only.
- Image and voice features are API only, with no page in the app.
- No hands-on attacks hidden in images beyond the injection fixtures; multi-turn jailbreaks are light.
- NeMo Guardrails and Guardrails AI are described but were never installed or run.
- The lab for the multimodal module runs on the demo engine, where image answers are always right.

## Environment notes from the original machine

- macOS, Apple silicon, 16 GB. Python 3.14 in the project's virtual environment.
- Ollama with `llama3.2` and `moondream`; faster-whisper `tiny` and `base` models downloaded.
- Real-model numbers in the lessons were measured on this machine and are dated in the text.
  They will differ on other hardware.
