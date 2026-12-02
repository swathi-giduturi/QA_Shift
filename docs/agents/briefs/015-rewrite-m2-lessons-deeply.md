# Rewrite M2 lessons deeply

- Launched: 2026-11-24 15:17 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
You are rewriting one module of a course to a much deeper standard. Work only on the files named below.

## Context
QA Shift (/Users/coschool/Documents/Manual_2_AI_QA) is a course plus FastAPI practice app that moves testers with manual QA, Selenium, Java and Cucumber experience (zero AI background) into AI QA. The course owner reviewed v1 and found it too plain: lessons average ~800 words but are labelled 45-75 minutes, with no depth or breadth. The fix is the v2 depth standard: every topic covered in depth and breadth, with all the caveats, nuances, positives and negatives a QA engineer must know.

## Your module: M2 "ML and GenAI fundamentals" (Phase 1)
Files to rewrite (ids and titles are fixed in content/course.yaml, do not change them):
- content/lessons/m2/m2-l1.md  (2.1 AI, ML, deep learning and GenAI: the map)
- content/lessons/m2/m2-l2.md  (2.2 How models learn: data splits and overfitting)
- content/lessons/m2/m2-l3.md  (2.3 Metrics testers already understand)
- content/lessons/m2/m2-l4.md  (2.4 Training, fine-tuning and inference)
- content/lessons/m2/m2-lab.md (Lab 3: Score a classifier in Python)
- content/quizzes/m2.yaml (rewrite: 12 scenario-style questions, pass_mark 9)

Scope to cover in depth (beyond what v1 has):
- 2.1: supervised, unsupervised, reinforcement learning; discriminative vs generative models; classic ML vs deep learning vs foundation models; transformers at a conceptual level; where LLMs fit; what each implies for testing; common product types and their typical failure modes.
- 2.2: train/validation/test splits, holdout discipline, data leakage types (target, temporal, duplicate/near-duplicate, preprocessing), overfitting vs underfitting, bias-variance trade-off, cross-validation, distribution shift and drift (data, concept, label), data quality testing; analogies to test data management.
- 2.3: confusion matrix, accuracy and the imbalanced-data trap, precision, recall, specificity, F1/F-beta, threshold trade-offs, ROC-AUC vs PR-AUC and when each misleads, multi-class with macro/micro/weighted averaging, cost-weighted errors (false positive vs false negative cost), calibration, slice-based metrics (per segment), confidence intervals briefly; all tied to tester intuition.
- 2.4: pre-training, fine-tuning (full vs parameter-efficient methods like LoRA, conceptually), instruction tuning and preference tuning (RLHF-style) conceptually, inference and its costs, the ML lifecycle/MLOps and where QA fits at each stage (data validation, model validation, release gates, A/B and shadow tests, monitoring), what changes when you consume a hosted model instead of training one.
- Lab 3: a deeper lab: compute metrics in plain Python and pandas on a provided table you write inline (spam classifier with scores), sweep thresholds, choose one by cost, per-slice metrics, report. Solutions in <details>.

## Read first (only these)
1. content/CONTENT_GUIDE.md (the "Depth standard (v2)" section is mandatory: structure, markup, voice).
2. content/lessons/m3/m3-l3.md: the reference lesson. Match its depth, structure, tone and rigour.
3. The current v1 files listed above (keep anything good, especially links to the QA Shift app).
4. docs/API.md only if a lesson uses the app.

Cross-references you may use: M0 (mindset, bug taxonomy 0.5, eval samples 0.6), M1 Python, M1B pytest (fixtures 1.13), M3 LLM internals (3.3 sampling), M5 evals (statistics 5.6). Lab 3 learners know Python, pandas and pytest.

## Rules
- First copy each original file to docs/drafts/v1/m2/ (create the folder) before overwriting.
- Lessons 3,000-4,500 words; the lab 2,500-3,500 words. Follow the v2 structure from CONTENT_GUIDE.md: objectives and time, illustrative incidents (labelled composites), internals with worked examples, in-depth tables, misconception deep-dive, how to test it, misconceptions table, interview questions with model answers in <details>, three-tier practice with answers, key takeaways.
- Accuracy: compute every number with Python before writing it. Never invent statistics, studies, URLs or library APIs. Label made-up examples "Illustrative". If a library API is version-sensitive, mark the code Illustrative and say "check the current docs".
- Run every Python code block you write (python3 or `uv run python` from the project root) and fix it until it runs. For code that calls the app: the server is already running at http://127.0.0.1:8000 (demo provider); do not stop or restart it.
- No emoji, no exclamation marks, no H1 headings (the app renders the title).
- Edit nothing else: not course.yaml, not app code, not other modules.
- When done, run: `cd /Users/coschool/Documents/Manual_2_AI_QA && uv run pytest -q tests/test_content.py` and make sure it passes.
- Be economical: do not read unrelated files, do not paste file contents into your report.

## Report back (short)
Files written with word counts; suggested minutes per lesson (reading at ~200 words/minute plus the practice time you state); anything you could not verify; any app feature a lesson needed but the app lacks.
````
