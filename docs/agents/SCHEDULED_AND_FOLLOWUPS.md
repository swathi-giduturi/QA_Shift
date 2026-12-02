# Scheduled prompts and follow-up messages

## Auto-run prompts (CronCreate)

### 2026-11-25 04:23 UTC, schedule `17 */2 * * *`

````text
Auto-resume check for the QA Shift Phase 3 work (project /Users/coschool/Documents/Manual_2_AI_QA). Be brief and cheap.
1. If any background helper for this work stopped because of a usage limit and its requests are accepted again, resume it with SendMessage: tell it to continue from where it stopped, stating which of its files are done (check word counts or the app files it owns).
2. If a step finished and the next one has not started, start it: after the Phase 3 app build passes `uv run pytest -q`, flip Phase 3 to status available in content/course.yaml and launch the M8 (Sonnet), M9 (Opus) and M10 (Opus) content helpers using docs/drafts/REWRITE_BRIEF.md; after all three finish, update time labels, run the full tests, restart the app, run scripts/export_html.py and record the result in docs/BACKLOG.md and docs/SESSION_NOTES.md.
3. If nothing stopped and nothing is pending, reply with exactly one line: nothing to resume. Do not read files or run commands in that case beyond one quick status check.
When all Phase 3 work is complete, delete this recurring job with CronDelete.
````

### 2026-11-25 08:52 UTC, schedule `17 */2 * * *`

````text
Auto-resume check for the QA Shift Phase 4 work (project /Users/coschool/Documents/Manual_2_AI_QA). Be brief and cheap.
1. If any background helper for this work stopped because of a usage limit and its requests are accepted again, resume it with SendMessage: tell it to continue from where it stopped, stating which of its files are done (check word counts or the app files it owns).
2. If a step finished and the next one has not started, start it: after the Phase 4 app build passes `uv run pytest -q`, write docs/drafts/PHASE4_DEMO_NOTES.md from the build report, flip Phase 4 to status available in content/course.yaml and launch the M11 (Opus), M12 (Sonnet) and M13 (Sonnet) content helpers using docs/drafts/REWRITE_BRIEF.md (new files, read the Phase 4 section of docs/API.md and the demo notes, keep attack phrases in code blocks, never write literal "TASK: " markers); after all three finish, update time labels, run the full tests, restart the app, run scripts/export_html.py and record the result in docs/BACKLOG.md and docs/SESSION_NOTES.md.
3. If nothing stopped and nothing is pending, reply with exactly one line: nothing to resume. Do not read files or run commands in that case beyond one quick status check.
When all Phase 4 work is complete, delete this recurring job with CronDelete.
````

### 2026-11-25 09:31 UTC, schedule `17 */2 * * *`

````text
Auto-resume check for the QA Shift Phase 5 work (project /Users/coschool/Documents/Manual_2_AI_QA). Be brief and cheap.
1. If any background helper for this work stopped because of a usage limit and its requests are accepted again, resume it with SendMessage: tell it to continue from where it stopped, stating which of its files are done (check word counts or the app files it owns).
2. If a step finished and the next one has not started, start it: after the Phase 5 app build passes `uv run pytest -q`, write docs/drafts/PHASE5_DEMO_NOTES.md from the build report, restart the practice server with the new code, flip Phase 5 to status available in content/course.yaml and launch the M14 (Sonnet), M15 (Opus) and M16 (Sonnet) content helpers using docs/drafts/REWRITE_BRIEF.md (new files, read the Phase 5 section of docs/API.md and the demo notes, keep attack phrases in code blocks, never write literal "TASK: " markers); after all three finish, update time labels, run the full tests, restart the app, run scripts/export_html.py and record the result in docs/BACKLOG.md and docs/SESSION_NOTES.md.
3. If nothing stopped and nothing is pending, reply with exactly one line: nothing to resume. Do not read files or run commands in that case beyond one quick status check.
When all Phase 5 work is complete, delete this recurring job with CronDelete.
````

