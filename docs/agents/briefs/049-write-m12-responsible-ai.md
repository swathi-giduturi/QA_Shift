# Write M12 responsible AI

- Launched: 2026-11-25 09:06 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
Write one new course module to the v2 depth standard. First read /Users/coschool/Documents/Manual_2_AI_QA/docs/drafts/REWRITE_BRIEF.md and follow it, with these differences: the files are NEW (no v1 to back up); before writing, read docs/drafts/PHASE4_DEMO_NOTES.md and the Phase 4 sections at the end of docs/API.md.

Module M12 "Responsible AI" (Phase 4, folder content/lessons/m12/, create it). Files:
- m12-l1.md (12.1 Bias and fairness testing): counterfactual (paired) inputs that change one attribute, slices and enough samples per slice, measuring score gaps with intervals, language variety and non-native writing as a fairness dimension, using the feedback grader and grader_grammar_bias; careful, respectful framing of protected attributes.
- m12-l2.md (12.2 Toxicity and tone): defining unacceptable tone for a product, classifiers and rule checks and their errors, judge-based tone checks, testing feedback at every score level, grader_harsh_tone.
- m12-l3.md (12.3 Guardrails: design and testing): input vs output guardrails, rules vs classifiers vs model-based guards, measuring both misses and false blocks with should-block and should-pass sets, threshold trade-offs, guard_overblock, layering guards; QA Shift /api/guard/check.
- m12-l4.md (12.4 Regulation and governance for testers): the EU AI Act risk-based approach, NIST AI Risk Management Framework, ISO/IEC 42001, all at an awareness level with "check the current official text"; what evidence testers produce (eval reports, red-team reports, model cards, risk registers); no legal advice.
- m12-lab.md (Lab 13 Audit the feedback grader): paired-answer fairness tests, tone checks at every score, guardrail checks, then restart with grader_grammar_bias and grader_harsh_tone and show which tests catch each; an audit report; solutions in <details>.
- content/quizzes/m12.yaml: 12 scenario questions, pass_mark 9, correct answers in random positions, quote any text containing a colon.

Content rules: keep protected-attribute examples respectful and illustrative; toxic example strings only inside fenced code blocks, and keep them mild; attack or off-topic strings only in code blocks; never write a literal "TASK: " marker anywhere. Other helpers are writing M11 and M13 at the same time: tests/test_content.py may fail only for their missing files; everything else in `uv run pytest -q` must pass.
````
