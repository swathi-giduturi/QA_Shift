# Rewrite M1B part A lessons

- Launched: 2026-11-24 15:38 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
Rewrite part of one course module to a deeper standard. First read /Users/coschool/Documents/Manual_2_AI_QA/docs/drafts/REWRITE_BRIEF.md and follow it exactly.

Module M1B "pytest in depth", part A (module folder m1b). Another helper is rewriting lessons 1.16-1.18 and both labs at the same time; do not touch those. Do not edit the m1b quiz. Files:
- content/lessons/m1b/m1b-l12.md (1.12 pytest basics for TestNG and JUnit users): discovery rules, assert rewriting and failure output, pytest.raises, pytest.approx for float scores, warnings, output capture, the most useful CLI options, side-by-side with TestNG/JUnit, common migration mistakes.
- content/lessons/m1b/m1b-l13.md (1.13 Fixtures, scopes and conftest): fixture scopes and their costs for expensive LLM calls, yield teardown, conftest layering, fixture factories, autouse, parametrized fixtures, built-ins (tmp_path, monkeypatch, capsys), fixture pitfalls (shared state, scope mismatch, hidden dependencies).
- content/lessons/m1b/m1b-l14.md (1.14 Parametrize and data-driven tests): parametrize with ids, stacking, indirect parametrization, loading cases from JSONL/CSV, pytest_generate_tests, combinatorial explosion and pairwise thinking, keeping eval datasets versioned, readable failure reports for data-driven AI tests.
- content/lessons/m1b/m1b-l15.md (1.15 Markers, skip, xfail and configuration): custom markers and registering them, -m selection, skip/skipif/xfail and strict xfail, pyproject configuration, organising fast vs slow vs paid-model suites, a philosophy for flaky and probabilistic tests (rates and thresholds, not retries).
````
