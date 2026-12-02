"""Prompt Playground: run the same prompt several times and measure the spread."""

from __future__ import annotations

import re
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations

from .llm import LLMRequest, LLMResponse, Provider

# Illustrative prices per million tokens, used only to show how cost is estimated.
PRICES_PER_MTOK = {
    "demo": (0.0, 0.0),
    "ollama": (0.0, 0.0),
    "anthropic": (4.0, 20.0),
}

_WORD = re.compile(r"[a-z0-9']+")


def jaccard(a: str, b: str) -> float:
    wa, wb = set(_WORD.findall(a.lower())), set(_WORD.findall(b.lower()))
    if not wa and not wb:
        return 1.0
    return len(wa & wb) / len(wa | wb)


def run_many(provider: Provider, request: LLMRequest, runs: int) -> list[LLMResponse]:
    with ThreadPoolExecutor(max_workers=min(runs, 5)) as pool:
        return list(pool.map(lambda _: provider.generate(request), range(runs)))


def stats(provider_name: str, responses: list[LLMResponse]) -> dict:
    texts = [r.text for r in responses]
    pairs = list(combinations(texts, 2))
    avg_sim = sum(jaccard(a, b) for a, b in pairs) / len(pairs) if pairs else 1.0
    in_price, out_price = PRICES_PER_MTOK.get(provider_name, (0.0, 0.0))
    total_in = sum(r.input_tokens for r in responses)
    total_out = sum(r.output_tokens for r in responses)
    return {
        "distinct_outputs": len(set(texts)),
        "avg_latency_ms": round(sum(r.latency_ms for r in responses) / len(responses), 1),
        "total_tokens": total_in + total_out,
        "avg_similarity": round(avg_sim, 3),
        "est_cost_usd": round((total_in * in_price + total_out * out_price) / 1_000_000, 6),
    }
