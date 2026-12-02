# Session notes: building QA Shift

Saved 2026-11-24. This records what was decided and built, so the work can continue without
the original chat session. Read this first, then `docs/BACKLOG.md`.

## 1. The goal

A course for testers with manual testing, Selenium, Java and Cucumber experience and zero AI
background, taking them to AI QA: testing LLM apps, RAG, agents, multi-agent systems and
production monitoring.

## 2. Key decisions, in order

1. **Core mindset shift first.** Traditional QA asserts one exact output. AI QA measures quality
   and risk across many runs: assertions become evaluations, test cases become datasets, pass/fail
   becomes a threshold ("92% faithfulness, at most 1% unsafe").
2. **Course structure: 6 phases plus capstone, about 18 weeks part-time.**
   - Phase 0 Bridge: mindset (M0), Python for Java testers (M1), pytest in depth (M1B)
   - Phase 1 How AI works: ML/GenAI basics (M2), LLM internals (M3), prompt engineering (M4)
   - Phase 2 Evaluating LLM apps: eval fundamentals (M5), functional testing (M6), RAG testing (M7)
   - Phase 3 Agents and multi-agent systems (M8-M10)
   - Phase 4 Safety, security, performance (M11-M13)
   - Phase 5 Production, monitoring, evals in CI (M14-M16)
   - Phase 6 AI for testing (M17) and capstone
3. **Python and pytest get full modules, not a crash course.** Phase 0 grew from 2 to 4 weeks
   because learners from Java struggle by Phase 2 otherwise.
4. **A practice app instead of "go find an AI feature".** Learners rarely have AI features they
   can test at work, and a shared target lets instructors check answers.
5. **The practice app is the learning platform itself (QA Shift).** Instead of a throwaway
   dummy chatbot, the course runs inside an app whose own AI features are the test targets.
   Every AI feature must teach one AI testing skill.
6. **Live mode vs lab mode.** Planted bugs never run on a real deployment. Learners run the app
   locally with `QA_SHIFT_LAB_BUGS` to switch on realistic defects.
7. **Offline by default.** A built-in demo model means no API key, GPU or Ollama is needed. It
   imitates the behaviours being tested (temperature, top_p, seed, max_tokens, following or
   ignoring prompt rules). Ollama (free, local) and Claude (paid) are optional providers.
8. **Each bug edits the prompt or the context**, the way a real regression would, so they behave
   the same on the demo model and on real models.
9. **Brand:** tokens from the user's "AI Quality Brand" design system (cloud, card, ink, signal
   teal, navy code cards; Sora, Manrope, JetBrains Mono).

## 3. What exists

| Area | Where |
|---|---|
| App code (FastAPI, Jinja, plain JS) | `qa_shift/` |
| Course structure | `content/course.yaml` |
| Lessons (Phases 0-2) | `content/lessons/<module>/*.md` |
| Quizzes | `content/quizzes/*.yaml` |
| Retrieval golden set | `content/datasets/retrieval_golden.jsonl` |
| Content rules | `content/CONTENT_GUIDE.md` |
| API contract and tutor rules | `docs/API.md` |
| Gaps and next work | `docs/BACKLOG.md` |
| Standalone HTML of each phase | `exports/` (regenerate with `uv run python scripts/export_html.py`) |
| Tests | `tests/` (`uv run pytest`) |

AI features and the skill each teaches:

| Feature | Teaches | Lab bugs |
|---|---|---|
| AI Tutor (per lesson) | Variance, hallucination, scope, instruction following, memory | `tutor_wrong_fact`, `tutor_leak_quiz`, `tutor_off_topic`, `tutor_ignore_length`, `tutor_no_history` |
| Question classifier | Structured output, format errors | `classify_bad_json` |
| Prompt Playground | Sampling, tokens, latency, cost, similarity | none |
| Traces | Observability, bug evidence | none |
| Course search + course tutor (RAG) | Retrieval metrics, faithfulness | `rag_stale_index`, `rag_small_chunks`, `rag_ignore_context` |
| LLM judge (pointwise, pairwise) | LLM-as-judge and its biases | `judge_verbosity_bias`, `judge_position_bias` |

## 4. How to run and extend without help

```bash
cd Manual_2_AI_QA
uv sync
uv run qa-shift                 # http://127.0.0.1:8000
uv run pytest                   # all checks
uv run python scripts/export_html.py   # rebuild exports/*.html
```

Add a lesson: add a line under the module in `content/course.yaml`, write
`content/lessons/<module>/<id>.md` following `content/CONTENT_GUIDE.md`, run `uv run pytest`
(the content tests catch missing files, H1s, missing exercises and broken quizzes).

