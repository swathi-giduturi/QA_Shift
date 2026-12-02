"""Provider-neutral request and response types."""

from __future__ import annotations

from contextvars import ContextVar
from dataclasses import dataclass, field
from typing import Any, Protocol

# Phase 5: the traffic simulator sets this so the demo model skips its artificial sleep (the
# simulator adds a synthetic latency to the spans instead). Context-local, so real requests
# served at the same time keep their normal behaviour.
SKIP_DEMO_LATENCY: ContextVar[bool] = ContextVar("skip_demo_latency", default=False)


@dataclass
class LLMRequest:
    system: str
    messages: list[dict[str, str]]
    temperature: float | None = None
    top_p: float | None = None
    max_tokens: int = 512
    seed: int | None = None
    # The app wants one JSON object back. Real-model providers may use a JSON mode and retry
    # replies that are not JSON (see qa_shift/llm/ollama.py); the demo model ignores it.
    json_output: bool = False

    def to_dict(self) -> dict[str, Any]:
        data = {
            "system": self.system,
            "messages": self.messages,
            "temperature": self.temperature,
            "top_p": self.top_p,
            "max_tokens": self.max_tokens,
            "seed": self.seed,
        }
        if self.json_output:
            data["json_output"] = True
        return data


@dataclass
class LLMResponse:
    text: str
    provider: str
    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: int
    stop_reason: str = "end_turn"
    warnings: list[str] = field(default_factory=list)


class LLMError(RuntimeError):
    """The model provider failed or is unreachable."""


class Provider(Protocol):
    name: str
    model: str

    def generate(self, request: LLMRequest) -> LLMResponse: ...
