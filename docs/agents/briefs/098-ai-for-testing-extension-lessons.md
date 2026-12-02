# AI-for-testing extension lessons

- Launched: 2026-11-27 01:23 UTC
- Model: sonnet
- Agent type: general-purpose

## Brief

````text
You are writing course content for QA Shift, a FastAPI learning platform at /Users/coschool/Documents/Manual_2_AI_QA. It teaches manual and Selenium/Java/Cucumber testers to become AI QA engineers. Your work item is Q7 in docs/WORK_QUEUE.md: "AI-for-testing extensions". Add hands-on lessons on testing an MCP server and on agentic UI testing, one lesson on multimodal and voice testing, and one lesson on guardrail frameworks and AI supply-chain risk, placed in M17 and M11.

Read first:
- docs/WORK_QUEUE.md (the rules in its header).
- content/CONTENT_GUIDE.md. It sets the v2 depth standard, requires an Essentials box at the top of every lesson and balanced quiz option lengths, says attack strings appear only inside code blocks, and forbids a literal "TASK: " marker.
- docs/drafts/REWRITE_BRIEF.md.
- content/course.yaml.
- The existing m17 and m11 lessons and quizzes (content/lessons/m17/, content/lessons/m11/, content/quizzes/m17.yaml, content/quizzes/m11.yaml), so you do not repeat them and the numbering continues.
- docs/API.md, to see which app features labs can target (the agent tool protocol, the guard, the secure tutor canary, traces).
- docs/COMPETITIVE_ANALYSIS.md, recommendation 7.

Deliver:
1. **MCP server testing (hands-on, M17).** Build a tiny MCP server that exposes a few QA Shift read-only tools, such as course search and lesson fetch. Put it under tool_labs/mcp/ or examples/, or show it inline in the lesson; use the official `mcp` Python SDK only if it installs cleanly as an optional extra, otherwise use a minimal JSON-RPC stdio implementation. Then teach how to test it: schema and contract tests, tool description quality, error paths, tool poisoning and prompt injection through tool output, permission scope, and testing with the MCP Inspector (`npx @modelcontextprotocol/inspector`) if it runs. Run everything you show and use measured output.
2. **Agentic UI testing (hands-on, M17).** Cover agents that drive a browser (computer use, Playwright MCP, browser agents): how to test them, flakiness, non-determinism, oracles, and safety boundaries. Include a runnable exercise against the QA Shift UI using Playwright for Python if it installs, comparing a scripted Playwright test with an LLM-driven step. If you cannot run the LLM-driven part, say so plainly and keep the deterministic part runnable.
3. **Multimodal and voice testing (one lesson).** Cover image, OCR and document inputs, speech-to-text and text-to-speech, word error rate, accents and noise, latency, and accessibility. Give a small runnable WER computation; no paid APIs.
4. **Guardrail frameworks and AI supply-chain risk (one lesson, M11).** Cover NeMo Guardrails, Guardrails AI, Llama Guard and similar tools: what each does, how to test them, and false positive and false negative rates. Also cover supply-chain risk: model and dataset provenance, pickle and safetensors, poisoned models, typosquatted packages, an AI-BOM, and the OWASP LLM Top 10 supply-chain entry. Verify every factual claim about a tool by fetching its official page, and mark anything you could not verify.
5. Register the lessons in content/course.yaml with honest minutes labels, and add 2-4 balanced questions to each touched module's quiz.
6. Optional dependencies go in a new pyproject extra, never in the core dependencies. Tests for them must skip when the dependency is missing.
7. `uv run pytest -q -m "not tools"` must pass.

Rules:
- Run your own app instances on ports 8051-8059 only.
- Make only read-only calls to the server on :8000 and do not restart it.
- Before killing any process, check that it is yours.
- Stop everything you start.
- Do not edit docs/WORK_QUEUE.md and do not commit.
- Never publish which bugs a mystery seed selects.
- Keep the user's personal details out of anything sent externally.

Final report: files changed, where each lesson went, word counts, commands run with results, and anything not verified.
````
