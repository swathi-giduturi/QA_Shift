---
name: qa-shift-course-project
description: "QA Shift — user's AI QA career course + practice app at ~/Documents/Manual_2_AI_QA; where state, backlog and notes live"
metadata:
  node_type: memory
  type: project
  originSessionId: 0767c2a0-ab45-4bc7-9965-0eb44fc083a7
  modified: 2026-11-24T09:56:14.236Z
---

User is building "QA Shift": a course moving manual/Selenium/Java/Cucumber testers into AI QA, delivered as a FastAPI app whose own AI features (tutor, classifier, playground, RAG course search, LLM judge) are the practice targets, with planted lab-mode bugs (`QA_SHIFT_LAB_BUGS`).

Location: /Users/coschool/Documents/Manual_2_AI_QA. As of 2026-11-24: Phases 0-2 written (M0-M7), Phases 3-6 outline only. Start any continuation by reading docs/SESSION_NOTES.md then docs/BACKLOG.md. Run: `uv run qa-shift`; tests `uv run pytest`; HTML exports `uv run python scripts/export_html.py`.

**Why:** User said their subscription ends within days (late Nov 2026) and wanted everything saved durably in the repo, not only in chat.
**How to apply:** Keep decisions and progress in the repo docs, not just in conversation; new AI features need written rules in docs/API.md, a lab bug, demo-model support and a test. Brand tokens come from the user's "AI Quality Brand" design system.

State 2026-11-27: automatic work queue (docs/WORK_QUEUE.md Q1-Q8, R1) all done; auto-run cron deleted. Remaining items need the owner: commit/push, expert review, pilot, Claude key test, videos.

Token policy (owner, 2026-12-01): weekly/session limits get hit. Helpers on Sonnet by default, Opus only as a last resort; narrow briefs with named files; one helper at a time; coordinator finishes small remainders itself; auto-run every 6 h. Policy text lives in docs/WORK_QUEUE.md. Q9/Q10 (multimodal and voice) added 2026-11-27.
