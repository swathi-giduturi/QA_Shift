# QA Shift: startup guide

QA Shift is a course app for testers moving from manual and Selenium/Java/Cucumber work to AI QA.
You read lessons in the browser and practise by testing the app's own AI features.

The basic setup needs no API key, no model download and no payment. It takes about 5 minutes.

## 1. What you need

| Need | Version | Check with |
|---|---|---|
| Git | any recent | `git --version` |
| Python | 3.11 or newer | `python3 --version` (Windows: `python --version`) |
| uv (Python package tool) | any recent | `uv --version` |

Install uv if you do not have it: follow https://docs.astral.sh/uv/getting-started/installation/

The repository is private. Ask the owner to add your GitHub account as a collaborator first.

## 2. Get the code and start the app

Run these one at a time in a terminal (macOS, Linux, or Windows PowerShell):

```bash
git clone https://github.com/swathi-giduturi/QA_Shift.git
```

```bash
cd QA_Shift
```

```bash
uv sync
```

```bash
uv run qa-shift
```

The terminal prints `QA Shift running at http://127.0.0.1:8000`. Open that address in a browser.
Leave the terminal open while you study. Stop the app with Ctrl+C.

## 3. First steps in the app

1. Open **Learn** and take the placement quiz. It tells you which bridge lessons you can skip.
2. Pick a learning path. The **core** path is about 60 hours; the full programme is about 294 hours.
3. Start with Phase 0. Each lesson opens with an Essentials box, then the detail, then practice.
4. Use the **Practise** menu for the AI features you will test (tutor, classifier, judge, agent, and more).
5. **My record** shows the lessons, quizzes and checked labs you have finished.

## 4. Check that your setup works (optional)

```bash
uv run pytest -q -m "not tools"
```

This takes 10 to 15 minutes. Expect all tests to pass, with a few skipped for optional extras.

## 5. Settings

The app reads settings from environment variables, or from a `.env` file in the project folder
(copy `.env.example` to `.env` and edit it).

| Setting | Default | What it does |
|---|---|---|
| `QA_SHIFT_PORT` | `8000` | Port the app listens on. Change it if 8000 is busy. |
| `QA_SHIFT_PROVIDER` | `demo` | Which model answers: `demo` (built in, offline), `ollama` (free local model) or `anthropic` (paid API). |
| `QA_SHIFT_LAB_BUGS` | empty | Comma-separated planted bugs to switch on for a lab. The lab tells you which. |
| `QA_SHIFT_MM_ENGINE` | `demo` | `local` uses real image and voice models for the multimodal labs. |

Set a variable for one run like this.

macOS or Linux:

```bash
QA_SHIFT_PORT=8010 uv run qa-shift
```

Windows PowerShell:

```powershell
$env:QA_SHIFT_PORT = "8010"; uv run qa-shift
```

## 6. Optional extras (only when a lab asks for them)

| For | Install | Size |
|---|---|---|
| A real local model | Install Ollama (https://ollama.com), run `ollama pull llama3.2`, start the app with `QA_SHIFT_PROVIDER=ollama` | about 2 GB |
| Tool labs: DeepEval, RAGAS, PyRIT | `uv sync --extra tools` | about 700 MB |
| Tool lab: promptfoo | Node.js 22 or newer; the lab runs it with `npx` | about 650 MB |
| Tool lab: Phoenix | Nothing to install; the lab runs it with `uvx` | about 540 MB |
| Image and voice on real models | `uv sync --extra multimodal`, `ollama pull moondream`, then `uv run python -m qa_shift.multimodal setup` | about 2 GB |
| Browser-agent lesson | `uv sync --extra browser`, then `uv run playwright install chromium` | about 300 MB |
| MCP server lesson | `uv sync --extra mcp` | small |

Several extras can be combined: `uv sync --extra tools --extra multimodal`.

## 7. Lab rules

- Run planted bugs only on your own local copy. Never switch them on in a copy that other people use.
- Each person runs their own copy on their own machine. There is no shared server.
- Check a finished lab with `uv run python -m qa_shift.labcheck <lab> <your-folder>` (Labs 2, 6, 8, 10, 12 and 16).
- The record page is your own record of progress. It is not a certification.

## 8. Common problems

| Problem | Fix |
|---|---|
| `uv: command not found` | Install uv (step 1), then open a new terminal. |
| Port 8000 already in use | Start with another port: `QA_SHIFT_PORT=8010 uv run qa-shift`. |
| Python older than 3.11 | Run `uv python install 3.12`, then `uv sync` again. |
| "Could not reach Ollama" | Start Ollama (`ollama serve`) or go back to `QA_SHIFT_PROVIDER=demo`. |
| Answers look odd after a lab | You probably left `QA_SHIFT_LAB_BUGS` set. Restart the app without it. |
| Want a clean start | Stop the app and delete the `data/` folder. It is recreated on the next start. |

## 9. Where things are

| Path | Contents |
|---|---|
| `content/` | Lessons, quizzes, datasets and the course structure (`course.yaml`) |
| `qa_shift/` | The app |
| `tool_labs/` | Scripts for the tool labs |
| `tests/` | The test suite |
| `exports/` | Each phase as a single HTML file you can read without running the app |
| `docs/API.md` | Specification of every feature you test |
