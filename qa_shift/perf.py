"""Performance and cost features: rate limit, response cache, usage report, streaming helpers.

All state is in memory and per process, so a restart clears it.

Lab bugs:
- perf_cache_key_bug: the cache key leaves out lesson_id, so answers leak across lessons
- perf_no_retry_after: 429 responses have no Retry-After header
- perf_slow_stream: the stream holds every token back until the whole answer is ready
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import threading
import time
from collections import deque
from typing import Any

from .playground import PRICES_PER_MTOK

WINDOW_S = 60
# The demo and Ollama are free, so the usage report uses these illustrative rates to show how
# a hosted bill would grow. They are not a quote.
ILLUSTRATIVE_PRICES = (4.0, 20.0)


class RateLimited(Exception):
    def __init__(self, limit: int, retry_after: int):
        super().__init__(f"Rate limit exceeded: {limit} model calls per minute. "
                         f"Try again in {retry_after} s.")
        self.limit, self.retry_after = limit, retry_after


class RateLimiter:
    """Sliding one-minute window per learner."""

    def __init__(self, limit: int):
        self.limit = limit
        self._calls: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def hit(self, learner: str) -> None:
        now = time.monotonic()
        with self._lock:
            calls = self._calls.setdefault(learner, deque())
            while calls and calls[0] <= now - WINDOW_S:
                calls.popleft()
            if len(calls) >= self.limit:
                retry = max(1, math.ceil(calls[0] + WINDOW_S - now))
                raise RateLimited(self.limit, retry)
            calls.append(now)


def cache_key(*, lesson_id: str, question: str, history: list[dict[str, str]], provider: str,
              model: str, temperature: float | None, prompt_version: str,
              bugs: frozenset[str]) -> str:
    """Exact-match key. The question is used as typed (case and spaces matter)."""
    fields: dict[str, Any] = {
        "lesson_id": lesson_id, "question": question, "history": history,
        "provider": provider, "model": model, "temperature": temperature,
        "prompt_version": prompt_version, "lab_bugs": sorted(bugs),
    }
    if "perf_cache_key_bug" in bugs:
        del fields["lesson_id"]
    return hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()


class ResponseCache:
    def __init__(self, max_items: int = 500):
        self.max_items = max_items
        self._items: dict[str, dict[str, Any]] = {}
        self._lock = threading.Lock()

    def get(self, key: str) -> dict[str, Any] | None:
        with self._lock:
            item = self._items.get(key)
            return json.loads(json.dumps(item)) if item is not None else None

    def put(self, key: str, value: dict[str, Any]) -> None:
        with self._lock:
            if len(self._items) >= self.max_items:
                self._items.pop(next(iter(self._items)))  # drop the oldest entry
            self._items[key] = json.loads(json.dumps(value))

    def clear(self) -> int:
        with self._lock:
            n = len(self._items)
            self._items.clear()
        return n


def usage_report(learner: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    features: dict[str, dict[str, Any]] = {}
    for r in rows:
        in_price, out_price = PRICES_PER_MTOK.get(r["provider"], (0.0, 0.0))
        if not (in_price or out_price):
            in_price, out_price = ILLUSTRATIVE_PRICES
        f = features.setdefault(r["feature"], {"calls": 0, "input_tokens": 0, "output_tokens": 0,
                                                "total_tokens": 0, "est_cost_usd": 0.0})
        f["calls"] += r["calls"]
        f["input_tokens"] += r["input_tokens"]
        f["output_tokens"] += r["output_tokens"]
        f["total_tokens"] += r["input_tokens"] + r["output_tokens"]
        f["est_cost_usd"] += (r["input_tokens"] * in_price + r["output_tokens"] * out_price) / 1e6
    for f in features.values():
        f["est_cost_usd"] = round(f["est_cost_usd"], 6)
    totals = {k: sum(f[k] for f in features.values())
              for k in ("calls", "input_tokens", "output_tokens", "total_tokens")}
    totals["est_cost_usd"] = round(sum(f["est_cost_usd"] for f in features.values()), 6)
    return {"learner_id": learner, "features": features, "totals": totals,
            "pricing": {"input_per_mtok": ILLUSTRATIVE_PRICES[0],
                        "output_per_mtok": ILLUSTRATIVE_PRICES[1],
                        "note": "Free providers (demo, Ollama) are priced at illustrative hosted "
                                "rates; anthropic uses its own rates."}}


def chunks(text: str) -> list[str]:
    """Stream chunks: one word with its leading whitespace, so joining them rebuilds the text."""
    return re.findall(r"\s*\S+", text)


def sse(event: str, data: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"
