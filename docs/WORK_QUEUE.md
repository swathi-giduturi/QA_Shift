# Work queue

Ordered work the coordinator runs automatically, one item at a time, across usage-limit resets.
Status values: pending, running, done, blocked. Each item lists its helper model and done criteria.
Every item ends with: `uv run pytest -q` passing, app restarted with default settings,
`uv run python scripts/export_html.py`, and a line in docs/SESSION_NOTES.md. Content items follow
content/CONTENT_GUIDE.md (v2 depth, Essentials box, balanced quiz options, attack strings only in
code blocks, no literal "TASK: " markers) and docs/drafts/REWRITE_BRIEF.md.

## Token and model policy (owner asked 2026-12-01: limits are being hit)

- Helpers default to Sonnet. Use Opus only for a design-heavy app build that Sonnet has already failed at; never for content, close-out or resumes.
- One helper at a time. Give it a narrow brief: the exact files to read (not "read everything"), a hard scope, and "stop and report" instead of exploring. Split big items into two smaller helpers rather than one long one.
- Content items: cap at 4 lessons per helper; lessons 3,000-3,500 words; run commands once, not repeated sweeps.
- The coordinator closes out with targeted tests (content, paths, the item's own test file); the full suite runs once per item, in the background.
- If a helper stops on a limit close to done, the coordinator checks the files on disk and finishes small remainders itself instead of resuming a large context.
- Auto-run checks every 6 hours, not 2.

## Automatic queue

| # | Status | Item | Helper | Done when |
|---|---|---|---|---|
| Q1 | done | Group the navigation into menus (backlog 71): Learn, Practise, Operate, Lab mode; keep all data-testid attributes; works at phone width | Sonnet | Nav fits one row on desktop; tests pass; browser check |
| R1 | done | Real-model track on Ollama (analysis rec 2, backlog 1; approved by the course owner on 2026-11-26, including the install and the ~2 GB model download): install Ollama with `brew install ollama`, run `ollama serve` in the background, `ollama pull llama3.2`; start a second app instance with `QA_SHIFT_PROVIDER=ollama` on another port; verify every model-backed feature (tutor, classifier JSON, judge JSON, agent and coach JSON protocol, grader, test generator) and fix provider-side robustness (JSON extraction, timeouts, clear errors) without changing demo behaviour; add pytest tests marked `ollama` that skip when Ollama is not running; then add a measured "On a real model" section to lessons 3.3, 11.2 and Labs 4, 5, 6, 8, 10 and 12 comparing real-model results with the demo (variance, refusals, injection success, judge agreement), labelled with model name and date | Opus | All features work on Ollama or have a documented limitation; `uv run pytest -q` passes with and without Ollama running; lesson sections use real measured numbers |
| Q2 | done | Certification map and free companions (analysis recs 5 and 6): new module `ref` with lessons "ISTQB CT-AI v2.0 map", "ISTQB CT-GenAI map" and "Free companion courses by module", mapping chapters to QA Shift lessons and listing the best free external course per module (verify every link and claim by fetching the page; mark unverified) | Sonnet | Module in course.yaml (phase 6 or an appendix phase), lessons pass content tests |
| Q3 | done | Tool Labs, app side (rec 3): make DeepEval, promptfoo, RAGAS, Arize Phoenix (local) and PyRIT or Giskard runnable against QA Shift with the demo model where possible (local judge shims, OpenAI-compatible endpoint if needed); add a dev extra in pyproject; document setup | Opus | Each tool runs one example against the app in tests or a smoke script; nothing requires a paid key |
| Q4 | done | Tool Labs, content: module "Tool labs" with one lesson-lab per tool built on Q3 | Sonnet | Lessons, quiz, labs pass tests; every command run |
| Q5 | done | Testing classic ML models and data, app side (rec 4): small classifier service in the app (training data, model, predict endpoint, data-quality and drift planted bugs) | Opus | Endpoint, lab bugs, tests |
| Q6 | done | Testing classic ML models and data, content: module with data validation, labelling quality, slice metrics, robustness and adversarial inputs, model and data drift, ML pipeline testing, lab, quiz; align with ISTQB CT-AI chapters 5-7 | Opus | Module passes tests; update the CT-AI map from Q2 |
| Q7 | done | AI-for-testing extensions (rec 7): hands-on MCP server testing and agentic UI testing lessons; one lesson on multimodal and voice testing; one lesson on guardrail frameworks and AI supply-chain risk | Sonnet | Lessons added to M17/M11, tests pass |
| Q8 | done | Auto-checked labs and completion records (rec 8): a `check.py` per lab that verifies learner artefacts, and a completion record page | Sonnet | Checks for at least Labs 2, 6, 8, 10, 12, 16; record page |
| Q9 | done | Multimodal and voice, app side (owner asked 2026-11-27): free local models only. Vision via Ollama (small model such as moondream), speech-to-text via faster-whisper (tiny/base), text-to-speech via Piper or macOS `say`; add small image/audio fixture sets (generated or openly licensed, licence noted), endpoints or tool_labs scripts for image Q&A, OCR-style extraction, transcription and TTS round-trip, with planted lab bugs (e.g. image prompt injection obeyed, WER regression on accented/noisy slice, wrong language, latency spike); new optional extra; tests skip when models are missing. Model downloads (~2 GB: moondream, faster-whisper tiny/base, one Piper voice, Python packages) approved by the owner on 2026-11-27 | Opus | Each modality runs end to end on this laptop; bugs detectable in tests; nothing needs a paid key |
| Q10 | done | Multimodal and voice, content: new module (vision, OCR/documents, STT, TTS, image-based injection, accessibility) with lessons, a lab against Q9, quiz; replace the illustrative WER table in 17.8 with measured numbers | Sonnet | Module passes tests; every command run with measured output |

## Needs the course owner (not automatic)

| Item | Why it needs you |
|---|---|
| Commit and push to GitHub | Only you can decide the repository and push |
| Human expert review of all content (backlog 4, 20, 46, 51, 65, 72) | Accuracy sign-off |
| Pilot with 2-3 learners (backlog 5) | Real people |
| Claude provider test (backlog 2) | Needs your API key and spend |
| Short videos (rec 9) | Recording |
