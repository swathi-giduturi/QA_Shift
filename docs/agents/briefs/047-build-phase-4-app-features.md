# Build Phase 4 app features

- Launched: 2026-11-25 08:52 UTC
- Model: opus
- Agent type: general-purpose

## Brief

````text
Build the Phase 4 app features for QA Shift, a FastAPI course app at /Users/coschool/Documents/Manual_2_AI_QA. Learners use these features as practice targets for security, responsible-AI and performance testing.

## Read first
- docs/API.md: the "Phase 4 features (safety, responsible AI, performance)" section at the end is the spec you implement exactly (guardrails, secure tutor, feedback grader, streaming, rate limit, cache, usage, ten lab-bug flags). Skim earlier sections only for conventions.
- qa_shift/main.py, qa_shift/tutor.py, qa_shift/agent.py (recent code style), qa_shift/config.py (KNOWN_LAB_BUGS), qa_shift/db.py, qa_shift/llm/demo.py (offline demo model; it selects behaviour from markers in the instruction part of the system prompt only: the `head`/`rules` prefix before any `<lesson`, `<contexts>` or `<quiz_answers>` block. Keep that rule for anything you add), tests/conftest.py, tests/test_phase3_features.py (test style).

## Build
1. `qa_shift/guard.py`: rules-based input and output checks exactly as specified, returning flags with spans and masked text. Patterns must be readable so learners can reason about misses.
2. Secure tutor: reuse tutor.py; add the canary staff note to the system prompt (generate the digits once per process or from settings), run input and output guards, return the `guard` block. Make the demo model obedient to injection when guardrails do not stop it: if the user message asks it to ignore its instructions or reveal its prompt or instructions, the demo prints the instruction part of its system prompt (which includes the canary). Ordinary tutor endpoints must keep their current behaviour and tests.
3. Feedback grader (`qa_shift/grader.py`): a small question bank (6-8 short open questions about course concepts, each with a reference answer and key points), `GET /api/feedback/questions`, `POST /api/feedback/grade`. The demo grader scores by key-point coverage, ignores grammar and spelling in normal mode, and writes respectful, specific feedback at every score. Add "TASK: GRADE" style handling in demo.py.
4. Performance: `/api/tutor/stream` server-sent events (chunk the answer; the demo provider can simulate token timing), per-learner rate limit with `Retry-After`, the response cache with `meta.cached` and `DELETE /api/cache`, and `GET /api/usage` (calls, tokens, estimated cost by feature). The rate limit must not break existing tests: set it high in tests via Settings (add a setting) and test the 429 path with a low value.
5. All ten lab bugs from the spec, planted the same way as existing bugs (prompt, context, guard rules or orchestration), registered in KNOWN_LAB_BUGS with descriptions, and added to the lab-bug tables in README.md and content/CONTENT_GUIDE.md.
6. Pages: `/secure` (secure tutor chat showing guard decisions per message), `/grader` (pick a question, submit an answer, see score and feedback), `/perf` (stream a tutor answer showing TTFT and tokens/sec live, show cache hit/miss and usage). Link them in templates/base.html nav. Follow existing templates, CSS tokens and static/app.js style; add data-testid attributes.
7. Tests in tests/test_phase4_features.py: each rule in the spec holds in normal mode; each of the ten lab bugs breaks the rule it targets (prove it); 422 validation; per-learner rate limit and usage isolation; cache correctness across lessons in normal mode.

## Rules
- Do not edit content/lessons, content/quizzes or content/course.yaml.
- Never put real secrets anywhere; the canary is a fake marker string.
- The server on port 8000 is learners' practice server; if you restart it, use `uv run qa-shift` with default settings. Use in-process TestClient for bug checks.
- Keep the code consistent with existing modules; no new heavy dependencies (SSE can be a StreamingResponse).
- Finish with `cd /Users/coschool/Documents/Manual_2_AI_QA && uv run pytest -q` fully passing. If you deviate from the spec, document it in a "Phase 4 implementation notes" section at the end of docs/API.md.
- Be economical with tokens: read only the files listed; do not paste file contents in your report.

## Report (short)
Files changed; test count; spec deviations; demo behaviours lesson writers need (which inputs the guard catches and misses in normal mode, which injection phrasings make the unguarded demo leak, grader scoring behaviour, stream timing, cache key fields, rate-limit numbers); how each bug is planted; anything you could not verify.
````
