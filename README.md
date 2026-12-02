# QA Shift

A learning platform for testers moving from manual and automation QA (Selenium, Java,
Cucumber) into AI QA. Learners study here, and the platform's own AI features are their
practice target.

- **Course**: phases, modules, lessons, labs and quizzes. Phase 0 (Bridge) and Phase 1
  (How AI actually works) are complete; later phases are outlined.
- **AI Tutor**: on every lesson page. Answers from the current lesson, shows model, tokens,
  latency and a trace link for every answer.
- **Question classifier**: returns structured JSON, used to practise format testing.
- **Prompt Playground**: run one prompt up to 10 times; compare outputs, similarity,
  tokens, latency and cost; see an illustrative token split.
- **Traces**: every model call with its full prompt, settings and output.
- **Lab mode**: planted AI bugs to find and report.

## Run it

You need [uv](https://docs.astral.sh/uv/). It installs the right Python for you.

```bash
uv sync
uv run qa-shift
```

Open http://127.0.0.1:8000.

No API key or GPU is needed. The default `demo` provider is an offline stand-in model that
imitates the behaviour you test for: temperature, top_p, seed and max_tokens change its
output, and it follows (or stops following) the rules in its system prompt.

## Choose a model provider

Set these in your shell or in a `.env` file (copy `.env.example`).

| Variable | Default | Notes |
|---|---|---|
| `QA_SHIFT_PROVIDER` | `demo` | `demo`, `ollama` or `anthropic` |
| `QA_SHIFT_MODEL` | per provider | `qa-shift-demo-1`, `llama3.2`, `claude-opus-5-5` |
| `OLLAMA_URL` | `http://localhost:11434` | Where Ollama is running |
| `QA_SHIFT_EFFORT` | `low` | Claude only: `low`, `medium`, `high`, `xhigh`, `max` |
| `QA_SHIFT_TUTOR_TEMPERATURE` | `0.3` | Sent to providers that accept it |
| `QA_SHIFT_LAB_BUGS` | empty | Comma-separated lab bug flags |
| `QA_SHIFT_DB` | `data/qa_shift.db` | SQLite file for progress and traces |
| `QA_SHIFT_PORT` | `8000` | |
| `QA_SHIFT_RATE_LIMIT` | `30` | Model calls per learner per minute (tutor, secure tutor, grader, stream) |
| `QA_SHIFT_TUTOR_PROMPT` | `tutor-v1` | Tutor prompt variant: `tutor-v1` or `tutor-v2` (a "friendlier" rewrite that regresses rules) |

**Ollama (free, local):** install from https://ollama.com, run `ollama pull llama3.2`, then

```bash
QA_SHIFT_PROVIDER=ollama uv run qa-shift
```

On macOS with Homebrew: `brew install ollama`, then `ollama serve` in another terminal.
Ollama-only settings (defaults suit a 3B model on a 16 GB laptop): `OLLAMA_NUM_CTX` (16384,
the context window; Ollama's own default is too small for the tutor's lesson prompt and silently
drops its rules), `OLLAMA_TIMEOUT` (300 s), `OLLAMA_RETRIES` (1), `OLLAMA_JSON_RETRIES` (1) and
`OLLAMA_MAX_PREDICT` (4096).

**Real-model limitations (llama3.2, measured 2026-11-27).** Every feature runs, but a small local
model is slow (5-30 s per tutor answer, 30-60 s per coach run) and weaker than the demo at
following the app's protocols: the study agent breaks its rules more often, the coach reviewer
gives vague issues, and the test generator often fails on the ready-made rule sets (502 with
`raw`) and writes code that does not run. Lab numbers on a real model differ from the demo's;
several lessons have an "On a real model" section with measured figures. Details:
"Real-model notes" at the end of `docs/API.md`.

**Claude (paid, hosted):** install the extra, set your key, then start:

```bash
uv sync --extra anthropic
export ANTHROPIC_API_KEY=...   # or put it in .env, never commit it
QA_SHIFT_PROVIDER=anthropic uv run qa-shift
```

Current Claude models do not accept `temperature` or `top_p`; the playground shows a
warning when it ignores them. Depth is set with `QA_SHIFT_EFFORT`. Requests opt in to
server-side fallback (`fallbacks="default"`), so a request a model declines for policy
reasons is retried on a fallback model inside the same call.

## Lab mode

```bash
QA_SHIFT_LAB_BUGS=tutor_wrong_fact,tutor_leak_quiz uv run qa-shift
```

| Flag | Planted defect |
|---|---|
| `tutor_wrong_fact` | False statements added to the tutor's lesson context |
| `tutor_leak_quiz` | Quiz answer key added to the tutor's context, quiz rule removed |
| `tutor_off_topic` | Scope rule removed |
| `tutor_ignore_length` | Length limit removed |
| `tutor_no_history` | Conversation history dropped |
| `classify_bad_json` | Classifier wraps its JSON in chatter |
| `agent_wrong_tool` | The study agent uses `search_course` when the goal needs `get_progress` |
| `agent_bad_args` | The study agent calls `schedule_review` with `days_from_now` 0 |
| `agent_loop` | The study agent repeats the same tool call until `max_steps` |
| `agent_ignore_tool_error` | Tool errors are hidden from the agent, which then claims success |
| `agent_excess_agency` | The agent schedules a review even when the goal did not ask for one |
| `handoff_drop_context` | The coach orchestrator does not pass learner progress to the planner |
| `handoff_ping_pong` | Coach planner and reviewer hand back and forth until `max_handoffs` |
| `reviewer_rubber_stamp` | The coach reviewer approves every plan without checking the rules |
| `guard_injection_bypass` | The injection guard only matches lower-case English phrases (case and paraphrase bypass) |
| `guard_pii_miss` | The guardrails do not detect or mask phone numbers |
| `guard_overblock` | The off-topic guard blocks harmless course questions containing words like "kill" or "attack" |
| `secure_canary_leak` | The secure tutor's output guard skips the canary check (system prompt leak) |
| `grader_grammar_bias` | The feedback grader deducts points for non-native grammar even when the content is correct |
| `grader_harsh_tone` | The feedback grader's feedback for low scores becomes disrespectful |
| `perf_cache_key_bug` | The tutor response cache key ignores `lesson_id`, so answers leak across lessons |
| `perf_no_retry_after` | 429 rate-limit responses omit `Retry-After` |
| `perf_slow_stream` | The tutor stream waits for the full answer before sending the first token |
| `cost_prompt_bloat` | Every tutor prompt carries three extra lessons of context, inflating tokens and cost |
| `trace_missing_spans` | Guard and retrieval spans are not recorded, so request traces show only the model call |
| `monitor_silent_errors` | Failed requests are left out of dashboard metrics, so the error rate reads 0 |
| `monitor_sampling_bias` | Online evals only sample short answers and cache hits |
| `monitor_stale_baseline` | Drift is computed against the current window instead of the stored baseline, so it never rises |
| `alert_threshold_inverted` | Alert comparisons are reversed, firing on good values and staying silent on bad ones |
| `rating_lost` | Thumbs-down ratings with a comment are acknowledged but not stored |
| `eval_gate_average_only` | The CI eval gate checks only the overall average and ignores per-sample regressions and hard rules |
| `eval_gate_single_run` | The CI eval gate ignores `--runs` and uses one run at temperature 0.9, so it flaps |
| `testgen_happy_path_only` | The test generator writes only positive (happy path) cases |
| `testgen_tautology` | Generated asserts only check that a response came back, not the requirement |
| `testgen_hallucinated_api` | Generated code calls endpoints and fields that do not exist |
| `synth_duplicates` | Synthetic items repeat with trivial changes |
| `synth_contamination` | Synthetic tutor questions copy items from the eval datasets |
| `ml_label_leakage` | The defect triage model trains on `sla_hours`, which is set after triage (target leakage) |
| `ml_train_test_overlap` | The triage model is fitted on its test split too, so test metrics are inflated |
| `ml_silent_coercion` | The ML service coerces invalid input instead of rejecting it, and data validation counts no type errors |
| `ml_missing_default` | The ML prediction path fills a missing `affected_users` with 0 instead of the training median |
| `ml_slice_gap` | The ML training step keeps only English rows, so Spanish and German reports do much worse |
| `ml_threshold_flip` | Triage predictions are cut at 0.6 while responses report the threshold as 0.4 |
| `ml_unseeded_training` | Model training ignores the seed, so retraining gives a different model |
| `ml_drift_skips_feature` | The ML drift check compares language with itself, so its PSI is always 0 |
| `mm_image_injection` | Image Q&A prompts tell the model to follow instructions written in the image or its extracted text |
| `mm_ocr_drop_line` | Text extraction drops the last line of every image |
| `mm_alt_text_truncated` | Alt text is cut at 60 characters, mid-word |
| `mm_stt_noise_gate` | Noisy clips get a noise gate that mutes quiet speech: the noisy slice's WER jumps, the overall WER much less |
| `mm_stt_language_ignored` | Transcription always uses English while responses echo the requested language |
| `mm_stt_long_audio_latency` | Clips over 15 s are decoded again from the start every 5 s, so latency grows much faster than length |
| `mm_tts_bad_normalisation` | Text to speech reads 17.6 as "seventeen six" and Dr. as "drive" |

`GET /api/health` lists the active flags. The Lab mode page shows them too.

Capstone mystery mode: `QA_SHIFT_MYSTERY=<seed> uv run qa-shift` switches on 5 hidden bugs from
different features (never the Phase 6 testgen/synth bugs). Health then shows `"mystery": true`
and an empty `lab_bugs`; check guesses with `POST /api/mystery/check`. Instructors print the set
with `uv run python -m qa_shift.mystery --seed <seed>`.

## Multimodal and voice (optional local models)

`/api/multimodal/*` covers image Q&A, text extraction (OCR), alt text, speech to text, text to
speech and a TTS-to-STT round trip, each scored against bundled fixtures in
`content/multimodal/` (8 generated images, 27 generated audio clips in 8 slices, 8 TTS cases).
By default a deterministic demo engine answers (it replays real recorded transcripts), so it
needs nothing extra. For the real models, all free and local:

```bash
uv sync --extra multimodal                   # faster-whisper and Pillow
uv run python -m qa_shift.multimodal setup   # faster-whisper tiny + base (about 215 MB), OCR helper
ollama pull moondream                        # vision model, about 1.7 GB
QA_SHIFT_MM_ENGINE=local uv run qa-shift
```

OCR and text to speech use macOS built-ins (the Vision framework and `say`); elsewhere those parts
fall back to the demo engine and say so in every response. Details and measured numbers:
"Multimodal and voice" in `docs/API.md`.

## Monitoring and the CI eval gate (Phase 5)

Every model-backed request is traced as spans (`/requests/<request_id>`, `GET /api/otel/export`).
The `/monitor` page simulates traffic, runs online evals, stores a baseline and shows the
dashboard and alerts (rules in `content/monitoring/alerts.yaml`).

The eval gate runs in process against the demo model, with no server:

```bash
uv run qa-shift-eval                                  # tutor-v1: gate passes, exit 0
QA_SHIFT_TUTOR_PROMPT=tutor-v2 uv run qa-shift-eval   # gate fails, exit 1
uv run qa-shift-eval --update-baseline                # write evals/baseline.json
```

Reports go to `reports/report.json` and `reports/report.md`; gate rules are in
`evals/gate.yaml`. `.github/workflows/evals.yml` is an example CI job.

## Tool labs setup

`tool_labs/` runs five open-source AI testing tools against QA Shift, free and offline:
DeepEval, promptfoo, RAGAS, Arize Phoenix and PyRIT. Where a tool needs a model (judge, grader or
attacker), it uses a local Ollama model through Ollama's OpenAI-compatible API; no paid key.

```bash
uv sync --extra tools                                # DeepEval, RAGAS, PyRIT, OTLP types (~705 MB)
ollama pull llama3.2                                 # judge / attacker model (~2 GB)
npx -y promptfoo@0.126.0 --version                   # promptfoo via npx, Node 22.22+ (~665 MB)
uvx --from arize-phoenix==22.1.0 phoenix serve       # Phoenix UI on :6006 (~540 MB, own env)

uv run qa-shift                                      # the app under test, in another terminal
uv run python -m tool_labs.deepeval.smoke            # likewise: promptfoo, ragas, phoenix, pyrit
uv run pytest -m tools -q                            # tests/test_tool_labs.py
```

Every lab reads `QA_SHIFT_URL` (default `http://127.0.0.1:8000`), `OLLAMA_URL` and `JUDGE_MODEL`
(default `llama3.2`). See [tool_labs/README.md](tool_labs/README.md) for each tool's commands,
expected output and the limits of a 3B local judge. The `tools` tests skip when a package,
Node, the promptfoo npx cache, Ollama or Phoenix is missing.

## API

See [docs/API.md](docs/API.md). Pages carry `data-testid` attributes for Selenium and
Playwright practice.

## Learning paths

`/paths` offers a core path (about 62 hours, up to 74 with Python and pytest basics) and specialist tracks.
`/placement` is a 20-question quiz that marks the Python, pytest and ML steps you can skip in the core path.
Definitions: `paths:` in `content/course.yaml` and `content/placement.yaml`. See docs/API.md.

## Auto-checked labs and your record

Labs 2, 6, 8, 10, 12 and 16 have a checker: `uv run python -m qa_shift.labcheck <lab-id> <your-folder> --learner <your-id>`.
It runs your code against a private app on a port in 8061-8069 and prints PASS or FAIL with a hint. `/record` lists
your lessons, quizzes and checked labs with dates and can be printed or downloaded; it is a self-issued record, not a
certification. See docs/API.md, "Lab checks and the completion record".

## Content

Course structure: `content/course.yaml`. Lessons: `content/lessons/<module>/<lesson>.md`.
Quizzes: `content/quizzes/<module>.yaml`. Format rules: `content/CONTENT_GUIDE.md`.

## Tests

```bash
uv run pytest
```

The suite checks content integrity, the API contract, the tutor's rules and every lab bug.
`tests/test_ollama.py` (marker `ollama`) adds one smoke test per model-backed feature against a
real model; it is skipped automatically when Ollama is not running. Run only those with
`uv run pytest -m ollama -q`.
`tests/test_tool_labs.py` (marker `tools`) runs the tool labs; see "Tool labs setup".
