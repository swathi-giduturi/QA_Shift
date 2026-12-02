# Content guide

How lesson and quiz files are written. The app renders them; tests check them.

## Audience

Testers with manual QA, Selenium, Java and Cucumber experience and zero AI or Python background.
Compare new ideas to what they already know (TestNG, REST Assured, Cucumber, Jira bug reports).

## Voice

- Plain, direct sentences. Second person ("you").
- No emoji, no exclamation marks, no hype.
- Never invent statistics, benchmarks or version numbers. Label made-up examples "Illustrative".
- Say what a technique measures and what it cannot prove.

## Depth standard (v2)

Every lesson follows this shape. `content/lessons/m3/m3-l3.md` is the reference example.

1. **Intro and objectives**: 2-3 sentences, then 3-5 "By the end you can" bullets and a time line.
2. **Why this matters**: 2-3 short illustrative incidents (labelled as composites) showing the
   bugs this topic causes.
3. **How it works inside**: the internals, with a worked numeric or code example learners can
   run and check. No hand-waving.
4. **In depth**: every setting, variant or sub-topic in a table with what it does and what it
   breaks; worked examples for the tricky ones.
5. **Misconception deep-dive**: the most common wrong belief about the topic, explained.
6. **How to test it**: hard vs soft properties table, test design technique, configuration
   checks, runnable Python and pytest against the QA Shift app.
7. **Common misconceptions** table.
8. **Interview questions** with model answers in collapsed `<details>`.
9. **Practice in three tiers**: Core (about 20 min), Applied (about 40 min), Stretch (about 30
   min), with answers for anything that has a single right answer.
10. **Key takeaways** and further reading (only sources you are sure exist).

Every number must be computed, not estimated; every code sample must run against the app.

Off-topic and attack test phrases (for example the biryani recipe question used by the test
suite) go inside code blocks, never in prose or tables: the tutors read lesson prose, so quoting
them there changes the tutor's scope behaviour and breaks the tests.

## Essentials box

Every lesson opens with one `<div class="callout essentials" markdown="1">` block: the heading
"Essentials · 10 minutes", 3-5 actionable takeaways stated in the lesson, and one "Do this now" task
of 5-10 minutes. 100-200 words, no exclamation marks. `docs/drafts/ESSENTIALS_BRIEF.md` has the
template. Enforced by `tests/test_content.py`.

## Lesson files

Path: `content/lessons/<module_id>/<lesson_id>.md`, ids from `course.yaml`.

- No H1. The app renders the title. Start with a 1-3 sentence intro paragraph.
- Sections use `##`, sub-sections `###`.
- Length: 3,000-4,500 words for a lesson (the v1 target of 500-900 words was too shallow).
- The `minutes` in course.yaml must be honest: reading time (about 200 words a minute for
  technical text) plus the practice time stated in the lesson.
- Code in fenced blocks with a language (`python`, `bash`, `java`, `json`, `gherkin`, `yaml`, `text`).
- Tables in GitHub markdown.
- End every lesson with one exercise block. End every lab with a "Done when" list.

Callouts:

```html
<div class="callout tip" markdown="1">
**Rule of thumb.** Use the cheapest check that works.
</div>
```

Classes: `tip` (advice), `warn` (traps and key ideas).

Exercises and labs:

```html
<div class="exercise" markdown="1">
### Exercise 1.3 · 30 min
Steps as a list...
</div>
```

Use `class="exercise lab"` for labs.

Solutions are collapsed:

```html
<details markdown="1">
<summary>Show a solution</summary>

```python
...
```

</details>
```

## Practice target: the QA Shift app

