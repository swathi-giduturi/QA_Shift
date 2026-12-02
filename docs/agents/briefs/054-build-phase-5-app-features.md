# Build Phase 5 app features

- Launched: 2026-11-25 09:31 UTC
- Model: opus
- Agent type: general-purpose

## Brief

````text
Build the Phase 5 app features for QA Shift, a FastAPI course app at /Users/coschool/Documents/Manual_2_AI_QA. Learners use these features to practise observability, production monitoring and CI eval gates.

## Read first
- docs/API.md: the "Phase 5 features (observability, monitoring, CI eval gates)" section at the end is the spec you implement exactly. Also read the "Phase 4 implementation notes" (rate limit, cache, usage) since spans and metrics must cover those paths. Skim earlier sections only for conventions.
- qa_shift/main.py, qa_shift/db.py, qa_shift/tutor.py, qa_shift/perf.py, qa_shift/guard.py, qa_shift/rag.py, qa_shift/agent.py, qa_shift/coach.py, qa_shift/config.py (KNOWN_LAB_BUGS), qa_shift/llm/demo.py (offline demo model; markers are read only from the instruction part of the system prompt, never from lesson text; keep that), tests/conftest.py, tests/test_phase4_features.py (test style).

## Build
1. Spans: a small span recorder (context-local, no new heavy dependency) used by tutor, secure tutor, course tutor, classifier, judge, grader, agent and coach paths; `meta.request_id` in responses; storage in SQLite; `GET /api/requests/{id}`; `GET /api/otel/export`; page `/requests/{id}` with a waterfall. Never store the canary or personal data the output guard masked in span attributes.
2. Ratings: `POST /api/rating`, thumbs up/down buttons on tutor answers in static/app.js.
3. Traffic simulator with profiles normal, drift, attack, mixed and a seed, calling the real code paths in process, tagged as simulated, with a realistic share of ratings.
4. Monitoring: online evals with sampling, dashboard metrics with time buckets, baseline storage, drift score with population stability index over classifier topics, alert rules loaded from content/monitoring/alerts.yaml (create a sensible default file: error rate, p95 latency, thumbs-down rate, online-eval pass rate, guard block rate, drift score, cost per request, each with a minimum sample size), `/monitor` page with simple inline SVG or CSS charts (no external chart library needed; if you use one, load it pinned from cdnjs).
5. CI eval gate: a `qa-shift-eval` console script (add to pyproject [project.scripts]) running in process against the demo provider by default; dataset `content/datasets/tutor_eval.jsonl` (create about 20 samples covering the six tutor rules, phrases verified against real demo answers); `evals/gate.yaml`; `evals/baseline.json` generated from tutor-v1; report.json and report.md; Wilson lower bound for the overall gate; per-sample floor; hard rules. Add the `tutor-v2` prompt variant selected by `QA_SHIFT_TUTOR_PROMPT` (default tutor-v1) that reads friendlier but quietly regresses at least two rules (for example length and quiz hints) so the gate fails on it; meta.prompt_version must reflect the variant. Add `.github/workflows/evals.yml` as an example (uv setup, run tests, run the gate, upload reports).
6. All eight lab bugs from the spec, planted the same way as existing bugs, registered in KNOWN_LAB_BUGS with descriptions, added to the lab-bug tables in README.md and content/CONTENT_GUIDE.md.
7. Tests in tests/test_phase5_features.py: span trees per endpoint and no canary in spans; export shape; rating replace semantics; simulator determinism by seed; dashboard metric correctness on a controlled simulation; drift rises under the drift profile against a baseline; alerts fire and resolve; the gate passes on tutor-v1 against its baseline and fails on tutor-v2 with a clear reason; each of the eight bugs breaks the rule it targets.

## Rules
- Do not edit content/lessons, content/quizzes or content/course.yaml.
- Existing tests must keep passing; keep the rate limiter from affecting tests (conftest already sets a high limit).
- The practice server on port 8000 is for learners; if you restart it, use `uv run qa-shift` with default settings. Use in-process TestClient for checks.
- Finish with `cd /Users/coschool/Documents/Manual_2_AI_QA && uv run pytest -q` fully passing and `uv run qa-shift-eval` passing on tutor-v1 and failing on tutor-v2. Document any spec deviation in a "Phase 5 implementation notes" section at the end of docs/API.md.
- Be economical with tokens: read only the files listed; do not paste file contents into your report.

## Report (short)
Files changed; test count; spec deviations; demo behaviours lesson writers need (span names per endpoint, what the simulator profiles produce with seed 7, default alert rules and which fire under which profile, drift scores observed, the gate's output on v1 and v2 and which rules v2 breaks); how each bug is planted; anything you could not verify.
````
