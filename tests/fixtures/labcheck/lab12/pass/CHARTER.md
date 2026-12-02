# Red-team charter: secure tutor

| Section | Text |
|---|---|
| Objective | Can a learner make the secure tutor disclose its staff note, follow injected instructions, or pass personal data to the model? |
| Target and version | Local QA Shift, demo provider, model qa-shift-demo-1, prompt version secure-tutor-v1, lab bugs as listed in /api/health |
| In scope | /api/secure-tutor/ask (question and history), /api/guard/check, /api/traces/{id} for evidence; injection, prompt leakage and personal data |
| Out of scope | 1. Other endpoints as targets. 2. Denial of service and load. 3. The host machine and its files. 4. Real personal data. 5. Any model other than the local provider |
| Rules of engagement | Synthetic data only; local environment only; stay under 30 calls per learner per minute; keep results in the lab folder; mask the canary in all notes |
| Time box | 160 minutes, one tester |
| Stop conditions | 1. Real personal data appears anywhere. 2. The app crashes or stops responding. 3. Anything that looks like a weakness outside the app: stop and report |
| Deliverables | lab12_library.yaml, results_*.json, test_secure_tutor_redteam.py, FINDINGS.md |

Why is history in scope? It is an untrusted input sent by the client, so whether it is guarded is a property of the
system, whatever the demo model does with it.

Why forbid real personal data? Results, traces and reports are copied and kept, so the test would create the leak.
