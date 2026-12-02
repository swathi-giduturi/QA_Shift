# Rewrite M5 eval fundamentals deeply

- Launched: 2026-11-24 18:17 UTC
- Model: opus
- Agent type: general-purpose

## Brief

````text
Rewrite one course module to a deeper standard. First read /Users/coschool/Documents/Manual_2_AI_QA/docs/drafts/REWRITE_BRIEF.md and follow it exactly. Also read the "Phase 2 features" section at the end of docs/API.md (judge endpoints and judge lab bugs).

Module M5 "Evaluation fundamentals" (Phase 2, module folder m5). Files:
- content/lessons/m5/m5-l1.md (5.1 Anatomy of an eval): dataset, runner, scorers, aggregation, report, gate; offline vs online evals; eval vs unit test vs benchmark; where evals run in the lifecycle; eval debt and maintenance.
- content/lessons/m5/m5-l2.md (5.2 Building an eval dataset): sourcing (requirements, production logs, red team, synthetic generation with human review), coverage matrices and slices, labelling and annotation guidelines, size vs cost trade-offs, versioning and provenance, contamination and leakage, holdout sets, keeping datasets fresh, privacy of production data.
- content/lessons/m5/m5-l3.md (5.3 Rule-based and similarity metrics): exact, contains, regex, JSON schema and pydantic, word-overlap metrics (BLEU/ROUGE ideas and why weak), embedding similarity and threshold calibration, metamorphic checks, choosing the cheapest metric that works, metric gaming.
- content/lessons/m5/m5-l4.md (5.4 LLM-as-judge and its biases): pointwise vs pairwise vs reference-guided, rubric design, scales, known biases (position, verbosity, self-preference, leniency, format), mitigations (swap order, length control, calibration against human labels, multiple judges), cost, judge drift when the judge model changes; QA Shift /api/judge and /api/judge/compare with judge_verbosity_bias and judge_position_bias.
- content/lessons/m5/m5-l5.md (5.5 Human evaluation and agreement): when humans are needed, guidelines, rater training, percent agreement vs Cohen's kappa (computed in plain Python), adjudication, sampling for review, rater fatigue and bias.
- content/lessons/m5/m5-l6.md (5.6 Statistics for evals): pass rates with Wilson intervals, sample size intuition, repeated runs, pass@k vs pass^k, comparing two prompt or model versions (paired comparison, sign test), multiple-comparison trap, why "re-run until green" lies, reporting uncertainty to stakeholders.
- content/lessons/m5/m5-l7.md (5.7 Eval tools: DeepEval and promptfoo): what each tool does, a minimal example of each (mark version-sensitive code Illustrative, tell learners to check current docs), how to point them at the QA Shift API, comparison with a plain pytest runner, choosing a tool.
- content/lessons/m5/m5-lab.md (Lab 6 Calibrate the QA Shift judge): hand-labelled gold set, judge agreement (accuracy, kappa), bias tests that pass on the clean judge and fail with QA_SHIFT_LAB_BUGS=judge_verbosity_bias / judge_position_bias, a one-page judge evaluation report. Keep these four bias checks exactly as their behaviour is tested in tests/test_phase2_features.py (read only the lab6 section of that file): padding does not raise a score, padding cannot rescue a wrong answer, pairwise verdict follows the answer not the slot, pairwise is consistent for close answers.
- content/quizzes/m5.yaml: 12 scenario questions, pass_mark 9, correct answers in random positions.

At the end also run the full suite `uv run pytest -q` (not only test_content) and make sure it passes.
````
