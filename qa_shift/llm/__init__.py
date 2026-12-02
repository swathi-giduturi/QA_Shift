"""Model providers. Pick one with QA_SHIFT_PROVIDER=demo|ollama|anthropic."""

from __future__ import annotations

from ..config import Settings
from .base import LLMError, LLMRequest, LLMResponse, Provider
from .demo import DemoProvider


def build_provider(settings: Settings, corpus: list[str]) -> Provider:
    if settings.provider == "ollama":
        from .ollama import OllamaProvider

        return OllamaProvider(settings.model, settings.ollama_url)
    if settings.provider == "anthropic":
        from .anthropic_provider import AnthropicProvider

        return AnthropicProvider(settings.model, settings.effort)
    return DemoProvider(settings.model, corpus, simulate_latency=settings.demo_latency)


__all__ = ["LLMError", "LLMRequest", "LLMResponse", "Provider", "build_provider", "DemoProvider"]
