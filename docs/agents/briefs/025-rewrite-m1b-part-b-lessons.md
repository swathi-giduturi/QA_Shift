# Rewrite M1B part B lessons

- Launched: 2026-11-24 15:39 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
Rewrite part of one course module to a deeper standard. First read /Users/coschool/Documents/Manual_2_AI_QA/docs/drafts/REWRITE_BRIEF.md and follow it exactly.

Module M1B "pytest in depth", part B (module folder m1b). Another helper is rewriting lessons 1.12-1.15 at the same time; do not touch those. Do not edit the m1b quiz. Files:
- content/lessons/m1b/m1b-l16.md (1.16 Mocking HTTP and LLM APIs): monkeypatch, unittest.mock and pytest-mock, patching where a name is used, respx (httpx) and responses (requests), faking LLM responses including malformed JSON, timeouts, 429s and max_tokens truncation, mock drift and contract tests, when not to mock (evals must hit the real model).
- content/lessons/m1b/m1b-l17.md (1.17 Plugins and reports): pytest-xdist and its pitfalls with shared state and rate limits, pytest-asyncio, pytest-timeout, pytest-cov, pytest-html and allure-pytest reports, pytest-bdd for Cucumber users, why pytest-rerunfailures is wrong for evals, writing a tiny conftest hook to add eval scores to the report.
- content/lessons/m1b/m1b-l18.md (1.18 Running tests in CI): GitHub Actions with uv, caching, secrets and protecting API keys, matrix builds, artifacts and reports, starting the app in CI, separating fast deterministic tests from paid eval runs, scheduled eval runs, cost and rate-limit control, gating merges on eval thresholds.
- content/lessons/m1b/m1b-lab1b.md (Lab 1B A pytest framework for the QA Shift API): deeper version: framework structure, conftest fixtures, data-driven cases, markers, negative tests (404, 422, path tricks), progress isolation by X-Learner-Id, quiz grading, HTML report, CI workflow; solutions in <details>.
- content/lessons/m1b/m1b-lab2.md (Lab 2 A tiny eval runner for the AI Tutor): deeper version: JSONL dataset against the tutor's six rules, N runs per sample, per-sample and overall thresholds with confidence intervals, refusal cases, trace ids in failures, then rerun with QA_SHIFT_LAB_BUGS=tutor_wrong_fact,tutor_off_topic,tutor_ignore_length and show which samples catch which bug; solutions in <details>. Fill must_include lists with phrases verified against real tutor answers.
````