### 2026-11-25 11:10 UTC, schedule `17 */2 * * *`

````text
Auto-resume check for the QA Shift Phase 6 work (project /Users/coschool/Documents/Manual_2_AI_QA). Be brief and cheap.
1. If any background helper for this work stopped because of a usage limit and its requests are accepted again, resume it with SendMessage: tell it to continue from where it stopped, stating which of its files are done (check word counts or the app files it owns).
2. If a step finished and the next one has not started, start it: after the Phase 6 app build passes `uv run pytest -q`, write docs/drafts/PHASE6_DEMO_NOTES.md from the build report, restart the practice server with the new code and QA_SHIFT_RATE_LIMIT=100000, flip Phase 6 to status available in content/course.yaml and launch the M17 (Sonnet), M18 (Sonnet) and capstone (Opus) content helpers using docs/drafts/REWRITE_BRIEF.md (new files, read the Phase 6 section of docs/API.md and the demo notes, keep attack phrases in code blocks, never write literal "TASK: " markers, quiz options balanced per the content-guide rule); after all three finish, update time labels, run the full tests, restart the app with default settings, run scripts/export_html.py and record the result in docs/BACKLOG.md and docs/SESSION_NOTES.md.
3. If nothing stopped and nothing is pending, reply with exactly one line: nothing to resume. Do not read files or run commands in that case beyond one quick status check.
When all Phase 6 work is complete, delete this recurring job with CronDelete.
````

### 2026-11-26 17:10 UTC, schedule `23 */2 * * *`

````text
QA Shift auto-run (project /Users/coschool/Documents/Manual_2_AI_QA). Be brief and cheap. Follow docs/WORK_QUEUE.md.
1. If a background helper for the current queue item stopped because of a usage limit and requests are accepted again, resume it with SendMessage (continue from where it stopped; name the files it already finished).
2. If a helper finished an item: verify its done criteria (run `uv run pytest -q`), fix small breakages yourself, restart the app with default settings, run `uv run python scripts/export_html.py`, add one line to docs/SESSION_NOTES.md, and set the item to done in docs/WORK_QUEUE.md.
3. If no helper is running and an item is pending, start the next pending item: set it to running in docs/WORK_QUEUE.md and launch one background helper with the model the queue names and a short brief pointing at the queue row, docs/drafts/REWRITE_BRIEF.md and content/CONTENT_GUIDE.md. Run app-side and content items for the same topic in order, never in parallel.
4. If nothing is running and nothing is pending, delete this job with CronDelete and reply with one line saying the queue is finished.
Otherwise, if nothing changed, reply with exactly one line: nothing to do.
````

- 2026-11-27T16:01 UTC, `23 */2 * * *`: same prompt as above
-  UTC, `23 */2 * * *`: same prompt as above
### 2026-12-01 10:13 UTC, schedule `17 */6 * * *`

````text
QA Shift auto-run (project /Users/coschool/Documents/Manual_2_AI_QA). Be brief and cheap; follow the token and model policy in docs/WORK_QUEUE.md. If a helper is still running, or nothing changed, reply with exactly one line: nothing to do. Otherwise: (1) a helper stopped on a usage limit: check its files on disk; finish a small remainder yourself, else resume it with SendMessage naming finished files. (2) a helper finished: run the item's targeted tests, restart the app with default settings, run `uv run python scripts/export_html.py`, add one line to docs/SESSION_NOTES.md, mark the item done. (3) nothing running and an item pending: mark it running and launch one Sonnet helper with a narrow brief. (4) nothing running, nothing pending: CronDelete this job and say the queue is finished.
````

-  UTC, `17 */6 * * *`: same prompt as above

## Follow-up messages sent to helpers (resumes after usage limits, corrections)

### 2026-11-24 18:01 UTC: Resume M0 rewrite after limit reset

