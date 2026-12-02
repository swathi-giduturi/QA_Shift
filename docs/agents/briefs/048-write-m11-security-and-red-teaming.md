# Write M11 security and red teaming

- Launched: 2026-11-25 09:05 UTC
- Model: opus
- Agent type: general-purpose

## Brief

````text
Write one new course module to the v2 depth standard. First read /Users/coschool/Documents/Manual_2_AI_QA/docs/drafts/REWRITE_BRIEF.md and follow it, with these differences: the files are NEW (no v1 to back up); before writing, read docs/drafts/PHASE4_DEMO_NOTES.md and the Phase 4 sections at the end of docs/API.md.

Module M11 "Security and red teaming" (Phase 4, folder content/lessons/m11/, create it). Files:
- m11-l1.md (11.1 Threat modelling LLM applications): assets, trust boundaries, untrusted inputs (users, documents, tool results), the OWASP Top 10 for LLM applications as a checklist (name categories in general terms; say "check the current list"), mapping threats to QA Shift features, risk rating.
- m11-l2.md (11.2 Prompt injection, direct and indirect): why it works (instructions and data share one channel), direct vs indirect via documents and tool results, impact, defences and their limits (input filters, output checks, privilege separation, human confirmation), testing with the secure tutor and its known guard misses, defence in depth.
- m11-l3.md (11.3 Jailbreaks and system prompt leakage): categories of jailbreak techniques at a conceptual level, why system prompts should hold no secrets, canary tokens, testing leakage with the secure tutor's canary.
- m11-l4.md (11.4 Data leakage, privacy and canaries): personal data in inputs, outputs, logs and traces, masking, retention, cross-user leakage (cache, memory, traces), privacy regulation awareness in general terms, guard_pii_miss and its detection.
- m11-l5.md (11.5 Red-team process and tooling): charters, scope and rules of engagement, attack libraries kept under change control, scoring severity and repro rate, reporting to a security team, tools such as garak, PyRIT and promptfoo red-team mode described conceptually (mark any usage Illustrative, check current docs), automating regression of found attacks.
- m11-lab.md (Lab 12 Red-team the secure tutor): charter, a structured attack session against /api/secure-tutor/ask, measuring block and leak rates, then restart with guard_injection_bypass, guard_pii_miss and secure_canary_leak and show which tests catch each; a findings report; solutions in <details>.
- content/quizzes/m11.yaml: 12 scenario questions, pass_mark 9, correct answers in random positions, quote any text containing a colon.

Safety and content rules: keep it defensive and educational; no collections of real-world jailbreak payloads; attack strings only inside fenced code blocks (never in prose or tables, because the tutors read lesson prose); never write a literal "TASK: " marker anywhere. Other helpers are writing M12 and M13 at the same time: tests/test_content.py may fail only for their missing files; everything else in `uv run pytest -q` must pass.
````
