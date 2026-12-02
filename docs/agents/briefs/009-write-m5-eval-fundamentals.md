# Write M5 eval fundamentals

- Launched: 2026-11-24 09:50 UTC
- Model: session default
- Agent type: fork

## Brief

````text
You are a content-writing fork. Task: write module M5 (Evaluation fundamentals, Phase 2) for QA Shift in /Users/coschool/Documents/Manual_2_AI_QA.

Read first: content/course.yaml (m5 lesson list), content/CONTENT_GUIDE.md, docs/API.md (especially the "Phase 2 features" section: /api/judge, /api/judge/compare, judge bug flags), and skim content/lessons/m0/m0-l6.md and content/lessons/m1b/m1b-lab2.md so you build on them rather than repeat.

Write exactly: content/lessons/m5/m5-l1.md ... m5-l7.md, content/lessons/m5/m5-lab.md, content/quizzes/m5.yaml (10 questions, pass_mark 7). Create the m5 folder. Touch nothing else.

Coverage: 5.1 eval anatomy (dataset -> runner -> scorers -> aggregation -> report -> gate; offline vs online evals). 5.2 datasets: sourcing (requirements, production logs, synthetic generation with human review), coverage matrix by tag, labelling, size trade-offs, versioning, contamination/leakage, keeping a holdout. 5.3 rule-based (exact, contains, regex, JSON schema/pydantic), string metrics (BLEU/ROUGE and why weak), embedding similarity, with Python examples. 5.4 LLM-as-judge: pointwise vs pairwise, rubric design, reference-guided, known biases (position, verbosity, self-preference, leniency), mitigations (swap order, length control, calibration against human labels), using /api/judge and /api/judge/compare. 5.5 human eval: guidelines, Cohen's kappa computed in plain Python, adjudication. 5.6 statistics: pass rate with confidence interval (Wilson interval in plain Python), sample size intuition, multiple runs, pass@k vs pass^k, comparing two prompt versions (paired comparison), avoiding "re-run until green". 5.7 tools: DeepEval (pytest-style test cases, metrics like GEval, AnswerRelevancy; note API may change, check docs) and promptfoo (YAML config, assertions, providers) at conceptual + minimal example level; mark examples Illustrative where version-sensitive. Lab 6 "Calibrate the QA Shift judge": learners hand-label ~12 provided question/answer pairs (you write them inline, about the course content), score them with /api/judge, compute agreement (accuracy + kappa), then restart with QA_SHIFT_LAB_BUGS=judge_verbosity_bias,judge_position_bias and design tests that expose each bias (padding answers, swapping A/B); solutions in <details>. Plain Python 3.12, correct math. Lessons 600-900 words. Report files written and any uncertainty.
````