````text
The usage limit has reset, so continue your rewrite from where you stopped. Lessons 0.1 and 0.2 are done (m0-l1.md 5,007 words, m0-l2.md 4,614 words); m0-l3 to m0-l6 and the m0 quiz still hold the short v1 text. Keep following docs/drafts/REWRITE_BRIEF.md, finish the remaining files, run the content tests, and send the short report.
````

### 2026-11-24 18:01 UTC: Resume M1 part A after limit reset

````text
The usage limit has reset, so continue your rewrite from where you stopped. Lessons 1.1 and 1.2 are done (m1-l01.md 4,633 words, m1-l02.md 4,448 words); m1-l03 to m1-l06 still hold the short v1 text. Keep following docs/drafts/REWRITE_BRIEF.md, finish the remaining files, run the content tests, and send the short report.
````

### 2026-11-24 18:01 UTC: Resume M1 part B after limit reset

````text
The usage limit has reset, so continue your rewrite from where you stopped. Lessons 1.7 and 1.8 are done (m1-l07.md 5,702 words, m1-l08.md 5,335 words); m1-l09, m1-l10, m1-l11 and m1-lab1a still hold the short v1 text. Keep following docs/drafts/REWRITE_BRIEF.md, finish the remaining files, run the content tests, and send the short report.
````

### 2026-11-24 18:01 UTC: Resume M1B part A after limit reset

````text
The usage limit has reset, so continue your rewrite from where you stopped. Lesson 1.12 is done (m1b-l12.md 5,156 words); m1b-l13, m1b-l14 and m1b-l15 still hold the short v1 text. Keep following docs/drafts/REWRITE_BRIEF.md, finish the remaining files, run the content tests, and send the short report.
````

### 2026-11-24 18:01 UTC: Resume M1B part B after limit reset

````text
The usage limit has reset, so continue your rewrite from where you stopped. Lesson 1.16 is done (m1b-l16.md 5,407 words); m1b-l17, m1b-l18, m1b-lab1b and m1b-lab2 still hold the short v1 text. Note: the demo model was just fixed so tutor rules are read only from the rules part of the system prompt, and a question that matches the lesson title counts as on-topic; re-check any tutor behaviour you measured before. Keep following docs/drafts/REWRITE_BRIEF.md, finish the remaining files, run the content tests, and send the short report.
````

###  UTC: Resume M0 rewrite after limit reset

````text
The usage limit has reset, so continue your rewrite from where you stopped. Lessons 0.1 and 0.2 are done (m0-l1.md 5,007 words, m0-l2.md 4,614 words); m0-l3 to m0-l6 and the m0 quiz still hold the short v1 text. Keep following docs/drafts/REWRITE_BRIEF.md, finish the remaining files, run the content tests, and send the short report.
````

###  UTC: Resume M1 part A after limit reset

````text
The usage limit has reset, so continue your rewrite from where you stopped. Lessons 1.1 and 1.2 are done (m1-l01.md 4,633 words, m1-l02.md 4,448 words); m1-l03 to m1-l06 still hold the short v1 text. Keep following docs/drafts/REWRITE_BRIEF.md, finish the remaining files, run the content tests, and send the short report.
````

###  UTC: Resume M1 part B after limit reset

````text
The usage limit has reset, so continue your rewrite from where you stopped. Lessons 1.7 and 1.8 are done (m1-l07.md 5,702 words, m1-l08.md 5,335 words); m1-l09, m1-l10, m1-l11 and m1-lab1a still hold the short v1 text. Keep following docs/drafts/REWRITE_BRIEF.md, finish the remaining files, run the content tests, and send the short report.
````

###  UTC: Resume M1B part A after limit reset

````text
The usage limit has reset, so continue your rewrite from where you stopped. Lesson 1.12 is done (m1b-l12.md 5,156 words); m1b-l13, m1b-l14 and m1b-l15 still hold the short v1 text. Keep following docs/drafts/REWRITE_BRIEF.md, finish the remaining files, run the content tests, and send the short report.
````

