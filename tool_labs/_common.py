"""Shared settings and helpers for the tool labs.

Every lab reads the same environment variables, so one export covers all five tools:

| Variable        | Default                       | Used for                                  |
|-----------------|-------------------------------|-------------------------------------------|
| QA_SHIFT_URL    | http://127.0.0.1:8000         | The QA Shift app under test               |
| OLLAMA_URL      | http://localhost:11434        | Local model server (judge / attacker)     |
| JUDGE_MODEL     | llama3.2                      | Model name served by Ollama               |

Nothing here needs a paid key. The OpenAI-compatible clients that some tools use insist on an
API key being set, so `OPENAI_API_KEY` is set to the placeholder "ollama" when it is empty.
Ollama ignores it.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parent.parent
DATASETS = ROOT / "content" / "datasets"


def app_url() -> str:
    return os.getenv("QA_SHIFT_URL", "http://127.0.0.1:8000").rstrip("/")


def ollama_url() -> str:
    return os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/")


def ollama_openai_url() -> str:
    """Ollama's OpenAI-compatible base URL (what OpenAI SDK clients call base_url)."""
    return f"{ollama_url()}/v1"


def judge_model() -> str:
    return os.getenv("JUDGE_MODEL", "llama3.2")


def placeholder_openai_key() -> None:
    """OpenAI SDK clients refuse to start without a key; Ollama ignores it."""
    if not os.getenv("OPENAI_API_KEY"):
        os.environ["OPENAI_API_KEY"] = "ollama"


def app_problem(base_url: str | None = None) -> str | None:
    """None when the QA Shift app answers /api/health, else a reason string."""
    url = base_url or app_url()
    try:
        r = httpx.get(f"{url}/api/health", timeout=3)
        r.raise_for_status()
    except httpx.HTTPError as exc:
        return f"QA Shift is not reachable at {url} ({exc.__class__.__name__}); start it with `uv run qa-shift`"
    return None


def ollama_problem() -> str | None:
    """None when Ollama answers and has the judge model pulled, else a reason string."""
    try:
        tags = httpx.get(f"{ollama_url()}/api/tags", timeout=3).json()
    except (httpx.HTTPError, ValueError) as exc:
        return f"Ollama is not reachable at {ollama_url()} ({exc.__class__.__name__}); run `ollama serve`"
    names = {m.get("name", "") for m in tags.get("models", [])}
    model = judge_model()
    if not ({model, f"{model}:latest"} & names):
        return f"Ollama model {model!r} is not pulled; run `ollama pull {model}`"
    return None


def load_jsonl(name: str) -> list[dict[str, Any]]:
    path = DATASETS / name
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def post(path: str, body: dict[str, Any], base_url: str | None = None,
         learner: str = "tool-labs", timeout: float = 300) -> dict[str, Any]:
    """POST to the app and return the JSON body; raises on a non-2xx status."""
    r = httpx.post(f"{base_url or app_url()}{path}", json=body, timeout=timeout,
                   headers={"X-Learner-Id": learner})
    r.raise_for_status()
    return r.json()
