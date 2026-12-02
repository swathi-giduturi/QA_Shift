# Classic ML testing app side

- Launched: 2026-11-27 00:25 UTC
- Model: opus
- Agent type: general-purpose

## Brief

````text
You are building the app side of a new topic for QA Shift, a FastAPI learning platform at /Users/coschool/Documents/Manual_2_AI_QA. It teaches manual and Selenium/Java/Cucumber testers to become AI QA engineers; every AI feature in it is also a test target with planted "lab bugs". Work item: Q5 in docs/WORK_QUEUE.md ("Testing classic ML models and data, app side"). A later item, Q6, writes the lessons on top of what you build (data validation, labelling quality, slice metrics, robustness and adversarial inputs, model and data drift, ML pipeline testing, aligned with ISTQB CT-AI chapters 5–7), so design for those lessons.

Read first: docs/WORK_QUEUE.md, docs/API.md (feature specs and implementation notes), qa_shift/config.py (KNOWN_LAB_BUGS and settings), qa_shift/main.py, one existing feature with lab bugs and tests (for example qa_shift/monitor.py with tests/test_phase5_features.py), qa_shift/mystery.py, content/CONTENT_GUIDE.md (the lab-bug tables) and docs/drafts/REWRITE_BRIEF.md.

Build:
- A small classic ML service with no new heavy dependencies; pure Python or the standard library is preferred. Example: a ticket-triage or defect-severity classifier trained on a small bundled CSV/JSONL dataset (a few hundred rows, synthetic but realistic, with meaningful slices such as product area or language). Include training data, a deterministic training step, a model artefact and endpoints such as predict (single and batch), model info/metrics, per-slice evaluation, a data-validation report on a dataset, and a drift check between a reference set and a new batch.
- Planted lab bugs, added to KNOWN_LAB_BUGS in the existing style and off by default. Give each a distinct, findable symptom: for example label leakage, train/test overlap, a silent schema or type coercion, a missing-value default that skews predictions, a slice that is much worse than the overall metric, a threshold or calibration bug, a non-deterministic training seed, and drift detection that ignores a feature. Include each one in mystery mode the way the other bugs are, but never publish which bugs a seed selects.
- Tests that pass on the clean app and prove each bug is detectable when its flag is on, plus a short spec section and implementation notes in docs/API.md. If it fits the existing nav menus, add a minimal UI page or panel; keep all existing data-testid attributes.
- Demo behaviour and every existing feature must be unchanged. Lab bugs must never run on a hosted or shared copy; follow the existing guards. Labs need no paid key.

Done when the endpoints, the lab bugs and their tests exist and `uv run pytest -q -m "not tools"` passes. Run your own app instances on ports 8031-8039 only; make only read-only calls to the server on :8000 and do not restart it. Stop everything you start. Do not edit docs/WORK_QUEUE.md and do not commit.

Final report: files changed, the endpoints, each bug with its symptom and the test that catches it, test results, and design notes Q6 needs.
````