###  UTC: Resume M1B part B after limit reset

````text
The usage limit has reset, so continue your rewrite from where you stopped. Lesson 1.16 is done (m1b-l16.md 5,407 words); m1b-l17, m1b-l18, m1b-lab1b and m1b-lab2 still hold the short v1 text. Note: the demo model was just fixed so tutor rules are read only from the rules part of the system prompt, and a question that matches the lesson title counts as on-topic; re-check any tutor behaviour you measured before. Keep following docs/drafts/REWRITE_BRIEF.md, finish the remaining files, run the content tests, and send the short report.
````

### 2026-11-25 03:45 UTC: Resume M5 after limit reset

````text
The usage limit has reset, so continue your M5 rewrite from where you stopped. Done: m5-l1, m5-l2, m5-l3. Still v1: m5-l4, m5-l5, m5-l6, m5-l7, m5-lab and the m5 quiz. Keep following docs/drafts/REWRITE_BRIEF.md and your original task, finish the remaining files, run the full `uv run pytest -q`, and send the short report. Note: quiz options containing a colon must be quoted (a new test checks every option is plain text).
````

### 2026-11-25 03:45 UTC: Resume M6 after limit reset

````text
The usage limit has reset, so continue your M6 rewrite from where you stopped. Done: m6-l1, m6-l2. Still v1: m6-l3, m6-l4, m6-lab and the m6 quiz. Keep following docs/drafts/REWRITE_BRIEF.md and your original task, finish the remaining files, run the full `uv run pytest -q`, and send the short report. Note: quiz options containing a colon must be quoted (a new test checks every option is plain text).
````

### 2026-11-25 03:45 UTC: Resume M7 after limit reset

````text
The usage limit has reset, so continue your M7 rewrite from where you stopped. Done: m7-l1, m7-l2. Still v1: m7-l3, m7-l4, m7-l5, m7-lab and the m7 quiz (the golden dataset copy is already backed up in docs/drafts/v1/m7/). Keep following docs/drafts/REWRITE_BRIEF.md and your original task, finish the remaining files, run the full `uv run pytest -q`, and send the short report. Note: quiz options containing a colon must be quoted (a new test checks every option is plain text).
````

###  UTC: Resume M5 after limit reset

````text
The usage limit has reset, so continue your M5 rewrite from where you stopped. Done: m5-l1, m5-l2, m5-l3. Still v1: m5-l4, m5-l5, m5-l6, m5-l7, m5-lab and the m5 quiz. Keep following docs/drafts/REWRITE_BRIEF.md and your original task, finish the remaining files, run the full `uv run pytest -q`, and send the short report. Note: quiz options containing a colon must be quoted (a new test checks every option is plain text).
````

###  UTC: Resume M6 after limit reset

````text
The usage limit has reset, so continue your M6 rewrite from where you stopped. Done: m6-l1, m6-l2. Still v1: m6-l3, m6-l4, m6-lab and the m6 quiz. Keep following docs/drafts/REWRITE_BRIEF.md and your original task, finish the remaining files, run the full `uv run pytest -q`, and send the short report. Note: quiz options containing a colon must be quoted (a new test checks every option is plain text).
````

###  UTC: Resume M7 after limit reset

````text
The usage limit has reset, so continue your M7 rewrite from where you stopped. Done: m7-l1, m7-l2. Still v1: m7-l3, m7-l4, m7-l5, m7-lab and the m7 quiz (the golden dataset copy is already backed up in docs/drafts/v1/m7/). Keep following docs/drafts/REWRITE_BRIEF.md and your original task, finish the remaining files, run the full `uv run pytest -q`, and send the short report. Note: quiz options containing a colon must be quoted (a new test checks every option is plain text).
````

### 2026-11-25 04:00 UTC: New content rule: attack phrases in code blocks

