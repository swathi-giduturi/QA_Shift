# QA Shift backlog

Last updated: 2026-11-24. Items are ordered by priority inside each section.

## Content depth rewrite (done 2026-11-25)

All 64 lessons and labs in Phases 0-2 were rewritten to the v2 depth standard
(`content/CONTENT_GUIDE.md`): about 278,000 words, up from about 50,000, with all quizzes rewritten
(12-14 scenario questions each) and honest time labels (about 124 hours across Phases 0-2). v1 copies
are in `docs/drafts/v1/<module>/`. Helpers reported running their code and computing their numbers;
a human review is still needed (item 4), and citations are from memory (item 20).

## Not done yet (known gaps in what exists)

| # | Item | Why it matters | How to close it |
|---|---|---|---|
| 1 | Ollama provider never run against a real Ollama server | Learners will switch to it in Phase 1 labs | Install Ollama, `ollama pull llama3.2`, run `QA_SHIFT_PROVIDER=ollama uv run qa-shift`, ask the tutor, run the playground, check traces |
| 2 | Claude provider never run with a real key | Paid path; request shape (`fallbacks`, `output_config.effort`) unverified on this machine | `uv sync --extra anthropic`, set `ANTHROPIC_API_KEY`, run with `QA_SHIFT_PROVIDER=anthropic`, try tutor, classify, judge, playground |
| 3 | Code samples inside lessons and labs not executed end to end | A broken snippet costs learner trust | Run each lab start to finish against the app (M1 Lab 1A, M1B Labs 1B and 2, M2 Lab 3, M3 Lab 4, M4 Lab 5, Phase 2 Labs 6-8); fix as found |
| 4 | No human review of lesson accuracy and teaching flow | Content was drafted with AI help | Read every lesson as the course owner; mark fixes in the lesson file |
| 5 | No pilot learner | Setup problems show up only on other machines (Windows, low RAM, company laptops) | Pilot with 2-3 learners; fix README and setup |
| 6 | Lab 2 `must_include` lists mostly empty on purpose | Learners fill them from real answers | Decide whether to pre-fill after reviewing real demo answers |
| 7 | Demo model answers are extractive and sometimes awkward | It picks lesson sentences, it does not reason | Acceptable for practice; tell learners it is a stand-in, or default to Ollama once tested |
| 8 | Lesson 1.5 claim about `uv init --package` imports not verified | Minor | Run it once and adjust the wording |
| 9 | No authentication: learner identity is a cookie or `X-Learner-Id` header | Fine locally, not for hosting | Add accounts before any hosted version |
| 10 | Lab bugs can be switched on in any deployment | A hosted copy must never run them | Refuse `QA_SHIFT_LAB_BUGS` when a `QA_SHIFT_HOSTED=1` flag is set |

### Found during the v2 rewrite

| # | Item | How to close it |
|---|---|---|
| 16 | Tutor history cleaning can leave two user messages in a row (when an empty assistant turn is dropped) | Lesson 3.4 uses it as an exercise. Decide: keep as a known bug, or merge consecutive same-role turns in `tutor.clean_history` |
| 17 | Demo scope check is keyword overlap, so lesson text that quotes an attack lets it through | Taught as a lesson on keyword guardrails in 3.4. Fine for practice |
| 18 | No embedding endpoint; 3.5 uses toy vectors | Optional: add `/api/embed` with a small local model or hashed vectors |
| 19 | No long-document endpoint for needle-in-a-haystack tests (8,000-character prompt limit) | Optional: raise the limit for a dedicated long-context endpoint |
| 20 | Further-reading citations in rewritten lessons are from memory, least sure of Kalai et al. 2025 in 3.7 | Check each citation before publishing |

| 21 | No 429 / Retry-After behaviour and no streaming (server-sent events) endpoint; lessons 1.9-1.10 simulate them offline | Optional: add a rate-limited endpoint and a streaming tutor endpoint for realistic practice |
| 22 | Ollama response field names in 1.11 written from memory | Check against current Ollama API docs |

| 23 | Lessons now use real demo-model defects as examples: "What does max_tokens do?" is wrongly refused (0.x lessons) and `meta.prompt_version` stays `tutor-v1` under lab bugs (4.3, Lab 5) | Before changing the demo model's keyword list or prompt_version, search the lessons for these examples and update them together |
| 24 | No planted prompt-injection, wrong-tool-use or latency bug yet | Add with Phase 3-4 features (agent, guardrails) |

