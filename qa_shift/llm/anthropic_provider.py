"""Claude provider (optional). Install with: uv sync --extra anthropic

Current Claude models do not accept temperature or top_p, and they think before
answering. Depth is controlled with the effort setting instead. The provider reports
ignored sampling settings as warnings so learners can see the difference between
providers, which is itself a testing lesson.
"""

from __future__ import annotations

import time

from .base import LLMError, LLMRequest, LLMResponse

MIN_MAX_TOKENS = 2048  # thinking also uses output tokens; too small a cap truncates answers


class AnthropicProvider:
    name = "anthropic"

    def __init__(self, model: str, effort: str = "low"):
        try:
            import anthropic
        except ImportError as exc:  # pragma: no cover - depends on optional extra
            raise LLMError(
                "The anthropic package is not installed. Run: uv sync --extra anthropic"
            ) from exc
        self._anthropic = anthropic
        self.client = anthropic.Anthropic()
        self.model = model
        self.effort = effort

    def generate(self, request: LLMRequest) -> LLMResponse:
        anthropic = self._anthropic
        warnings: list[str] = []
        if request.temperature is not None:
            warnings.append(f"temperature={request.temperature} ignored: current Claude models do not accept it.")
        if request.top_p is not None:
            warnings.append(f"top_p={request.top_p} ignored: current Claude models do not accept it.")
        if request.seed is not None:
            warnings.append("seed ignored: the Claude API has no seed parameter.")
        max_tokens = request.max_tokens
        if max_tokens < MIN_MAX_TOKENS:
            warnings.append(
                f"max_tokens raised from {max_tokens} to {MIN_MAX_TOKENS}: Claude spends output "
                "tokens on thinking, so a small cap cuts answers off."
            )
            max_tokens = MIN_MAX_TOKENS

        start = time.perf_counter()
        try:
            response = self.client.beta.messages.create(
                model=self.model,
                max_tokens=max_tokens,
                system=request.system,
                messages=request.messages,
                output_config={"effort": self.effort},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
            )
        except anthropic.AuthenticationError as exc:
            raise LLMError("Claude rejected the credentials. Set ANTHROPIC_API_KEY.") from exc
        except anthropic.RateLimitError as exc:
            raise LLMError("Claude rate limit reached. Wait and retry.") from exc
        except anthropic.APIStatusError as exc:
            raise LLMError(f"Claude API error {exc.status_code}: {exc.message}") from exc
        except anthropic.APIConnectionError as exc:
            raise LLMError(f"Could not reach the Claude API: {exc}") from exc

        text = "".join(b.text for b in response.content if b.type == "text")
        if response.stop_reason == "refusal":
            warnings.append("The model declined this request (stop_reason=refusal).")
        return LLMResponse(
            text=text,
            provider=self.name,
            model=response.model,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
            latency_ms=int((time.perf_counter() - start) * 1000),
            stop_reason=response.stop_reason or "end_turn",
            warnings=warnings,
        )