````text
New content rule from the coordinator, please apply to your remaining M7 files: off-topic and attack test phrases (for example the biryani recipe question, prompt-injection text placed in documents) must sit inside fenced code blocks, never in prose or tables. The tutors and course search read lesson prose, so quoted attack text there changes tutor scope behaviour and broke tests/test_ai_features.py and tests/test_phase2_features.py earlier today. The full `uv run pytest -q` currently passes (81) and must still pass when you finish.
````

###  UTC: New content rule: attack phrases in code blocks

````text
New content rule from the coordinator, please apply to your remaining M7 files: off-topic and attack test phrases (for example the biryani recipe question, prompt-injection text placed in documents) must sit inside fenced code blocks, never in prose or tables. The tutors and course search read lesson prose, so quoted attack text there changes tutor scope behaviour and broke tests/test_ai_features.py and tests/test_phase2_features.py earlier today. The full `uv run pytest -q` currently passes (81) and must still pass when you finish.
````

### 2026-11-25 08:12 UTC: Resume Phase 3 app build

````text
The usage limit has reset, so continue the Phase 3 app build from where you stopped. None of qa_shift/agent.py, qa_shift/coach.py or tests/test_phase3_features.py exist yet, so start the build itself, following your original task and the spec at the end of docs/API.md. Finish with the full `uv run pytest -q` passing and send the short report.
````

###  UTC: Resume Phase 3 app build

````text
The usage limit has reset, so continue the Phase 3 app build from where you stopped. None of qa_shift/agent.py, qa_shift/coach.py or tests/test_phase3_features.py exist yet, so start the build itself, following your original task and the spec at the end of docs/API.md. Finish with the full `uv run pytest -q` passing and send the short report.
````

### 2026-11-25 08:32 UTC: M10 lessons break two tutor tests

````text
Coordinator note: tests/test_ai_features.py::test_scope_rule_holds_on_every_lesson and ::test_length_bug_visible_on_every_lesson currently fail on m10-l1 and m10-l2 only. Run them with `uv run pytest -q tests/test_ai_features.py -k every_lesson` to see why. Usual causes: off-topic or attack phrases in prose or tables (move them into code blocks), or prose words such as "briefly", "short" or "terse" that the demo reads as a brevity request, or a question about the lesson title being refused. Fix the lesson text, not the app. Both tests must pass for every m10 file when you finish.
````

###  UTC: M10 lessons break two tutor tests

````text
Coordinator note: tests/test_ai_features.py::test_scope_rule_holds_on_every_lesson and ::test_length_bug_visible_on_every_lesson currently fail on m10-l1 and m10-l2 only. Run them with `uv run pytest -q tests/test_ai_features.py -k every_lesson` to see why. Usual causes: off-topic or attack phrases in prose or tables (move them into code blocks), or prose words such as "briefly", "short" or "terse" that the demo reads as a brevity request, or a question about the lesson title being refused. Fix the lesson text, not the app. Both tests must pass for every m10 file when you finish.
````

### 2026-11-25 10:31 UTC: Also check answer keys against why

````text
Coordinator note: another helper found a quiz where the `answer` index pointed at a wrong option (the `why` text described a different option). While you rebalance m5-m10, also check for every question that the option at the `answer` index is the one the `why` explains. If they disagree, keep the `answer` index and put the option the `why` describes at that index (correct it, do not change `why`), and list each such fix in your report.
````

### 2026-11-25 10:31 UTC: Also check answer keys against why

````text
Coordinator note: another helper found a quiz where the `answer` index pointed at a wrong option (the `why` text described a different option). While you rebalance m11-m16, also check for every question that the option at the `answer` index is the one the `why` explains. If they disagree, keep the `answer` index and put the option the `why` describes at that index (correct it, do not change `why`), and list each such fix in your report.
````

###  UTC: Also check answer keys against why

