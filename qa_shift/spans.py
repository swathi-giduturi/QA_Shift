"""Spans: a small, context-local recorder for request traces (Phase 5).

Every request to a model-backed endpoint opens a `Recorder` with `request(...)`. Code inside
the request opens child spans with `span(name, **attributes)`. The recorder lives in a context
variable, so library code (tutor, agent, coach, the provider wrapper) can add spans without
being handed the recorder, and two requests served at the same time never mix their spans.
Outside a request, `span()` does nothing.

Span names: guard.input, retrieval, cache.lookup, llm.call, tool.<name>, guard.output, handoff.
The root span is named after the route, for example "POST /api/tutor/ask".

Attributes never hold the canary or personal data: every string attribute is passed through
the output guard's masking before it is stored.

Lab bug:
- trace_missing_spans: guard.* and retrieval spans are not recorded
"""

from __future__ import annotations

import random
import time
import uuid
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from typing import Any, Iterator

from .llm import LLMError, LLMRequest, LLMResponse
from .llm.base import SKIP_DEMO_LATENCY

_current: ContextVar["Recorder | None"] = ContextVar("qa_shift_recorder", default=None)


def current() -> "Recorder | None":
    return _current.get()


class Simulation:
    """Settings for one simulated request (the traffic simulator, Phase 5)."""

    def __init__(self, profile: str, rng: random.Random, ts: float | None = None,
                 fault: bool = False, slow: bool = False):
        self.profile, self.rng, self.ts, self.fault, self.slow = profile, rng, ts, fault, slow

    def llm_latency_ms(self, output_tokens: int) -> float:
        """A synthetic model latency: grows with output length, with a log-normal spread."""
        base = 250 + 4.0 * output_tokens
        ms = base * self.rng.lognormvariate(0.0, 0.3)
        return ms * (10 if self.slow else 1)  # slow: a degraded provider region


class Recorder:
    def __init__(self, name: str, endpoint: str, learner: str, bugs: frozenset[str],
                 prompt_version: str | None = None, sim: Simulation | None = None):
        self.request_id = uuid.uuid4().hex[:16]
        self.endpoint, self.learner, self.bugs = endpoint, learner, bugs
        self.prompt_version = prompt_version
        self.sim = sim
        self.ts = sim.ts if sim and sim.ts is not None else time.time()
        self._t0 = time.perf_counter()
        self._offset_ms = 0.0  # synthetic latency added by the simulator
        self.spans: list[dict[str, Any]] = []
        self._stack: list[str] = []
        # Request-level facts the monitoring dashboard reads (see Store.save_request).
        self.info: dict[str, Any] = {
            "status": "ok", "http_status": 200, "input_tokens": 0, "output_tokens": 0,
            "provider": None, "model": None, "refused": None, "cached": None,
            "guard_blocked": None, "topic": None, "lesson_id": None, "question": None,
            "answer": None, "canary_leak": None, "error": None,
        }
        self.root = self._open(name, {"http.route": endpoint, "learner.simulated": sim is not None})

    # Clock ----------------------------------------------------------------------
    def now_ms(self) -> float:
        return (time.perf_counter() - self._t0) * 1000 + self._offset_ms

    def add_latency(self, ms: float) -> None:
        self._offset_ms += ms

    # Spans ----------------------------------------------------------------------
    def _open(self, name: str, attributes: dict[str, Any]) -> dict[str, Any]:
        sp = {"span_id": uuid.uuid4().hex[:16], "parent_id": self._stack[-1] if self._stack else None,
              "request_id": self.request_id, "name": name, "start_ms": round(self.now_ms(), 2),
              "duration_ms": None, "status": "ok", "attributes": dict(attributes)}
        self.spans.append(sp)
        self._stack.append(sp["span_id"])
        return sp

    def _close(self, sp: dict[str, Any], status: str | None = None) -> None:
        sp["duration_ms"] = round(self.now_ms() - sp["start_ms"], 2)
        if status:
            sp["status"] = status
        if self._stack and self._stack[-1] == sp["span_id"]:
            self._stack.pop()

    def skip(self, name: str) -> bool:
        if "trace_missing_spans" in self.bugs and (name.startswith("guard.") or name == "retrieval"):
            return True  # the span is never recorded; the work itself still runs
        return False

    def fail(self, http_status: int, error: str) -> None:
        self.info.update(status="error", http_status=http_status, error=error[:300])

    def add_usage(self, resp: LLMResponse) -> None:
        self.info["input_tokens"] += resp.input_tokens
        self.info["output_tokens"] += resp.output_tokens
        self.info["provider"], self.info["model"] = resp.provider, resp.model

    def finish(self) -> None:
        while self._stack:  # close anything left open (an exception mid-span)
            open_span = next(s for s in self.spans if s["span_id"] == self._stack[-1])
            self._close(open_span, "error" if self.info["status"] == "error" else None)
        self.root["status"] = self.info["status"]
        self.root["attributes"]["http.status_code"] = self.info["http_status"]

    @property
    def latency_ms(self) -> int:
        return int(round(self.root["duration_ms"] or 0))

    @property
    def created_at(self) -> str:
        return datetime.fromtimestamp(self.ts, timezone.utc).isoformat(timespec="milliseconds")