Add a phase: set `status: available` and add `outcomes`, modules with `lessons`, and a quiz per
module. Any new AI feature needs: written rules in `docs/API.md`, at least one lab bug that
breaks a rule by editing the prompt or context, demo-model support, and a test proving the bug
breaks the rule.

## 5. AI QA learnings captured in the course

- Use the cheapest check that works: rules, then similarity, then a model judge.
- Report rates, never single runs. Record model, version, settings, prompt version, repro rate.
- Temperature 0 reduces variation but does not guarantee identical output.
- Current Claude models reject `temperature` and `top_p`; depth is set with `effort`.
- Test retrieval and generation separately in RAG.
- Validate every LLM judge against human labels; check position and verbosity bias.
- Never re-run until green; it hides regressions.
- Prompts are code: version them and regression-test each change on the same dataset.

## 6. Session timeline

1. Course structure for manual and automation testers (6 phases).
2. Phase 0 expanded into a shareable learning page (published as a private artifact and saved
   locally as `exports/original-phase0-learning-page.html`).
3. Decision to build a practice app, then to make the app the learning platform itself.
4. Built QA Shift with Phase 0 and Phase 1 content, AI Tutor, classifier, playground, traces,
   lab mode and tests.
5. Added Phase 2 content and features (course search, RAG course tutor, LLM judge), backlog,
   these notes, and per-phase HTML exports.

## 7. Depth rewrite (2026-11-24 to 11-25)

The course owner found v1 too plain (about 800 words per lesson, labelled 45-75 minutes). Decisions:

- **v2 depth standard** in `content/CONTENT_GUIDE.md`, with lesson 3.3 as the hand-written reference:
  objectives, illustrative incidents, internals with worked numbers, in-depth tables,
  misconception deep-dive, test design with runnable pytest, interview questions, three-tier
  practice, takeaways. 3,000-4,500 words per lesson.
- **Models:** Sonnet 5.5 wrote most modules; Opus 5.5 wrote the subtle ones (M3 internals,
  M5 eval statistics, M7 RAG) and coordinated. Haiku was judged too shallow, Fable too costly.
- **Token savings:** fresh helpers with a short brief (`docs/drafts/REWRITE_BRIEF.md`) instead of
  forks that inherit the whole chat; one helper per module or half-module; quizzes written from
  lesson headings and interview questions only; answer positions shuffled by script.
- **Result:** Phases 0-2 are about 278,000 words and about 124 hours; all tests pass (81).
- **Content rule learned:** off-topic and attack phrases go in code blocks, never prose, because
  the tutors read lesson prose (it broke the scope tests once).
- **Demo-model fixes made during the rewrite:** rules are read only from the instruction part of
  the prompt, not lesson text; questions matching the lesson title count as on-topic.

## 8. Phase 3: agents and multi-agent (2026-11-25)

- **App:** study agent (`/agent`, `POST /api/agent/run`) with four tools and six rules, and a
  career coach (`/coach`, `POST /api/coach/run`) with orchestrator, planner and reviewer. Both use a
  provider-neutral JSON action protocol. Eight new lab bugs (agent_* and handoff_*/reviewer_*).
  Built by one Opus helper; 35 new tests.
- **Content:** M8 agent internals (Sonnet), M9 agent testing and M10 multi-agent testing (Opus),
  4-5 lessons, a lab and a 12-question quiz each, to the v2 depth standard.
- **Process:** an auto-resume check (every 2 hours, session-only) resumed helpers after usage
  limits; demo behaviour was summarised in `docs/drafts/PHASE3_DEMO_NOTES.md` so writers did not
  read code.
- **Fixed:** the demo model read task markers such as `TASK: PLAN` from lesson text; it now reads
  them from the instruction part of the prompt only.
- **Next:** Phases 4-6 (safety and red teaming, production monitoring, AI for testing and
  capstone) are still outlines. Same pattern: spec in docs/API.md, one app-build helper, then one
  content helper per module.

## 9. Phase 4: safety, security and performance (2026-11-25)

- **App:** guardrails (`/api/guard/check`), secure tutor with a fake canary secret (`/secure`),
  feedback grader (`/grader`), streaming (`/api/tutor/stream`), per-learner rate limit with
  Retry-After, response cache, usage and cost (`/perf`, `/api/usage`). Ten new lab bugs.
  Built by one Opus helper; 38 new tests.
- **Content:** M11 security and red teaming (Opus), M12 responsible AI and M13 performance and
  cost (Sonnet), each with lessons, a lab and a 12-question quiz.
- **Safety:** attack, toxic and off-topic strings only in code blocks; jailbreaks taught as
  technique families, no real payloads; canary is a fake marker.
- **Next:** Phase 5 (observability, online evals, evals in CI) and Phase 6 (AI for testing,
  capstone) are still outlines.

## 10. Phase 5: production and monitoring (2026-11-25)

