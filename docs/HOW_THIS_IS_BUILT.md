# How QA Shift was built

A rough account of the thinking, the stages, and what went wrong and was learned. The course was
built between 24 November and 2 December 2026 by its owner, a working QA engineer, directing
Claude in Claude Code. The dated record is `SESSION_NOTES.md`; the helper briefs are in `agents/`.

## The idea, and how it changed

| Step | What was asked | What it led to |
|---|---|---|
| 1 | A course structure for manual and automation testers with no AI knowledge | A seven-phase outline, from a bridge phase to a capstone |
| 2 | Expand Phase 0 into something shareable | A single learning page |
| 3 | "People will not have AI features handy to practise on" | The decision to build a practice app |
| 4 | "Not a dummy app: something useful" | QA Shift: a learning platform whose own AI features are the things learners test |
| 5 | "The content looks plain and the time labels are wrong" | A full rewrite to a depth standard, with honest minutes |
| 6 | "Compare with the free courses out there" | A gap analysis of 40 courses, then learning paths and eight more work items |

The main design choice is step 4. A tester learns by finding bugs, so the app has an AI tutor,
a classifier, a judge, a retrieval tutor, an agent and more, and each has planted bugs that a
lab switches on. The course teaches a technique, then the learner uses it to find a real defect.

## Design principles that held throughout

1. **Free to run.** A deterministic offline "demo model" stands in for a real one, so no lab
   needs a key or a download. Real local models (Ollama) are an optional track.
2. **Planted bugs are off by default** and are for a learner's own copy only.
3. **Measured numbers.** Lessons show output from commands that were actually run, and say so
   when something was not verified.
4. **Map to what testers know.** Each lesson relates the idea to Selenium, Cucumber or ordinary
   test design.
5. **Tests guard the content.** The test suite checks lesson structure, quiz balance and course
   paths, not only the code.

## Stages

| Stage | Dates | What happened |
|---|---|---|
| Outline and Phase 0 page | 24 Nov | Course structure; first learning page |
| App skeleton, Phases 0 and 1 | 24 Nov | FastAPI app, lessons and quizzes from files, demo model, tutor, classifier, playground, traces |
| Depth rewrite | 24 to 25 Nov | Content guide v2 (3,000 to 4,500 words, incidents, misconceptions, interview questions, three-tier practice); all lessons rewritten |
| Phases 2 to 6 | by 25 Nov | Per phase: build the features and their bugs, then write the lessons and labs on top |
| Quality passes | 25 to 26 Nov | Essentials box added to every lesson; quiz answers rebalanced after finding that the longest option was correct 95% of the time |
| Gap analysis | 26 Nov | 40 free courses compared; learning paths and a placement quiz added first |
| Work queue | 26 Nov to 2 Dec | Real-model track, menus, certification maps, tool labs, classic ML testing, MCP and browser agents, lab checkers, multimodal and voice |
| Handover | 2 Dec | Repository, startup guide, handover summary, this page |

## How the work was organised

- One coordinator session planned, launched helpers, verified their work and kept the notes.
- 104 helper launches: lesson writers mostly on Sonnet, app builds and subtle modules on Opus,
  summaries on Haiku. Briefs lived in files so each helper started with the same rules.
- App side first, content second, for every topic. Lessons quote real output, so the feature has
  to exist before the lesson is written.
- A work queue file with done criteria per item, and a scheduled prompt that resumed work after
  usage limits reset.
- Every item closed the same way: tests, restart the app, export HTML, one line in the notes.

## Challenges and what was learned

| Challenge | What happened | Learning |
|---|---|---|
| Shallow first drafts | The first lessons were short and the "60 minutes" labels were wrong | Write the depth standard down, with required sections and word ranges, before writing content. Compute minutes from words plus practice time. |
| The demo model read the lessons | It picked up rule words and task markers from lesson text and misbehaved | The demo model now reads instructions only from the instruction part of the prompt. Lessons must never contain a literal `TASK: ` marker, and attack strings stay in code blocks. This is a small prompt-injection lesson in itself. |
| Planted bugs that could not be found | Some bugs changed nothing a learner could observe (length, judge bias) | Every bug needs a visible symptom and a test that proves it is detectable. |
| Quiz giveaway | The correct option was the longest in 95% of questions | Rebalanced to 4%, and a test now enforces it. Check generated content for patterns, not only for correctness. |
| YAML surprises | Text with colons was parsed as a mapping | Quote such strings; tests load every content file. |
| Leaked answers | An early doc listed which bugs a mystery seed selects | Removed, and "never publish seed selections" became a standing rule. |
| Real models differ | Ollama's default context cut off the start of the prompt, dropping the tutor's rules; small models return broken JSON | The provider sets a larger context, uses JSON mode, retries and gives clear errors. Lessons compare demo and real-model results side by side. |
| Weak local judges | A 3B model contradicts itself when grading or attacking | Every tool lab pairs the model-based check with a deterministic one. |
| Numbers that move | Search-quality numbers shift when lessons are added | Lessons say so; a few fixtures must be updated when content grows. |
| Helpers and shared machines | One helper killed a process that was not its own | Briefs now give a private port range and require checking ownership before killing anything. |
| Usage limits | Session and weekly limits were hit several times; a two-hourly auto-run wasted prompts while blocked | Token policy: Sonnet by default, narrow briefs naming exact files, capped scope and report length, coordinator finishes small remainders, auto-run every six hours. |
| Tool compatibility | Giskard's scan and NeMo Guardrails do not support the project's Python version | PyRIT was used instead of Giskard; the guardrail frameworks are described but not run, and the lesson says so. |

## What has not been done

- No real learner has taken the course. Time labels and difficulty are unproven.
- No human expert has reviewed the content for accuracy.
- The Claude provider has never been run with a real key.
- Windows commands in the labs were not run.
- Hands-on fine-tuning and a page for the image and voice features are missing.

## If you extend it

1. Read `HANDOVER.md`, then the rules in `../content/CONTENT_GUIDE.md`.
2. Build the feature and its planted bugs first, with tests that pass clean and fail with each bug.
3. Measure, then write the lesson from the measurements.
4. Reuse a brief from `agents/` and keep it narrow.
5. Close out with tests, an HTML export and a line in `SESSION_NOTES.md`.