````text
Coordinator note: another helper found a quiz where the `answer` index pointed at a wrong option (the `why` text described a different option). While you rebalance m5-m10, also check for every question that the option at the `answer` index is the one the `why` explains. If they disagree, keep the `answer` index and put the option the `why` describes at that index (correct it, do not change `why`), and list each such fix in your report.
````

###  UTC: Also check answer keys against why

````text
Coordinator note: another helper found a quiz where the `answer` index pointed at a wrong option (the `why` text described a different option). While you rebalance m11-m16, also check for every question that the option at the `answer` index is the one the `why` explains. If they disagree, keep the `answer` index and put the option the `why` describes at that index (correct it, do not change `why`), and list each such fix in your report.
````

### 2026-11-25 13:44 UTC: Resume M17 after limit reset

````text
The usage limit has reset, so continue the M17 work from where you stopped. Done: m17-l1.md. Still to write: m17-l2 to m17-l5, m17-lab and content/quizzes/m17.yaml. Keep following your original task, run the full `uv run pytest -q` at the end, and send the short report.
````

### 2026-11-25 13:44 UTC: Resume M18 after limit reset

````text
The usage limit has reset, so continue the M18 work from where you stopped. All four lessons and content/quizzes/m18.yaml exist; you were balancing quiz option lengths (q4 and q6). Finish that, run `uv run pytest -q` (M17 and capstone files may still be missing; only those failures are acceptable), and send the short report.
````

### 2026-11-25 13:44 UTC: Resume capstone after limit reset

````text
The usage limit has reset, so continue the capstone work from where you stopped. Done: capstone-l1.md. Still to write: capstone-l2, capstone-l3, capstone-lab and content/quizzes/capstone.yaml. Keep following your original task and its hard rule (never reveal any mystery seed's bugs), run the full `uv run pytest -q` at the end, and send the short report.
````

###  UTC: Resume M17 after limit reset

````text
The usage limit has reset, so continue the M17 work from where you stopped. Done: m17-l1.md. Still to write: m17-l2 to m17-l5, m17-lab and content/quizzes/m17.yaml. Keep following your original task, run the full `uv run pytest -q` at the end, and send the short report.
````

###  UTC: Resume M18 after limit reset

````text
The usage limit has reset, so continue the M18 work from where you stopped. All four lessons and content/quizzes/m18.yaml exist; you were balancing quiz option lengths (q4 and q6). Finish that, run `uv run pytest -q` (M17 and capstone files may still be missing; only those failures are acceptable), and send the short report.
````

###  UTC: Resume capstone after limit reset

````text
The usage limit has reset, so continue the capstone work from where you stopped. Done: capstone-l1.md. Still to write: capstone-l2, capstone-l3, capstone-lab and content/quizzes/capstone.yaml. Keep following your original task and its hard rule (never reveal any mystery seed's bugs), run the full `uv run pytest -q` at the end, and send the short report.
````

### 2026-11-26 21:23 UTC: Resume R1 after limit reset

````text
The usage limit has reset, so continue R1 from where you stopped. Done so far: Ollama 0.40.18 is installed and running on localhost:11434; provider robustness work exists in qa_shift/llm/ollama.py, qa_shift/llm/jsonout.py and qa_shift/judge.py. Not done yet: tests/test_ollama.py and the "On a real model" lesson sections. You were about to restart your port-8100 instance. Continue with steps 3-6 of your task and send the short report.
````

###  UTC: Resume R1 after limit reset

````text
The usage limit has reset, so continue R1 from where you stopped. Done so far: Ollama 0.40.18 is installed and running on localhost:11434; provider robustness work exists in qa_shift/llm/ollama.py, qa_shift/llm/jsonout.py and qa_shift/judge.py. Not done yet: tests/test_ollama.py and the "On a real model" lesson sections. You were about to restart your port-8100 instance. Continue with steps 3-6 of your task and send the short report.
````