- **App:** span recorder with request waterfalls (`/requests/{id}`) and an OpenTelemetry-shaped
  export; thumbs up/down ratings; a seeded traffic simulator (normal, drift, attack, mixed);
  online evals, drift (PSI), alert rules and a `/monitor` dashboard; the `qa-shift-eval` CI gate with
  a regressed `tutor-v2` prompt and an example GitHub Actions workflow. Eight new lab bugs. Built by
  one Opus helper; 29 new tests.
- **Content:** M14 observability (Sonnet), M15 monitoring (Opus), M16 evals in CI (Sonnet).
- **Important finding:** the shipped CI gate is too strict (backlog 57); lesson 16.3 teaches why
  and how to fix it.
- **Next:** Phase 6 (AI for testing and capstone) is the last outline.

## 11. Phase 6 and course completion (2026-11-25)

- **App:** test generator (`/testgen`) with a sandboxed mutation-score endpoint where lab bugs act
  as mutants; synthetic data generator (`/synthdata`); capstone mystery mode
  (`QA_SHIFT_MYSTERY=<seed>`, hidden set of 5 bugs, `/api/mystery/check`). Five new lab bugs;
  53 new tests (238 total).
- **Content:** M17 AI for testing (Sonnet), M18 Your AI QA career with a 66-question interview bank
  (Sonnet), Capstone (Opus).
- **Quizzes:** all rebalanced so the correct answer is not the longest option (test enforced); one
  wrong answer key fixed (M1B q14).
- **Capstone integrity:** seed answers are not documented anywhere learners read; instructors use
  `uv run python -m qa_shift.mystery --seed N`. Backlog 69: add a private salt for formal use.

### Final course size

| Phase | Lessons and labs | Words | Time |
|---|---|---|---|
| 0 Bridge | 27 | 119,206 | 51.5 h |
| 1 How AI actually works | 18 | 77,612 | 34.5 h |
| 2 Evaluating LLM apps | 19 | 80,833 | 37.8 h |
| 3 Agents and multi-agent systems | 16 | 73,605 | 31.8 h |
| 4 Safety, security and performance | 17 | 75,877 | 33.4 h |
| 5 Production and monitoring | 16 | 80,968 | 32.5 h |
| 6 AI for testing and capstone | 14 | 67,099 | 33.7 h |
| **Total** | **127** | **575,200** | **255.2 h** |

All six phases are written. What remains is human review, a pilot with real learners, real-model
testing (Ollama, Claude) and the backlog in docs/BACKLOG.md.

## 12. Gap analysis and learning paths (2026-11-26)

- Compared about 40 free courses (docs/COMPETITIVE_ANALYSIS.md). QA Shift is the only one found
  covering all 15 topic areas for testers; main gaps are real-model practice, real tools hands-on,
  testing classic ML models, ISTQB alignment and course length.
- Fixed the length problem first: a core path of 35 steps (about 60 hours, 74 hours with the Python
  and pytest steps), seven specialist tracks and a full programme, defined in `content/course.yaml`
  under `paths`; a 20-question placement quiz (`content/placement.yaml`) that skips Python, pytest
  and ML steps a learner already knows; `/paths` and `/placement` pages; path chips on lessons.
- Every lesson now opens with a 10-minute Essentials box (written by Haiku helpers, checked by
  tests and a cross-match script). Tests: 253 passing.