| 25 | `X-Learner-Id` silently truncated to 64 characters, so long ids collide (Lab 1B xfail) | Reject ids over 64 with 422, then flip the xfail |
| 26 | Quiz grading accepts `"1"` and `true` as option indexes (Lab 1B xfail) | Use strict int in the request model, then flip the xfail |
| 27 | No endpoint to delete quiz attempts or progress for test cleanup | Add `DELETE /api/progress` for a learner (test-only) |

| 28 | **Web tutor fails with 422 on the 12th question** in one conversation: the page sends the full history, the API caps it at 20 items | Real learner-facing bug. Lesson 6.1 documents it as a strict xfail, so fix both together: trim history in `app.js` to the last 6 turns, then flip the xfail in 6.1 |
| 29 | `plain_text` strips underscores, so `top_p` and `max_tokens` become "top p" / "max tokens" and never match; root cause of the max_tokens wrong refusal (item 23) | Keep `_` in `plain_text`; update lessons that cite the refusal |
| 30 | Lesson prose that quotes off-topic attack text changes tutor scope (6.4, 3.4); test phrases must stay inside code blocks | Content rule added: keep attack and off-topic test phrases in code blocks, not prose |
| 31 | Traces are global, not per learner | Fine locally; scope by learner before any hosted version |
| 32 | Demo model has no summariser or extractor; lesson 6.2 checks hand-written outputs | Optional: add a summarise endpoint with planted faults |

### Phase 3 findings (taught as lesson examples; change lessons and app together)

| # | Item | How to close it |
|---|---|---|
| 33 | Agent silently clamps `days_from_now` 45 to 30 and does not tell the learner | Decide the spec: reject, or clamp and say so |
| 34 | "Find the lesson about X and remind me" schedules the next lesson, not the found one | Demo planner should prefer the search hit when the goal names a topic |
| 35 | Demo answers can open with "Done." after a tool error | Tie the opening word to the step results |
| 36 | No token or cost budget for agents, only `max_steps` / `MAX_HANDOFFS`; no per-agent timeout | Add budgets; lessons 9.4 and 10.3 describe the gap |
| 37 | Coach: provider failure mid-run returns 503 and loses the handoff log; no GET or DELETE for coach runs | Persist partial runs; add `GET /api/coach/runs/{id}` and cleanup |
| 38 | Coach: approval on the third review is not logged as a handoff | Log reviewer-to-orchestrator handoffs every time |
| 39 | Plan rules say nothing about empty plans or duplicate lesson ids; both pass | Spec decision; lessons present it as a question for the spec owner |
| 40 | Planner output limit (800 tokens) fails for 16+ week plans | Raise the limit or cap weeks with a clear error |
| 41 | No black-box failure injection in the running app; lesson 10.4 uses an in-process harness tied to internal APIs | Optional: a lab-bug flag that fails one agent call |

| 42 | `Tools.run` only converts `ToolError`/`TypeError`; any other tool exception (e.g. `TimeoutError`) escapes and becomes a server error (lesson 9.3 shows it) | Catch all tool exceptions into error results |
| 43 | Running the same reminder goal twice creates duplicate reviews; spec silent | Spec decision: idempotent scheduling or allow duplicates |
| 44 | Demo answer says "I scheduled" even when the tool returned `scheduled: false` | Build the answer from the tool result fields |

Fixed during Phase 3: the demo model read task markers (`TASK: PLAN`) from lesson text and switched
modes; it now reads them from the instruction part of the prompt only (test added).

### Phase 4 findings

| # | Item | How to close it |
|---|---|---|
| 45 | Secure tutor reports `refused: true` even when `secure_canary_leak` lets the canary through (Lab 13 asserts on the canary text instead) | Compute `refused` from the final answer, not the leak reply |
| 46 | Lesson 12.4 dates and framework facts (EU AI Act 2024, NIST AI RMF 1.0 Jan 2023, ISO/IEC 42001:2023) written from memory | Check against the official texts |
| 47 | Demo judge cannot judge tone (word overlap only); 12.2 uses an illustrative rubric | Optional: tone rubric support in the demo judge |

