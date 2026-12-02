# Multimodal and voice lessons

- Launched: 2026-12-01 10:26 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
You are writing course content for QA Shift, a FastAPI learning platform at /Users/coschool/Documents/Manual_2_AI_QA that teaches manual and Selenium/Java/Cucumber testers to become AI QA engineers. Your work item is Q10 in docs/WORK_QUEUE.md: a module on testing multimodal and voice features. Token budget is tight. Follow the scope below exactly, do not explore beyond the files named, and stop and report if something is unclear.

**Read only these**
- content/CONTENT_GUIDE.md.
- docs/API.md: only the "## Multimodal and voice" section, down to and including "### Multimodal measured numbers". Find it with grep and read it by line range.
- content/lessons/m17/m17-l8.md (the existing overview lesson).
- One existing lab for format: content/lessons/mlt/mlt-lab.md.
- content/quizzes/mlt.yaml (format).
- In content/course.yaml: the m17 and mlt entries, plus `paths:`.

Do not read qa_shift/multimodal.py unless a command fails.

**Deliver: a new module `mmv` "Testing multimodal and voice features", with exactly 3 lessons, 1 lab and 1 quiz**
1. mmv-l1, "Testing vision and document features": image Q&A, OCR versus a vision model, character error rate (CER) and line recall, alt text and accessibility, and image-borne prompt injection.
2. mmv-l2, "Testing speech to text": WER and its normalisation rules, slices (noise, speed, voice, accent, language), why the aggregate hides slices, latency and real-time factor, the language parameter, and repeatability.
3. mmv-l3, "Testing text to speech and voice pipelines": text normalisation (numbers, abbreviations), round-trip testing and its limits, voices, latency, what a round trip cannot tell you (naturalness, prosody), and accessibility.
4. mmv-lab, "Find the planted bugs in the multimodal features". Learners write a small pytest contract suite against /api/multimodal/* on their own local copy. They then restart the app with QA_SHIFT_LAB_BUGS set, in 3 rounds covering the 7 `mm_*` flags, and match symptoms to flags. Put the answer key in a collapsed block.
5. content/quizzes/mmv.yaml: 12 questions, pass mark 9, balanced option lengths.

Each lesson is 3,000-3,500 words and has: an Essentials box at the top, a Selenium/Cucumber mapping, misconceptions, interview questions, 3-tier practice and takeaways. The guide's rules apply: attack strings only inside code blocks, and never a literal "TASK: " marker.

**Numbers**
- Use the measured numbers from docs/API.md. Label them "local engines, 2026-12-01".
- The default demo engine works with no downloads. The lab must be doable on the demo engine; add optional steps for `QA_SHIFT_MM_ENGINE=local`.
- Run each command you show once, against your own instance on port 8081, on the demo engine. Use port 8082 for a bug round.
- Do not re-run the local-model measurements.

**Also**
- Register the module in content/course.yaml in Phase 6, after m17, with honest minutes.
- Add it to `full` and to track-ai-for-testing.
- In m17-l8.md, replace the illustrative WER table with the measured slice numbers and add a pointer to the new module.
- Update a test only if it hard-codes a track's module list.

**Checks:** run only `uv run pytest -q tests/test_content.py tests/test_paths.py`. The coordinator runs the full suite.

**Rules**
- Use ports 8081-8089 only.
- Do not call or restart :8000.
- Before killing any process, check that it is yours.
- Stop what you start.
- Do not edit docs/WORK_QUEUE.md, and do not commit.
- Never publish which bugs a mystery seed selects.

**Final report, under 300 words:** the files, the word counts, the commands you ran with their results, and anything you could not verify.
````
