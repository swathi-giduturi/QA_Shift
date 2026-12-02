# Write capstone module

- Launched: 2026-11-25 11:36 UTC
- Model: opus
- Agent type: general-purpose

## Brief

````text
Write the capstone module of the QA Shift course to the v2 depth standard. First read /Users/coschool/Documents/Manual_2_AI_QA/docs/drafts/REWRITE_BRIEF.md and follow it, with these differences: the files are NEW (no v1 to back up); before writing, read docs/drafts/PHASE6_DEMO_NOTES.md (especially "Mystery mode"), content/course.yaml (all phases, modules and labs) and the README's lab-bug table; quiz options must follow the length-balance rule in content/CONTENT_GUIDE.md.

Capstone (folder content/lessons/capstone/, create it). Files:
- capstone-l1.md (C.1 Capstone brief and deliverables): the scenario (learners act as the first AI QA engineer on QA Shift, started in mystery mode with a seed), scope across all features, time box, deliverables (test strategy, risk-based charter, eval datasets, automated suites, red-team findings, performance and cost findings, monitoring and CI gate proposal, defect reports with repro rates and trace ids, a final presentation), rules of engagement, how to use /api/mystery/check honestly.
- capstone-l2.md (C.2 Rubric and self-assessment): a detailed rubric with levels for each deliverable, what distinguishes senior work, common ways candidates lose marks, a self-assessment checklist, how a reviewer scores it.
- capstone-l3.md (C.3 A worked example: from charter to report): a full worked example of the process on a DIFFERENT, explicitly labelled practice setup that uses normal lab mode with QA_SHIFT_LAB_BUGS set to two named bugs of your choice (so nothing about any mystery seed is revealed): charter, risk ranking, tests written, evidence gathered, defect reports, and an excerpt of the final report. Run everything you show and use real output.
- capstone-lab.md (Capstone: Find the hidden defects): step-by-step plan for a multi-day exercise in mystery mode, checkpoints, templates for every deliverable, guidance on systematic search across all features (which tests and signals detect which kinds of defect, organised by feature, without naming which bugs any seed selects), and the submission checklist. No solutions for mystery seeds. Instead include an instructor section explaining how to pick a seed and verify answers with `uv run python -m qa_shift.mystery --seed N`, without listing any seed's answers.
- content/quizzes/capstone.yaml: 12 scenario questions about planning and reporting a quality assessment, pass_mark 9, correct answers in random positions, balanced option lengths, quote any text containing a colon.

Hard rule: never write, in any file, which bugs any mystery seed selects; do not run the instructor command and paste its output. Do not change app code. Never write a literal "TASK: " marker; attack or off-topic strings only in code blocks. Other helpers are writing M17 and M18 at the same time: tests/test_content.py may fail only for their missing files; everything else in `uv run pytest -q` must pass.
````