| 48 | Traces readable by any learner; traces keep raw output (canary included) even when the output guard blocked it; shared-cache hits expose the first learner's trace id; missed personal data is stored in traces | Fine locally; before hosting: per-learner traces, redact blocked output, per-learner cache |
| 49 | `history` is not guarded; learner identity is self-asserted, so the rate limit can be dodged by changing ids | Guard history; tie rate limit to authenticated identity when hosted |
| 50 | No way to plant a document or tool result for the secure tutor, so indirect injection is taught via /api/guard/check and history | Optional: a "paste a document" field on the secure tutor |
| 51 | M11 citations (Greshake 2023, Perez and Ribeiro 2022, Wei et al. 2023, Carlini 2021 and others) and the OWASP LLM Top 10 categories are from memory | Check before publishing |

| 52 | No idempotency keys: a retried call double-counts usage and rate-limit budget | Accept an `Idempotency-Key` header on model endpoints |
| 53 | Cache has no TTL or content hash (stale after a lesson edit) and evicts first-in first-out, not least-recently-used | Add lesson content hash and TTL to the key; LRU eviction |
| 54 | Demo finishes the model call before streaming, so TTFT shows pacing and buffering only; a cancelled stream still counts as a full call | Stream from the provider where supported; record cancelled calls separately |

| 55 | Request `learner_id` is not in the span export and no endpoint lists requests by learner | Add learner filter to /api/otel/export (privacy-reviewed) |
| 56 | M14 lessons run 5,500-6,400 words (code-heavy), above the 4,500 target | Optional trim during human review |

| 57 | Shipped CI gate is too strict: baseline 1.000 with margin 0.05 over 105 trials tolerates zero failures (104/105 fails); at a true rate of 0.95 it false-alarms about 59% of builds. Lesson 16.3 teaches this | Re-baseline from several runs and use 20 runs per sample, or widen the margin; then update 16.1-16.3 numbers |
| 58 | A 60-word limit sample is genuinely flaky on the demo (answers 40-67 words) | Keep as the teaching example in 16.3; never add it to the shipped dataset |
| 59 | No traffic splitting or feature-flag service; prompt version is per process (16.4 simulates a canary with two app instances) | Optional: per-request prompt routing for canary practice |
| 60 | baseline.json has no dataset hash; report.json has no per-run request ids | Add `dataset_sha256` and request ids |
| 61 | Tutor cache key uses the prompt label, not a content hash, so a changed prompt text with the same label can serve stale answers | Hash the prompt text into the cache key |

| 62 | DONE 2026-11-25: quiz options rebalanced (test enforces it); M1B q14 answer key fixed. Was: Quiz design: the correct option is the longest in 209 of 220 questions (95%), so test-wise learners can guess | Rewrite distractors to similar length (a cheap scripted check exists: compare option lengths per question) |
| 63 | No alert delivery or notifications, and no endpoint listing requests or ratings (15.4 harvests ids from /api/otel/export) | Optional: webhook alert delivery and a learner-scoped requests list |
| 64 | Drift alert min_samples 30 is lenient: about 1 in 5 no-drift windows cross PSI 0.25 (15.3) | Raise min_samples or require two consecutive windows |
| 65 | SRE burn-rate figures in 15.5 cited from memory | Check against the Site Reliability Workbook |

### Phase 6 findings

| # | Item | How to close it |
|---|---|---|
| 66 | Mutation sandbox is defence in depth, not hardened (ctypes could bypass the audit hook); POSIX only | Run in a container before any hosted use; add Windows support or document macOS/Linux only |
| 67 | Test generator at n=8 has no case for tutor rule 5; demo tops out at 13 cases per set; free text about unrelated features returns keyword-matched cases | Teaching examples in 17.1; optional: more templates |
| 69 | Mystery selection is computable from the open source (`qa_shift/mystery.py` uses a fixed salt), so a learner could derive a seed's bugs | For formal assessment add a private `QA_SHIFT_MYSTERY_SALT` known only to the instructor |
| 70 | The course-search index is built at app start, so lessons added while the server runs are missing until restart (genuine stale index; C.3 uses it as a trap example) | Rebuild the index when content files change, or document "restart after editing content" |
| 68 | Mystery mode check endpoint allows unlimited attempts across calls (up to 10 guesses each) | Optional: cap attempts per seed for formal assessment |

### Learning paths (2026-11-26)

