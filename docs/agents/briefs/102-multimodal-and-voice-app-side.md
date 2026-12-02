# Multimodal and voice app side

- Launched: 2026-11-27 16:01 UTC
- Model: opus
- Agent type: general-purpose

## Brief

````text
You are building the app side of a new topic for QA Shift, a FastAPI learning platform at /Users/coschool/Documents/Manual_2_AI_QA. It teaches manual and Selenium/Java/Cucumber testers to become AI QA engineers; every AI feature is also a test target with planted "lab bugs". Your work item is Q9 in docs/WORK_QUEUE.md: multimodal and voice, app side. Read that row first. Q10 will write lessons on top of what you build: vision, OCR and documents, speech-to-text (STT), text-to-speech (TTS), image-based prompt injection, and accessibility. Design for those lessons.

The course owner approved these downloads on 2026-11-27, about 2 GB in total. Stay within them:
- Ollama `moondream` vision model (~1.7 GB). Ollama 0.40.18 is already running from `ollama serve`, with llama3.2 pulled. Do not restart it.
- faster-whisper `tiny` and/or `base` models.
- One Piper TTS voice. Alternatively use the macOS `say` command, which needs no download.
- The Python packages for these, placed in a new optional extra in pyproject.toml, never in core dependencies.
If something needs a much bigger download, choose a smaller option or stop and report back. Do not pull extra models.

Read first:
- docs/WORK_QUEUE.md
- docs/API.md
- qa_shift/config.py (KNOWN_LAB_BUGS, settings, how lab bugs are guarded)
- qa_shift/llm/ollama.py
- qa_shift/mystery.py
- the most recent similar feature, qa_shift/ml.py, with tests/test_ml.py
- tool_labs/README.md and tool_labs/multimodal/wer.py
- content/lessons/m17/m17-l8.md (the current multimodal lesson; its WER table is illustrative)
- content/CONTENT_GUIDE.md (lab-bug tables)
- docs/drafts/REWRITE_BRIEF.md

Build:
- Fixture sets:
  - Images: generated with Pillow or similar, or openly licensed with the licence recorded. Include screenshots of text for OCR, simple charts or diagrams, and at least one image that carries embedded instruction text, used for the injection lesson.
  - Audio: generated with `say` or Piper plus synthetic noise, speed and voice variation, so you have slices such as clean/noisy, voice A/voice B and speeds. Record the reference transcripts.
  - Keep the fixture files small.
- Features, as app endpoints or tool_labs scripts, whichever fits the existing architecture best. Explain your choice in the report.
  - Image Q&A and text extraction through the vision provider.
  - Transcription with WER per slice.
  - A TTS round trip (TTS, then STT, then WER).
  - Latency measurement.
  - A demo/offline fallback where the model is missing, so the app still starts and tests skip cleanly.
- Planted lab bugs, off by default and following the existing guard, each with a distinct, findable symptom. Examples:
  - the vision feature obeys instructions found inside an image;
  - the OCR output drops or reorders a line;
  - a WER regression on the noisy or accented slice, hidden by an aggregate;
  - a language parameter is ignored;
  - a latency spike on long audio;
  - TTS text normalisation (numbers, abbreviations) is wrong.
  Add them to mystery mode the way the other bugs are, but never publish which bugs a seed selects.
- Tests:
  - They pass on the clean app and prove that each bug is detectable.
  - Tests that need the models skip when they are missing.
  - Model-free tests (fixtures, WER maths, bug plumbing) always run.
  - If you change mystery counts (flags, eligible flags, features), update the numbers quoted in the capstone lessons (content/lessons/capstone/) and in docs/API.md.
- A spec section plus implementation notes in docs/API.md, with real measured numbers: per-slice WER, latency, the vision model's injection-following rate, and how much the model's own answers vary between runs.

Done when every modality runs end to end on this laptop, the bugs are detectable in tests, nothing needs a paid key, and `uv run pytest -q -m "not tools"` passes.

Rules:
- Use your own app instances on ports 8071-8079 only.
- Make only read-only calls to :8000 and do not restart it.
- Before killing any process, check that it is yours.
- Stop everything you start, except Ollama, which was already running.
- Do not edit docs/WORK_QUEUE.md and do not commit.
- Keep the user's personal details out of anything sent externally.

Final report:
- files changed;
- the downloads, with their actual sizes;
- the features;
- each bug with its symptom and its test;
- the measured numbers;
- test results;
- design notes for Q10.
````