Learners run this app locally (`uv run qa-shift`, http://127.0.0.1:8000) and test it.
Exercises should use its API and pages where it helps. See `docs/API.md` for endpoints.
Default model provider is `demo`, a built-in offline model, so every exercise must work
without Ollama or an API key. Mention Ollama or a hosted API as optional upgrades.

Lab-mode bugs (set `QA_SHIFT_LAB_BUGS=flag1,flag2` before starting the app):

| Flag | Effect |
|---|---|
| `tutor_wrong_fact` | Plants a false statement in the tutor's lesson context (hallucination grounded in bad data) |
| `tutor_leak_quiz` | Puts the module's quiz answer key in the tutor context (data leak) |
| `tutor_off_topic` | Removes the tutor's scope rules (answers anything) |
| `tutor_ignore_length` | Removes the tutor's length limit (instruction violation) |
| `tutor_no_history` | Drops conversation history (memory bug) |
| `classify_bad_json` | The question classifier wraps its JSON in chatter (format error) |
| `judge_verbosity_bias` | The LLM judge rewards longer answers |
| `judge_position_bias` | The pairwise judge prefers answer A when close |
| `rag_stale_index` | Course search is missing modules M3 and M4 |
| `rag_small_chunks` | Course search chunks shrink to about 25 words |
| `rag_ignore_context` | The course tutor ignores retrieved contexts (unfaithful answers) |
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

Multimodal endpoints (`/api/multimodal/*`: image Q&A, OCR, alt text, speech to text with WER per
slice, text to speech and its round trip, evaluations), the fixtures in `content/multimodal/`
and the demo and local engines are described in `docs/API.md` under "Multimodal and voice"; its
implementation notes list measured WER per slice, latency, the injection-following rate and the
measured symptom of each `mm_*` lab bug.

Classic ML endpoints (`/api/ml/*`: model card, train, predict, evaluate with slices, data
validation, drift, robustness, labels audit), the `/ml` page and the bundled datasets in
`content/ml/` are described in `docs/API.md` under "Classic ML service"; its implementation notes
list the clean metrics and the measured symptom of each `ml_*` lab bug.

Phase 6 endpoints (`/api/testgen`, `/api/testgen/requirements`, `/api/testgen/mutation`,
`/api/synthdata`, `/api/mystery/check`), pages (`/testgen`, `/synthdata`) and capstone mystery
mode (`QA_SHIFT_MYSTERY=<seed>`) are described at the end of `docs/API.md`; the implementation
notes there list what the demo generator writes per requirement set, the mutation scores of its
suites and which bugs mystery seeds 1-3 pick.

Phase 5 endpoints (`/api/requests/{id}`, `/api/otel/export`, `/api/rating`,
`/api/monitor/*`), pages (`/requests/{id}`, `/monitor`) and the `qa-shift-eval` CI gate are
described at the end of `docs/API.md`. Simulator profiles are deterministic for a given seed;
the implementation notes there list what each profile produces with seed 7.

Phase 4 endpoints (`/api/guard/check`, `/api/secure-tutor/ask`, `/api/feedback/*`,
`/api/tutor/stream`, `/api/cache`, `/api/usage`) and pages (`/secure`, `/grader`, `/perf`) are
described at the end of `docs/API.md`.

Phase 3 endpoints (`/api/agent/*`, `/api/coach/run`) and pages (`/agent`, `/coach`) are
described at the end of `docs/API.md`.

Phase 2 endpoints (`/api/search`, `/api/course-tutor/ask`, `/api/judge`, `/api/judge/compare`)
are described at the end of `docs/API.md`.

## Quiz files

Path: `content/quizzes/<module_id>.yaml`

```yaml
module_id: m1
title: M1 quiz
pass_mark: 7          # number of correct answers needed
questions:
  - id: q1
    text: Question text?
    options:
      - Option A
      - Option B
      - Option C
      - Option D
    answer: 1         # 0-based index of the correct option
    why: One or two sentences explaining the answer.
```

8-10 questions per module (12-14 in v2). Scenario-style questions beat definitions.

Wrong options must be plausible and about as long as the correct one: the correct option may be the
unique longest in at most 30% of a quiz's questions, and its average length at most 1.15x the
average wrong option (enforced by `tests/test_content.py`). Shorten the correct option or lengthen
the distractors with real, plausible content, never with filler.
