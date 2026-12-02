# Classic ML testing content module

- Launched: 2026-11-27 00:55 UTC
- Model: opus
- Agent type: general-purpose

## Brief

````text
You are writing course content for QA Shift, a FastAPI learning platform at /Users/coschool/Documents/Manual_2_AI_QA. It teaches manual and Selenium/Java/Cucumber testers to become AI QA engineers. Work item: Q6 in docs/WORK_QUEUE.md ("Testing classic ML models and data, content").

Read first:
- docs/WORK_QUEUE.md (its header rules).
- content/CONTENT_GUIDE.md: depth standard v2; an Essentials box at the top of every lesson; balanced quiz option lengths; attack and off-topic strings only inside code blocks; never a literal "TASK: " marker; the lab-bug tables.
- docs/drafts/REWRITE_BRIEF.md.
- docs/API.md, section "Classic ML service (defect triage)" and its implementation notes, which hold the measured numbers.
- qa_shift/ml.py, tests/test_ml.py, content/ml/, content/course.yaml (phases, modules, paths), and the ref module (content/lessons/ref/, especially the ISTQB CT-AI map lesson).
- One recent module for format, for example content/lessons/tools/ and content/quizzes/tools.yaml.

The app side (Q5) is already done; do not change app behaviour. It is a pure-Python logistic-regression defect-severity triage model with these endpoints under /api/ml/: model card, train, split, datasets, predict and batch predict, evaluate (slices and calibration), validate, drift (PSI), robustness, and labels/audit. It has 8 lab bugs, off by default: ml_label_leakage, ml_train_test_overlap, ml_silent_coercion, ml_missing_default, ml_slice_gap, ml_threshold_flip, ml_unseeded_training, ml_drift_skips_feature.

Deliver:
1. A new module (id e.g. `mlt`, title "Testing classic ML models and data") in content/course.yaml.
   - Place it where it fits the progression; probably Phase 1 or 2 after the ML basics, or wherever the existing structure makes most sense. Give your reason.
   - Give it honest minutes labels.
   - Add it to the relevant learning paths and tracks (at least track-foundations if fitting, plus full), keeping the path tests green; update tests only where a test hard-codes a track's exact module list.
2. Lessons to the v2 depth standard, each with an Essentials box, covering:
   - data validation and schema contracts;
   - labelling quality (inter-annotator agreement, label noise);
   - metrics beyond accuracy and slice analysis (small-slice variance);
   - thresholds and calibration;
   - robustness and adversarial or perturbation testing;
   - data and model drift;
   - ML pipeline testing (leakage, split hygiene, reproducibility, training-time vs serving-time skew).
   Each lesson maps to Selenium/Cucumber thinking. Include at least one hands-on lab against /api/ml/* in which learners find planted bugs, run on their own local copy with QA_SHIFT_LAB_BUGS. Use measured numbers only: run every request you show.
3. A quiz content/quizzes/<module>.yaml: 12–14 questions, pass mark about 75%, balanced option lengths.
4. Align with ISTQB CT-AI v2.0 chapters on data quality, ML performance metrics and testing ML systems, by fetching the syllabus or a reliable outline to confirm chapter numbers. Update the CT-AI map lesson in the ref module to point at the new lessons, and mark anything you could not verify.
5. Fix the stale counts in the capstone lessons. capstone-l1.md says 42 flags, 37 eligible and 20 features; capstone-l2.md and capstone-lab.md say "20 features" or "twenty features". The current values are 50 flags, 45 eligible and 23 features; confirm them from qa_shift/config.py and qa_shift/mystery.py. Never publish which bugs a mystery seed selects.
6. `uv run pytest -q -m "not tools"` must pass.

Rules:
- Run your own app instances on ports 8041-8049 only.
- Make only read-only calls to the server on :8000 and do not restart it.
- Before killing any process, check that it is yours (an earlier helper killed a desktop-app process by mistake).
- Stop everything you start.
- Do not edit docs/WORK_QUEUE.md and do not commit.
- Keep the user's personal details out of anything sent to external services.

Final report: files changed, module placement and reason, word counts, the commands you ran and their results, the CT-AI chapters you confirmed, and anything you could not verify.
````
