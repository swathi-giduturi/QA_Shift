"""Ollama provider: free open models running on the learner's machine.

Real local models need more care than the demo model. This provider:

- sets a context window large enough for the tutor's lesson prompt (`OLLAMA_NUM_CTX`, default
  16384). Ollama's own default is smaller, and it silently cuts the *start* of a prompt that is
  too long, which drops the system prompt and its rules;
- uses Ollama's JSON mode when the app asks for JSON only (`LLMRequest.json_output`), and
  checks the reply: if it is not one JSON object it retries, at most `OLLAMA_JSON_RETRIES`
  times (default 1), with a small temperature so the retry can differ;
- uses a long read timeout (`OLLAMA_TIMEOUT`, default 300 s: the first call loads the model,
  and a 3B model on a laptop CPU can take a minute for a long answer) but a short connect
  timeout, so "Ollama is not running" is reported at once;
- caps the output length at `OLLAMA_MAX_PREDICT` tokens (default 4096): the test generator asks
  for up to 16000, and a small model that starts repeating itself would otherwise run for many
  minutes before the timeout;
- retries transient failures (timeouts, dropped connections, 5xx) at most `OLLAMA_RETRIES`
  times (default 1) and turns every failure into an LLMError with a message that says what to do.
"""

from __future__ import annotations

import os
import time

import httpx

from .base import LLMError, LLMRequest, LLMResponse
from .jsonout import extract_json_object

DEFAULT_NUM_CTX = 16384
DEFAULT_TIMEOUT = 300.0
DEFAULT_MAX_PREDICT = 4096
CONNECT_TIMEOUT = 5.0
JSON_RETRY_TEMPERATURE = 0.3


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError:
        return default


class OllamaProvider:
    name = "ollama"

    def __init__(self, model: str, base_url: str, timeout: float | None = None,
                 num_ctx: int | None = None, retries: int | None = None,
                 json_retries: int | None = None, max_predict: int | None = None):
        self.model = model
        self.base_url = base_url
        self.timeout = timeout if timeout is not None else _env_float("OLLAMA_TIMEOUT", DEFAULT_TIMEOUT)
        self.num_ctx = num_ctx if num_ctx is not None else _env_int("OLLAMA_NUM_CTX", DEFAULT_NUM_CTX)
        self.retries = max(0, retries if retries is not None else _env_int("OLLAMA_RETRIES", 1))
        self.json_retries = max(0, json_retries if json_retries is not None
                                else _env_int("OLLAMA_JSON_RETRIES", 1))
        self.max_predict = max(1, max_predict if max_predict is not None
                               else _env_int("OLLAMA_MAX_PREDICT", DEFAULT_MAX_PREDICT))

    # -- one HTTP call, with transient-error retries ---------------------------------------
    def _post(self, body: dict) -> dict:
        timeout = httpx.Timeout(self.timeout, connect=CONNECT_TIMEOUT)
        last: Exception | None = None
        for attempt in range(self.retries + 1):
            try:
                resp = httpx.post(f"{self.base_url}/api/chat", json=body, timeout=timeout)
            except httpx.ConnectError as exc:
                raise LLMError(
                    f"Could not reach Ollama at {self.base_url}. Is it running? Start it with "
                    f"`ollama serve` (or set OLLAMA_URL). ({exc})"
                ) from exc
            except httpx.TimeoutException as exc:
                last = LLMError(
                    f"Ollama did not answer within {self.timeout:.0f} s "
                    f"(attempt {attempt + 1} of {self.retries + 1}). The model may still be "
                    f"loading or be too slow on this machine; raise OLLAMA_TIMEOUT or try a "
                    f"smaller model."
                )
                last.__cause__ = exc
                continue
            except httpx.HTTPError as exc:
                last = LLMError(f"Ollama connection failed at {self.base_url} "
                                f"(attempt {attempt + 1} of {self.retries + 1}): {exc}")
                last.__cause__ = exc
                continue
            if resp.status_code == 404 and "not found" in resp.text.lower():
                raise LLMError(f"Ollama has no model {self.model!r}. Run `ollama pull "
                               f"{self.model}` or set QA_SHIFT_MODEL. ({resp.text[:200]})")
            if resp.status_code >= 500:
                last = LLMError(f"Ollama returned {resp.status_code} (attempt {attempt + 1} of "
                                f"{self.retries + 1}): {resp.text[:300]}")
                continue
            if resp.status_code >= 400:
                raise LLMError(f"Ollama returned {resp.status_code}: {resp.text[:300]}")
            try:
                return resp.json()
            except ValueError as exc:
                raise LLMError(f"Ollama returned a body that is not JSON: {resp.text[:300]}") from exc
        assert last is not None
        raise last

    def _body(self, request: LLMRequest, temperature: float | None) -> dict:
        options: dict = {"num_predict": min(request.max_tokens, self.max_predict),
                         "num_ctx": self.num_ctx}
        if temperature is not None:
            options["temperature"] = temperature
        if request.top_p is not None:
            options["top_p"] = request.top_p
        if request.seed is not None:
            options["seed"] = request.seed
        messages = [{"role": "system", "content": request.system}] if request.system else []
        messages += request.messages
        body = {"model": self.model, "messages": messages, "stream": False, "options": options}
        if request.json_output:
            body["format"] = "json"
        return body

    def generate(self, request: LLMRequest) -> LLMResponse:
        start = time.perf_counter()
        warnings: list[str] = []
        temperature = request.temperature
        in_tokens = out_tokens = 0
        if request.max_tokens > self.max_predict:
            warnings.append(f"max_tokens {request.max_tokens} capped at {self.max_predict} "
                            f"(OLLAMA_MAX_PREDICT).")
        attempts = 1 + (self.json_retries if request.json_output else 0)
        for attempt in range(attempts):
            data = self._post(self._body(request, temperature))
            text = data.get("message", {}).get("content", "")
            in_tokens += int(data.get("prompt_eval_count", 0))
            out_tokens += int(data.get("eval_count", 0))
            if not request.json_output or extract_json_object(text) is not None:
                break
            if data.get("done_reason") == "length":
                break  # cut off at the token limit: a retry would be cut off too
            if attempt + 1 < attempts:
                warnings.append(f"Ollama reply {attempt + 1} was not a JSON object; retried at "
                                f"temperature {JSON_RETRY_TEMPERATURE}.")
                temperature = max(temperature or 0.0, JSON_RETRY_TEMPERATURE)
        prompt_tokens = int(data.get("prompt_eval_count", 0))
        if prompt_tokens >= self.num_ctx - 8:
            warnings.append(f"The prompt filled the {self.num_ctx}-token context window and Ollama "
                            f"may have cut its start; raise OLLAMA_NUM_CTX.")
        return LLMResponse(
            text=text,
            provider=self.name,
            model=data.get("model", self.model),
            input_tokens=in_tokens,
            output_tokens=out_tokens,
            latency_ms=int((time.perf_counter() - start) * 1000),
            stop_reason="max_tokens" if data.get("done_reason") == "length" else "end_turn",
            warnings=warnings,
        )