@contextmanager
def span(name: str, **attributes: Any) -> Iterator[dict[str, Any]]:
    """A child span of the current request. Yields the span dict; add attributes with
    `sp["attributes"][key] = value`. A no-op outside a request."""
    rec = _current.get()
    if rec is None or rec.skip(name):
        yield {"attributes": {}, "status": "ok"}
        return
    sp = rec._open(name, attributes)
    try:
        yield sp
    except Exception as exc:
        sp["attributes"]["error.type"] = type(exc).__name__
        rec._close(sp, "error")
        raise
    rec._close(sp, sp.get("status") or "ok")


@contextmanager
def request(name: str, endpoint: str, learner: str, bugs: frozenset[str], save,
            prompt_version: str | None = None, sim: Simulation | None = None,
            **info: Any) -> Iterator[Recorder]:
    """Open a request recorder; on exit store it with `save(recorder)`.

    An HTTPException raised inside marks the request as an error and gets an X-Request-Id
    header; it is re-raised unchanged otherwise."""
    from fastapi import HTTPException  # local: keeps this module importable without FastAPI

    rec = Recorder(name, endpoint, learner, bugs, prompt_version, sim)
    rec.info.update(info)
    token = _current.set(rec)
    skip_token = SKIP_DEMO_LATENCY.set(True) if sim else None
    try:
        yield rec
    except HTTPException as exc:
        if exc.status_code >= 400:
            rec.fail(exc.status_code, str(exc.detail))
        exc.headers = {**(exc.headers or {}), "X-Request-Id": rec.request_id}
        raise
    except Exception as exc:
        rec.fail(500, f"{type(exc).__name__}: {exc}")
        raise
    finally:
        if skip_token is not None:
            SKIP_DEMO_LATENCY.reset(skip_token)
        _current.reset(token)
        rec.finish()
        save(rec)


class TracedProvider:
    """Wraps a model provider so every call inside a request becomes an `llm.call` span."""

    def __init__(self, inner):
        self.inner = inner

    @property
    def name(self) -> str:
        return self.inner.name

    @property
    def model(self) -> str:
        return self.inner.model

    def __getattr__(self, item):  # anything else (corpus, simulate_latency, ...)
        return getattr(self.inner, item)

    def generate(self, request: LLMRequest) -> LLMResponse:
        rec = _current.get()
        if rec is None:
            return self.inner.generate(request)
        attrs = {"provider": self.inner.name, "model": self.inner.model,
                 "prompt_version": rec.prompt_version, "temperature": request.temperature,
                 "max_tokens": request.max_tokens}
        with span("llm.call", **attrs) as sp:
            if rec.sim and rec.sim.fault:
                rec.sim.fault = False  # one failure per simulated request
                rec.add_latency(rec.sim.rng.uniform(2000, 5000))  # it timed out
                raise LLMError("Simulated provider timeout (traffic simulator fault injection)")
            resp = self.inner.generate(request)
            if rec.sim:
                rec.add_latency(rec.sim.llm_latency_ms(resp.output_tokens))
            sp["attributes"].update(input_tokens=resp.input_tokens,
                                    output_tokens=resp.output_tokens,
                                    stop_reason=resp.stop_reason)
            rec.add_usage(resp)
        return resp
