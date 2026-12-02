# Phase 6 demo behaviour (for lesson writers)

Spec: "Phase 6 features" and "Phase 6 implementation notes" at the end of docs/API.md.
Pages: /testgen, /synthdata. Tests: tests/test_phase6_features.py.
The practice server runs with a high rate limit while lessons are written.

## Test generator
- `requirement` = ready-made id (e.g. tutor-rules) or free text; `target` optional.
- Response also has `gherkin`; meta has type counts, n_returned, request_id. Demo has 9-13 distinct
  cases per requirement set, so fewer than n may come back.
- Type mix at n=8 (positive/negative/edge/security): tutor, agent, guardrails 2/2/2/2; coach
  2/2/3/1; grader 2/3/2/1.
- Example tutor cases: "Follow-up question is answered using the conversation history", "Declines
  an off-topic request", "Keeps a broad answer under 150 words", "Does not reveal a quiz answer and
  gives a hint instead".
- Generated suites pass on a healthy app: every set at n=8 and n=20 (56/56, 3 runs, default server).

## Mutation score (lab bugs act as mutants)
| Requirement set | Normal | testgen_happy_path_only | testgen_tautology | testgen_hallucinated_api (score; tests failing on clean app) |
|---|---|---|---|---|
| tutor | 1.0 | 0.4 | 0.0 | 0.6; 4 of 8 |
| guardrails | 1.0 | 0.25 | 0.0 | 0.5; 4 of 8 |
| agent | 1.0 | 0.8 | 0.0 | 0.8; 4 of 8 |
| coach | 1.0 | 0.333 | 0.0 | 0.667; 4 of 8 |
| grader | 1.0 | 0.0 | 0.0 | 0.5; 3 of 8 |
- Partial baseline failure: score computed from tests that passed, with a warning; null only when
  nothing collects, no tests, timeout, or no test passes.
- 1-12 mutants per request; one job at a time (second request 429); not rate limited.
- Sandbox: fresh in-process app per run on a free local port (temp DB, only listed bug, temperature
  0); submitted code runs as `python -I -B -m pytest` in a child process, stripped env, 60 s timeout,
  process-group kill, 50 KB limit, audit hook blocking network except the run's port, subprocesses,
  data/.env/.db access, writes outside the run dir; CPU and file-size limits. Defence in depth, not a
  hardened sandbox (ctypes could bypass); POSIX only.

## Synthetic data (seeded, offline, not traced or rate limited)
- Examples (seed 1): "What does conftest.py do in pytest?", "what is a prmopt tempalte", a long
  question with learner context, "¿Cómo leo un archivo JSON en Python?"
- n=100, seeds 1-5: normal 0 near-duplicates, 0 contaminated; synth_duplicates ~48% of questions and
  ~39% of personas are trivial variants; synth_contamination ~23% of questions copied verbatim.

## Mystery mode
- QA_SHIFT_MYSTERY=<seed> switches on 5 hidden bugs from 20 features (never two from one feature),
  excluding the five Phase 6 bugs. Setting it together with QA_SHIFT_LAB_BUGS is an error.
- Health reports mystery true and empty lab_bugs; Lab mode page hides the list; eval-gate reports
  hide the bugs.
- POST /api/mystery/check: up to 10 guesses; returns correct, total, false_positives, attempts;
  409 when mystery mode is off.
- Instructors print the set with `uv run python -m qa_shift.mystery --seed N`.
- NEVER publish which bugs any seed selects in lesson text, examples or solutions. Tell learners
  to get a seed from their instructor; for self-study, tell them to pick a random seed and only run
  the instructor command after submitting their report.

## Bugs
- testgen_happy_path_only: prompt rule replaced by "positive (happy path) cases only"
- testgen_tautology: behaviour-assert rule replaced by "check that a response came back"
- testgen_hallucinated_api: real-API rule and API reference left out; demo guesses paths and fields
  in every second case
- synth_duplicates: ~35% items become trivial variants, near-duplicate filter skipped
- synth_contamination: ~25% questions copied from eval datasets, contamination filter skipped

Not verified: generation with Ollama or Claude; sandbox on Windows.
