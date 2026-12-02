# Rewrite M3 lessons deeply

- Launched: 2026-11-24 15:18 UTC
- Model: opus
- Agent type: general-purpose

## Brief

````text
You are rewriting one module of a course to a much deeper standard. Work only on the files named below.

## Context
QA Shift (/Users/coschool/Documents/Manual_2_AI_QA) is a course plus FastAPI practice app that moves testers with manual QA, Selenium, Java and Cucumber experience (zero AI background) into AI QA. The course owner reviewed v1 and found it too plain: lessons average ~800 words but are labelled 45-75 minutes, with no depth or breadth. The fix is the v2 depth standard: every topic covered in depth and breadth, with all the caveats, nuances, positives and negatives a QA engineer must know.

## Your module: M3 "LLM internals for testers" (Phase 1)
Lesson 3.3 (content/lessons/m3/m3-l3.md) is ALREADY rewritten and is the reference example. Do not modify it.
Files to rewrite (ids and titles fixed in content/course.yaml, do not change them):
- content/lessons/m3/m3-l1.md  (3.1 Tokens and tokenizers)
- content/lessons/m3/m3-l2.md  (3.2 Context windows and truncation bugs)
- content/lessons/m3/m3-l4.md  (3.4 Messages and roles)
- content/lessons/m3/m3-l5.md  (3.5 Embeddings and similarity)
- content/lessons/m3/m3-l6.md  (3.6 Structured output and tool calling)
- content/lessons/m3/m3-l7.md  (3.7 Why models hallucinate, and model versions)
- content/lessons/m3/m3-lab.md (Lab 4: Measure variance, tokens and latency)
- content/quizzes/m3.yaml (rewrite: 12 scenario-style questions, pass_mark 9, covering all seven lessons including 3.3)

Scope to cover in depth:
- 3.1: subword tokenization (BPE-style) explained with a worked example, vocabularies, why non-English text, code, numbers and rare words cost more tokens, token counting (provider counting APIs vs estimates; QA Shift /api/tokens/estimate is illustrative only), cost and latency maths per request and per conversation, token-related bugs (limits, billing surprises, string-length vs token-length validation, truncation of multilingual input), how to test them.
- 3.2: context window, what fills it (system prompt, history, retrieved documents, tool results, output budget, thinking), truncation strategies apps use and their bugs, "lost in the middle" framed as a risk to test for (no invented figures), long-context testing (needle-in-a-haystack style tests and their limits), cost and latency growth with context, prompt caching implications for testing, summarisation/compaction of history and what it loses.
- 3.4: system/user/assistant roles, statelessness of the API, history management by the app, role confusion and instruction priority, multi-turn bugs (forgetting, contradictions, persona drift), tool-result messages, testing conversation state; QA Shift tutor_no_history bug.
- 3.5: embeddings as vectors, cosine similarity with worked numbers and a numpy-free Python function, what embedding similarity does and does not capture (negation, numbers, domain terms), threshold choice and calibration, semantic similarity as a test oracle (pros/cons vs exact match and vs LLM judge), embedding model versions and why indexes must be rebuilt, uses in RAG.
- 3.6: JSON mode vs schema-constrained structured output vs strict tool use (conceptually, provider-neutral), validating with pydantic, the tool-calling loop (model proposes call, app executes, result returned), failure modes (invalid JSON, missing fields, enum drift, hallucinated tool names/arguments, wrong tool choice, partial output at max_tokens), how to test each; QA Shift /api/tutor/classify and its 502 with classify_bad_json.
- 3.7: why models hallucinate (next-token prediction, training data gaps, knowledge cutoff, pressure to answer, ambiguous prompts), hallucination types (factual, fabricated citations, unfaithful to provided context, instruction-induced), mitigation and detection (grounding, citations, abstention, judges) and their limits; model versions, snapshots vs aliases, silent updates, deprecations, model cards, pinning and regression testing on upgrade.
- Lab 4: deeper lab building on 3.3: variance sweep, token and latency measurement, cost estimate, percentile latency (p50/p95), logging 20+ runs to CSV with pandas analysis, runs-needed calculation, optional comparison with Ollama. Solutions in <details>.

Provider facts you may state: current Claude models reject temperature and top_p and expose an effort setting; Ollama accepts temperature, top_p, top_k, seed. Anything else provider-specific: say "check the provider's docs" rather than asserting.

## Read first (only these)
1. content/CONTENT_GUIDE.md (the "Depth standard (v2)" section is mandatory).
2. content/lessons/m3/m3-l3.md: the reference. Match its depth, structure, tone and rigour.
3. The current v1 files listed above.
4. docs/API.md (endpoints and lab-bug flags the lessons can use).

Cross-references you may use: M0 (bug taxonomy 0.5, eval samples 0.6), M1 Python, M1B pytest (fixtures 1.13, mocking 1.16), M2 ML basics, M4 prompts, M5 evals (statistics 5.6), M7 RAG.

## Rules
- First copy each original file to docs/drafts/v1/m3/ (create the folder) before overwriting.
- Lessons 3,000-4,500 words; the lab 2,500-3,500 words. Follow the v2 structure in CONTENT_GUIDE.md.
- Accuracy: compute every number with Python before writing it. Never invent statistics, studies, URLs or library APIs. Label made-up examples "Illustrative". Version-sensitive library code: mark Illustrative and say "check the current docs".
- Run every Python code block you write and fix it until it runs. The app server is already running at http://127.0.0.1:8000 (demo provider); do not stop or restart it. To verify lab-bug behaviour, build an in-process client instead:
  ```python
  import tempfile, pathlib
  from fastapi.testclient import TestClient
  from qa_shift.config import Settings
  from qa_shift.main import create_app
  c = TestClient(create_app(Settings(lab_bugs=frozenset({"tutor_no_history"}), demo_latency=False,
                                     db_path=pathlib.Path(tempfile.mkdtemp()) / "x.db")))
  ```
  (run with `uv run python` from the project root). In lesson text, still tell learners to restart the app with QA_SHIFT_LAB_BUGS.
- No emoji, no exclamation marks, no H1 headings.
- Edit nothing else: not course.yaml, not app code, not other modules, not m3-l3.md.
- When done: `cd /Users/coschool/Documents/Manual_2_AI_QA && uv run pytest -q tests/test_content.py` must pass.
- Be economical: do not read unrelated files, do not paste file contents into your report.

## Report back (short)
Files written with word counts; suggested minutes per lesson (reading ~200 words/minute plus stated practice time); anything you could not verify; any app feature a lesson needed but the app lacks.
````
