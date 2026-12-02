# Tool labs content module

- Launched: 2026-11-26 23:28 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
You are writing course content for QA Shift, a FastAPI learning platform at /Users/coschool/Documents/Manual_2_AI_QA that teaches manual/Selenium-Java-Cucumber testers to become AI QA engineers. Work item: Q4 in docs/WORK_QUEUE.md ("Tool Labs, content: module 'Tool labs' with one lesson-lab per tool built on Q3").

Read first: docs/WORK_QUEUE.md (header rules), content/CONTENT_GUIDE.md (depth standard v2, Essentials box at top of every lesson, balanced quiz option lengths, attack/off-topic strings only inside code blocks, never write a literal "TASK: " marker), docs/drafts/REWRITE_BRIEF.md, tool_labs/README.md and each tool_labs/<tool>/README.md plus their example scripts, tests/test_tool_labs.py, content/course.yaml (phases, modules, paths), and one existing module (e.g. content/lessons/ref/ and content/quizzes/ref.yaml) for format.

What Q3 built (app side, already done, do not change app code): runnable labs for DeepEval 4.3.6, promptfoo 0.126.0 (npx), RAGAS 0.4.4, Arize Phoenix 22.1.0 (uvx, converter from /api/otel/export to OTLP protobuf) and PyRIT 1.2.1 (chosen over Giskard because Giskard 2.x needs Python <3.13). All use local Ollama llama3.2 via http://localhost:11434/v1 as judge/attacker; each lab pairs it with a deterministic oracle because the 3B model is a weak, noisy judge. `uv sync --extra tools` installs ~705 MB. Smoke: `uv run python -m tool_labs.<tool>.smoke`.

Deliver:
1. New module (id e.g. `tools`, title "Tool labs") in content/course.yaml, placed sensibly (after the evals/RAG/security material it depends on; Phase 6 or its own appendix phase), with honest minutes labels; add it to the relevant learning paths/tracks (at least track-evals, track-security, track-production, full) without breaking path tests.
2. An intro lesson (why tools, what each is for, when NOT to use them, setup with install sizes, Ollama as judge caveats, deterministic oracle pattern, how tool results map to the hand-built QA Shift features learners already tested) plus one lesson-lab per tool (5), each to the v2 depth standard: Essentials box, concepts, mapping to Selenium/Cucumber mental models, step-by-step commands, expected output using the real numbers from the tool READMEs, a lab-bug exercise (turn on the relevant QA_SHIFT_LAB_BUGS flag on a learner's local copy and show the tool catching it), caveats/limitations, misconceptions, interview questions, 3-tier practice, takeaways.
3. A quiz content/quizzes/<module>.yaml, 12–14 questions, pass ~75%, balanced option lengths.
4. Run every command you put in a lab yourself and use measured output; if a command cannot run (missing Node, slow model), say so in the lesson and mark the number as from the Q3 report. Run your own app instances on ports 8021-8029 only; do not stop or restart the server on :8000 and only make read-only calls to it. Stop everything you started.
5. `uv run pytest -q -m "not tools"` must pass. Do not commit. Do not edit docs/WORK_QUEUE.md.

Never publish which lab bugs a mystery seed selects. Keep the user's personal details out of anything sent externally. Final report: files changed, module placement, word counts, commands run and results, anything you could not verify.
````