| # | Item | How to close it |
|---|---|---|
| 71 | Navigation now has 19 links and wraps to two rows | Group into menus: Learn (Course, Paths, Ask the course), Practise (tutor, agents, security, performance, test generator), Operate (Traces, Monitor), Lab mode |
| 72 | Essentials boxes were written by Haiku from objectives, headings and takeaways; automated checks pass (one per lesson, length, matches own lesson) but bullets were not checked line by line | Include them in the human review; helpers flagged m11-l1 to l5, m12-l2/l3, m13-l2/l3, m17-l5, m18-l1, m7-l5, m10-l2 |
| 73 | Placement quiz JS has no automated test; core-path skips apply only to the core path | Add a browser test; decide whether tracks should honour skips |

### Real-model findings (R1, llama3.2, 2026-11-27)

| # | Item | How to close it |
|---|---|---|
| 74 | Ollama runs from `ollama serve`, not as a service, so it stops after a reboot | `brew services start ollama`, or document the start command (README has it) |
| 75 | On llama3.2 the healthy tutor breaks its own rules (9/10 answers over 150 words, 5/15 off-topic answered, copies lesson markup) | Teaching material now; for production use a stronger model or tighten the prompt and re-measure |
| 76 | The word-overlap faithfulness check in Lab 8 scores real paraphrased answers at 0.14 | Lesson 7.3 should push learners to a judge- or NLI-based check for real models; Lab 8 section explains it |
| 77 | Test generator on llama3.2: ready-made rule sets often loop and return 502; generated code often does not run | Documented limitation; try a larger model or split generation per rule |
| 78 | Coach on llama3.2 fails "Learn pytest basics in 2 weeks" at temperature 0 (runs into the 800-token cap) | Raise the planner cap for real models or ask for compact plans |

### Phase 2 specific

| # | Item | How to close it |
|---|---|---|
| 11 | DeepEval, RAGAS and promptfoo code in M5, M6, M7 written from memory and marked Illustrative | Install each tool, run the snippets, fix class names and config keys, pin versions |
| 12 | The demo judge is weak on purpose: it scores the wrong answer "Yield makes the test run faster by skipping setup" 4 of 5 | Fine for Lab 6 (learners measure it). Lab 7's judged fallback asserts score >= 4 on two cases; check it passes and say failures are expected |
| 13 | Golden set no-answer query about salary negotiation may retrieve M0 career text | Check Lab 8 output; reword the query if it confuses learners |
| 14 | Retrieval is keyword-only (BM25), no embeddings | Intended (shows synonym weakness). Optional: add an embedding retriever mode for Phase 2+ comparisons |
| 15 | Lab contracts covered by tests: Lab 6 bias checks and Lab 8 golden-set hit rate. Other labs are not | Add similar contract tests for Labs 2, 5 and 7 |

## Next content

| Phase | Modules | Status |
|---|---|---|
| 0 Bridge | M0, M1, M1B | Written |
| 1 How AI actually works | M2, M3, M4 | Written |
| 2 Evaluating LLM apps | M5, M6, M7 | Written, plus app features: course search, RAG course tutor, LLM judge and 5 new lab bugs |
| 3 Agents and multi-agent | M8, M9, M10 | Outline only. Needs app features: an agent with tools (order lookup, quiz scheduling), trajectory logging, a second agent for handoffs |
| 4 Safety, security, performance | M11, M12, M13 | Outline only. Needs guardrail feature, red-team target, load-test endpoint |
| 5 Production and monitoring | M14, M15, M16 | Outline only. Needs Langfuse or OpenTelemetry export, feedback buttons, online eval job |
| 6 AI for testing, capstone | M17, capstone | Outline only |

## Product ideas (from the product vision)

- Mock interviewer agent (Phase 3 target): multi-turn interview, tools for question bank, scoring and report.
- Career coach multi-agent (Phase 3): resume reader, skill-gap and study-plan agents with handoffs.
- Guardrails layer (Phase 4): prompt-injection filter, personal-data masking, topic filter.
- Admin console (Phase 5): traces, cost per learner, latency, thumbs up/down, judged quality on sampled traffic.
- Eval gate in CI (Phase 5): run the tutor eval suite on every prompt or model change.
- Capstone: learners propose a feature as a PRD, build or test it with its own eval suite, PR accepted only if the gate passes.
- Hosted version with real accounts and a privacy policy.