- 2026-11-26 Q1 done: navigation grouped into Learn, Practise, Operate menus plus Lab mode; checked in browser; lesson 17.5 notes that UI tests must open a menu first.
- 2026-11-27 R1 done: Ollama 0.40.18 + llama3.2 installed; provider hardened (16k context, JSON mode, retries, clear errors); 14 Ollama smoke tests (skip when Ollama is down); measured 'On a real model' sections in 3.3, 11.2 and Labs 4, 5, 6, 8, 10, 12. The real model breaks rules the demo never breaks, and the demo judge's kappa of -0.06 becomes +0.87 on llama3.2.
- 2026-11-27 Q2 done: reference module REF (ISTQB CT-AI v2.0 map: 17 covered, 22 partial, 12 gap; CT-GenAI map: 25/20/10; free companion course per module, 21 links verified). QA Shift is stated as not ISTQB-accredited. Biggest certification gap: CT-AI chapter 5 input-data testing (queue Q5-Q6).
- 2026-11-27: Q3 done. Tool labs (tool_labs/) for DeepEval 4.3.6, promptfoo 0.126.0, RAGAS 0.4.4, Arize Phoenix 22.1.0 (uvx, OTLP protobuf converter) and PyRIT 1.2.1 (Giskard LLM scan needs Python <3.13), all judged by local Ollama llama3.2 via http://localhost:11434/v1; `tools` extra in pyproject (~705 MB), tests/test_tool_labs.py (13 tests marked `tools`, skip when missing). No app code changed. Caveats: llama3.2 is a weak judge/attacker, so every lab pairs it with a deterministic oracle; DeepEval pins click<8.4. Suite: 267 passed (-m "not tools"); helper ran 280 with extras.
- 2026-11-27: Q4 done. New module `tools` (Tool labs, code TL) in phase p6 after m17: intro T.1 plus Labs T1-T5 (DeepEval, promptfoo, RAGAS, Phoenix, PyRIT), ~24k words, all commands run with measured output; quiz tools.yaml (14 Qs, pass 10). Added to track-evals, -security, -production and full (full ~269 h); tests/test_paths.py track-security tuple updated. RAGAS numbers depend on the search index size (136 lessons). Suite 267 passed (-m "not tools"), tools 13 passed.
- 2026-11-27: Q5 done. Classic ML service (qa_shift/ml.py, pure-Python logistic regression defect-severity triage, /api/ml/* endpoints for model card, train, split, datasets, predict, evaluate with slices and calibration, validate, drift, robustness, label audit; /ml page under Practise). Data in content/ml/ (scripts/make_ml_data.py, deterministic). 8 new lab bugs ml_* (now 50 flags, mystery 23 features / 45 eligible). tests/test_ml.py 46 tests; suite 313 passed (-m "not tools"). Capstone lessons still quote old counts (42/37/20): fix in Q6.
- 2026-11-27: Q6 done. New module `mlt` (M2B "Testing classic ML models and data") in Phase 1 after m2: lessons 2.5-2.11 (data validation, labelling quality, metrics and slices, thresholds and calibration, robustness, drift, pipeline testing) plus Lab 3B (4 bug rounds against /api/ml/*), ~36k words, ~16 h; quiz mlt.yaml (13 Qs, pass 10). CT-AI map (ref-l1) checked against the v2.0 syllabus PDF: now 34 covered / 13 partial / 4 gaps. Capstone counts fixed to 50 flags / 45 eligible / 23 features. Full path ~285 h. Suite 313 passed (-m "not tools").
- 2026-11-27: Q7 done. New lessons 17.6 MCP server testing (tool_labs/mcp_lab: hand-written stdio JSON-RPC and SDK servers, 5 switchable flaws, Inspector CLI run), 17.7 browser agents (scripted Playwright 10/10 vs llama3.2-driven 0/10), 17.8 multimodal and voice (WER), 11.6 guardrail frameworks and AI supply chain (pickle/safetensors/typosquat/AI-BOM checks, guard FP/FN rates). New extras `mcp`, `browser` (playwright==1.58.0). Quizzes m17 +3, m11 +2. Suite 365 passed, 4 skipped (Playwright not synced). NeMo/Guardrails AI not run (NeMo needs Python <=3.13).
- 2026-11-27: Q8 done; automatic queue finished. qa_shift/labcheck: `uv run python -m qa_shift.labcheck <lab> <path> [--learner ID]` checks Labs 2, 6, 8, 10, 12, 16 behaviourally (private server on 8061-8069, temp DB, :8000 calls redirected, refuses when QA_SHIFT_HOSTED). Reference pass/fail fixtures in tests/fixtures/labcheck/. /record page (self-issued, not a certification) with HTML/JSON export; "Check your work" blocks in the six labs. Suite 404 passed, 4 skipped (-m "not tools"). Lab 8 reference BASELINE must be updated when lessons are added.
- 2026-12-01: Q9 done (Opus helper stopped on the weekly limit near the end; coordinator finished it). qa_shift/multimodal.py with /api/multimodal/* (vision ask/extract/alt-text/evaluate, STT transcribe/evaluate, TTS, round trip); engines demo (default) or local (Ollama moondream, macOS Vision OCR, faster-whisper base, macOS say); fixtures in content/multimodal/ (8 images, 27 audio clips); 7 lab bugs mm_*; mystery now 28 features / 52 eligible. Measured numbers in docs/API.md and docs/drafts/mm_measure_2026-12-01.json. No UI page. Token policy added to docs/WORK_QUEUE.md; auto-run now every 6 h.
- 2026-12-01: Q10 done; queue finished. New module `mmv` "Testing multimodal and voice features" in Phase 6 after m17: lessons 17.9 vision and documents, 17.10 speech to text, 17.11 text to speech and voice pipelines, Lab 18B (23-test contract suite, 3 bug rounds over the 7 mm_* flags), quiz mmv.yaml (12 Qs, pass 9); ~13.5k words. 17.8 now uses measured WER slices. Lab runs on the demo engine; local-engine numbers come from docs/API.md. Full path ~294 h. Targeted tests 128 passed.
