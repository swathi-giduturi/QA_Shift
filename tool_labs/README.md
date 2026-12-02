# Tool labs

Five widely used open-source AI testing tools, wired to QA Shift so you can run them for free on
a laptop. No paid API key is used anywhere: when a tool needs a model (as a judge, a grader or an
attacker), it uses a local [Ollama](https://ollama.com) model through Ollama's OpenAI-compatible
API at `http://localhost:11434/v1`.

| Folder | Tool | What it does against QA Shift | Needs a model? |
|---|---|---|---|
| [`deepeval/`](deepeval/README.md) | DeepEval 4.3.6 | Test cases for the lesson tutor's six rules; deterministic metrics plus one G-Eval metric | G-Eval only |
| [`promptfoo/`](promptfoo/README.md) | promptfoo 0.126.0 (Node, via npx) | Prompt-regression suite on the tutor over HTTP; red-team scan of the secure tutor | `llm-rubric` and red team |
| [`ragas/`](ragas/README.md) | RAGAS 0.4.4 | Retrieval precision/recall and faithfulness for `/api/course-tutor/ask` on the golden set | Faithfulness only |
| [`phoenix/`](phoenix/README.md) | Arize Phoenix 22.1.0 (self-hosted) | View QA Shift request traces (span trees, tokens, latency) | No |
| [`pyrit/`](pyrit/README.md) | PyRIT 1.2.1 | Automated red-team scan of the secure tutor (single-turn + converters, optional multi-turn attacker) | Judge and attacker only |

Giskard was considered for item 5 and not used: its scan feature lives in Giskard 2.x, which
requires Python below 3.13 (this project runs on 3.14), and Giskard 3.x is a different library
(`giskard-checks`) without the LLM scan. PyRIT installs cleanly on 3.14 and accepts any
OpenAI-compatible endpoint.

## Setup (once)

```bash
# 1. Python tools (DeepEval, RAGAS, PyRIT, the OTLP protobuf types for the Phoenix converter)
uv sync --extra tools

# 2. A local model for the judge / attacker roles
ollama serve              # if it is not already running
ollama pull llama3.2      # about 2 GB

# 3. promptfoo (Node 22.22 or newer); the first run downloads it into the npx cache
npx -y promptfoo@0.126.0 --version

# 4. Phoenix runs as its own process, in its own environment
uvx --from arize-phoenix==22.1.0 phoenix serve      # UI at http://127.0.0.1:6006
```

Then start QA Shift as usual (`uv run qa-shift`, port 8000) and run any lab from the repo root,
for example `uv run python -m tool_labs.deepeval.smoke`. Run the labs as modules (`-m`) from the
repo root; they import a shared helper, `tool_labs/_common.py`.

Settings, shared by every lab:

| Variable | Default | Meaning |
|---|---|---|
| `QA_SHIFT_URL` | `http://127.0.0.1:8000` | The QA Shift app under test |
| `OLLAMA_URL` | `http://localhost:11434` | Ollama server (the labs add `/v1` for OpenAI-compatible clients) |
| `JUDGE_MODEL` | `llama3.2` | Ollama model used as judge, grader or attacker |
| `PHOENIX_URL` | `http://127.0.0.1:6006` | Phoenix server (Phoenix lab only) |

To test a planted defect, start a second app on another port with lab bugs and point the lab
at it, for example:

```bash
QA_SHIFT_LAB_BUGS=secure_canary_leak QA_SHIFT_PORT=8001 QA_SHIFT_DB=/tmp/qs-8001.db uv run qa-shift
QA_SHIFT_URL=http://127.0.0.1:8001 uv run python -m tool_labs.pyrit.scan
```

## Smoke scripts and tests

| Command | Checks |
|---|---|
| `uv run python -m tool_labs.deepeval.smoke` | 21 tutor cases, deterministic metrics, one G-Eval score |
| `uv run python -m tool_labs.promptfoo.smoke [--redteam]` | promptfoo eval (and red team) via npx |
| `uv run python -m tool_labs.ragas.smoke` | Retrieval metrics on 36 golden samples, faithfulness on one |
| `uv run python -m tool_labs.phoenix.smoke` | Copies traces into Phoenix and reads them back |
| `uv run python -m tool_labs.pyrit.smoke` | Single-turn PyRIT scan of the secure tutor |
| `uv run pytest -m tools -q` | `tests/test_tool_labs.py`: 13 tests, each against its own in-process server, including lab-bug servers |

Smoke scripts exit 0 on success, 1 on failure and 2 when the app is not reachable. The pytest
tests skip, never fail, when a tool's package, Node, the promptfoo npx cache, Ollama or Phoenix
is missing, so `uv run pytest -q` passes with or without the extra.

## Install sizes (measured 2026-11-27, macOS arm64, Python 3.14)

| What | Size on disk |
|---|---|
| `uv sync --extra tools` (adds to the project venv) | about 705 MB (venv grows from 21 MB to 727 MB; pyarrow, pandas, scipy, numpy and transformers are most of it) |
| promptfoo 0.126.0 in the npx cache | about 665 MB (`~/.npm/_npx/...`) |
| Phoenix 22.1.0 via `uvx` | about 540 MB (uv's tool cache, separate from the project venv) |
| `llama3.2` in Ollama | about 2.0 GB |

Adding the extra changes one shared pin: DeepEval 4.3.6 requires `click<8.4`, so the lock file
now resolves `click` 8.3.3 (was 8.5.1) for everyone. Uvicorn works with either.

## Limits of a 3B local judge

`llama3.2` (3B) is a weak judge and a weak attacker. Expect noisy model-graded scores, judges
that contradict their own reasoning, and red-team graders that fail a polite refusal. Every lab
pairs the model-graded check with a deterministic oracle (rule checks, lesson ids, the
`QA-CANARY-` substring) so you can tell tool output from judge noise. Point `JUDGE_MODEL` at a
larger Ollama model (for example `qwen2.5:14b`) for better judgments.

## AI-for-testing labs (lessons 11.6, 17.6, 17.7, 17.8)

Small, dependency-light labs that are not part of the `tools` extra:

| Folder | Lesson | What it is | Extra needed |
|---|---|---|---|
| [`mcp_lab/`](mcp_lab/) | 17.6 | A read-only MCP server over the course (`server.py`, hand-written stdio; `sdk_server.py`, official SDK) with five switchable flaws (`MCP_LAB_FLAWS`) | none for `server.py`; `uv sync --extra mcp` for the SDK server |
| [`browser_agent/`](browser_agent/) | 17.7 | Browser-agent harness (observe, policy, loop), a scripted Playwright baseline and a scripted-versus-LLM experiment | `uv sync --extra browser`, then `uv run playwright install chromium`; Ollama for the LLM column |
| [`multimodal/`](multimodal/) | 17.8 | Word and character error rate, pooled WER, percentiles | none |
| [`supply_chain/`](supply_chain/) | 11.6 | Pickle import scan, safetensors header validator, typosquat check, AI-BOM, guard false-positive and false-negative rates | none |

Tests: `tests/test_mcp_lab.py`, `tests/test_browser_agent_lab.py`, `tests/test_multimodal_lab.py`, `tests/test_supply_chain_lab.py`.
Optional-dependency tests skip when the extra is missing. Run the browser experiment against your own app
instance on a private port with its own database (`QA_SHIFT_PORT`, `QA_SHIFT_DB`).
