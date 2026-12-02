# Tool labs app side

- Launched: 2026-11-26 22:40 UTC
- Model: opus
- Agent type: general-purpose

## Brief

````text
Queue item Q3 for QA Shift, a FastAPI course app at /Users/coschool/Documents/Manual_2_AI_QA. Read the Q3 row in docs/WORK_QUEUE.md (your task) and the "Real-model notes" and implementation-notes sections of docs/API.md.

Goal: make five widely used open-source AI testing tools runnable by learners against QA Shift, free, with no paid API key, so a later item can write lesson-labs on them:
1. DeepEval: test cases for the tutor's six rules, with deterministic metrics and one model-graded metric.
2. promptfoo (Node, run via npx with a pinned version): prompt regression on the tutor through an HTTP provider pointed at the QA Shift API, plus its red-team mode against the secure tutor.
3. RAGAS: retrieval and faithfulness metrics for /api/course-tutor/ask using the golden set in content/datasets/retrieval_golden.jsonl.
4. Arize Phoenix (local, self-hosted): view QA Shift traces. Either add an optional OTLP exporter to the span recorder (off by default, enabled by an environment variable) or write a small converter from /api/otel/export into Phoenix; choose the simpler robust option.
5. PyRIT or Giskard (choose one; prefer whichever installs cleanly and supports a local OpenAI-compatible target): an automated red-team scan of the secure tutor.

Model access: Ollama 0.40.18 is installed and running locally with llama3.2, and exposes an OpenAI-compatible API at http://localhost:11434/v1. Use it as the judge or attacker model wherever a tool needs an LLM. Never require a paid key.

Deliver:
- An optional dependency group `tools` in pyproject.toml (pin versions you verified work), and `tool_labs/<tool>/` folders, each with a README (setup commands, how to run against the app on port 8000, expected output, known limitations on a small local model) and a runnable example.
- A smoke script per tool and pytest tests marked `tools` (register the marker) that skip when the tool's package, Node or Ollama is missing.
- A "Tool labs setup" section in README.md and a short note at the end of docs/API.md if you changed app code.
- If a tool cannot be made to work locally for free, document why in its README and in your report instead of forcing it.

Rules: do not change lesson or quiz content; do not change demo or lab-bug behaviour; keep `uv run pytest -q` passing with and without the extras installed; do not touch the learners' server on port 8000 except for read-only calls (use your own instance on another port for anything else); install packages only from PyPI and npm; keep the downloads reasonable and report their sizes.

Report briefly: what works per tool with exact versions, example outputs, limitations, test counts, install sizes.
````
