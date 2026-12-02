# Write M16 evals in CI lessons

- Launched: 2026-11-25 09:59 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
Write one new course module to the v2 depth standard. First read /Users/coschool/Documents/Manual_2_AI_QA/docs/drafts/REWRITE_BRIEF.md and follow it, with these differences: the files are NEW (no v1 to back up); before writing, read docs/drafts/PHASE5_DEMO_NOTES.md and the Phase 5 sections at the end of docs/API.md, then skim qa_shift/evalgate.py, evals/gate.yaml and .github/workflows/evals.yml (the gate learners use).

Module M16 "Evals in CI/CD" (Phase 5, folder content/lessons/m16/, create it). Files:
- m16-l1.md (16.1 Eval gates and baselines): what a gate checks (overall bound, per-sample floors, hard rules), baselines and when to update them, report formats, the qa-shift-eval CLI on tutor-v1 and tutor-v2, eval_gate_average_only.
- m16-l2.md (16.2 Versioning prompts, datasets and models): prompt versions (QA_SHIFT_TUTOR_PROMPT), dataset versioning and provenance, pinning model versions, linking a run to all three, change review for prompts, tools such as DVC described conceptually (mark Illustrative).
- m16-l3.md (16.3 Flaky evals and statistical gates in CI): why gates flap, multiple runs and confidence bounds, choosing margins, cost and time budgets in CI, separating fast deterministic checks from paid eval runs, eval_gate_single_run (note: on the demo it did not visibly flap, so teach it with the statistics and say real models will flap).
- m16-l4.md (16.4 Release strategies: canary, shadow, A/B and rollback): offline vs online evaluation, shadow traffic, canary releases with metric guards, A/B tests for prompts and models with sample-size reasoning, rollback criteria, feature flags; tie to the Phase 5 monitoring features.
- m16-lab.md (Lab 17 Gate a prompt change): run the gate on tutor-v1, try tutor-v2 and read the report, write a small additional gate rule or sample, adapt the example GitHub Actions workflow, then show eval_gate_average_only and eval_gate_single_run letting the regression through; a change-review note; solutions in <details>.
- content/quizzes/m16.yaml: 12 scenario questions, pass_mark 9, correct answers in random positions, quote any text containing a colon.

Rules: compute every number in Python; never write a literal "TASK: " marker; attack or off-topic strings only in code blocks; do not change the repo's evals/baseline.json or gate.yaml (copy them to a scratch dir to experiment). Other helpers are writing M14 and M15 at the same time: tests/test_content.py may fail only for their missing files; everything else in `uv run pytest -q` must pass.
````
