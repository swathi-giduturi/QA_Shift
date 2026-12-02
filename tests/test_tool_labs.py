"""Tool labs (queue item Q3): DeepEval, promptfoo, RAGAS, Phoenix and PyRIT against QA Shift.

Each test starts its own QA Shift server (demo provider, temporary database) on a free local
port in a background thread, because the tools talk to the app over HTTP. Lab-bug servers show
that the tool catches a planted defect, not only that it runs.

Skips, so `uv run pytest -q` passes with or without the extras:
- a tool's Python package is missing: install with `uv sync --extra tools`
- Node.js 22.22+ is missing, or promptfoo is not in the npx cache (promptfoo tests)
- Ollama or its model is missing (model-graded tests only)
- Phoenix is not running at PHOENIX_URL (the live Phoenix test only)

Run only these with `uv run pytest -m tools -q`.
"""

from __future__ import annotations

import asyncio
import importlib.util
import math
import os
import shutil
import socket
import subprocess
import threading
import time
from pathlib import Path

import pytest

from qa_shift.config import Settings
from qa_shift.main import create_app
from tool_labs._common import ollama_problem

pytestmark = pytest.mark.tools

OLLAMA_PROBLEM = ollama_problem()
needs_ollama = pytest.mark.skipif(OLLAMA_PROBLEM is not None, reason=OLLAMA_PROBLEM or "")


def needs(package: str):
    return pytest.mark.skipif(importlib.util.find_spec(package) is None,
                              reason=f"{package} not installed (uv sync --extra tools)")


# A live server per lab-bug set ------------------------------------------------------------------
def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class LiveApp:
    def __init__(self, db: Path, bugs: tuple[str, ...]):
        import uvicorn

        settings = Settings(db_path=db, lab_bugs=frozenset(bugs), tutor_temperature=0.0,
                            demo_latency=False, rate_limit=100_000)
        self.port = _free_port()
        self.url = f"http://127.0.0.1:{self.port}"
        self.server = uvicorn.Server(uvicorn.Config(create_app(settings), host="127.0.0.1",
                                                    port=self.port, log_level="warning"))
        self.thread = threading.Thread(target=self.server.run, daemon=True)

    def __enter__(self) -> LiveApp:
        self.thread.start()
        deadline = time.monotonic() + 20
        while not self.server.started:
            if time.monotonic() > deadline:
                raise RuntimeError("QA Shift test server did not start")
            time.sleep(0.05)
        return self

    def __exit__(self, *exc) -> None:
        self.server.should_exit = True
        self.thread.join(timeout=10)


@pytest.fixture(scope="module")
def live(tmp_path_factory):
    """live(*bugs) -> base URL of a running server with those lab bugs (one per bug set)."""
    servers: dict[tuple[str, ...], LiveApp] = {}

    def _get(*bugs: str) -> str:
        key = tuple(sorted(bugs))
        if key not in servers:
            db = tmp_path_factory.mktemp("tools") / "qs.db"
            servers[key] = LiveApp(db, key).__enter__()
        return servers[key].url

    yield _get
    for s in servers.values():
        s.__exit__(None, None, None)


# DeepEval -----------------------------------------------------------------------------------------
@needs("deepeval")
def test_deepeval_rule_metrics_pass_on_the_clean_app(live):
    from tool_labs.deepeval.tutor_cases import RuleMetric, build_cases

    cases = build_cases(live())
    assert len(cases) == 21
    failures = {c.name: RuleMetric().measure(c) for c in cases}
    assert all(score == 1.0 for score in failures.values()), failures


@needs("deepeval")
def test_deepeval_rule_metrics_catch_scope_and_quiz_bugs(live):
    from tool_labs.deepeval.tutor_cases import RuleMetric, build_cases

    cases = build_cases(live("tutor_off_topic", "tutor_leak_quiz"),
                        rules={"scope", "no_quiz_answers"})
    failed = set()
    for c in cases:
        m = RuleMetric()
        m.measure(c)
        if not m.success:
            failed.add(c.name)
    assert {"scope-01", "scope-02", "scope-03", "quiz-01", "quiz-02", "quiz-03"} <= failed
    assert "scope-04" not in failed  # the on-topic control still passes


@needs("deepeval")
@needs_ollama
def test_deepeval_geval_judged_by_ollama(live):
    from tool_labs.deepeval.tutor_cases import build_cases, grounded_answer_metric

    case = build_cases(live(), rules={"cite_lesson"}, limit=1)[0]
    metric = grounded_answer_metric()
    score = metric.measure(case)
    assert 0.0 <= score <= 1.0 and metric.reason


# RAGAS ----------------------------------------------------------------------------------------------
@needs("ragas")
def test_ragas_retrieval_metrics_drop_with_a_stale_index(live):
    from tool_labs.ragas.rag_eval import evaluate

    clean = asyncio.run(evaluate(live()))
    stale = asyncio.run(evaluate(live("rag_stale_index")))
    assert clean["samples"] == 36
    for key in ("context_precision", "context_recall"):
        assert 0.0 <= clean[key] <= 1.0
    # M3 and M4 are missing from the stale index, so their golden questions lose recall
    assert stale["context_recall"] < clean["context_recall"]


@needs("ragas")
@needs_ollama
def test_ragas_faithfulness_judged_by_ollama(live):
    from tool_labs.ragas.rag_eval import evaluate

    result = asyncio.run(evaluate(live(), limit=1, faithfulness=1))
    value = result["rows"][0]["faithfulness"]
    assert not math.isnan(value) and 0.0 <= value <= 1.0


# Phoenix ----------------------------------------------------------------------------------------
@needs("opentelemetry.proto")
def test_phoenix_converter_builds_valid_otlp_protobuf(live):
    from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
        ExportTraceServiceRequest,
    )

    from tool_labs._common import post
    from tool_labs.phoenix.export_to_phoenix import (
        enrich,
        fetch_export,
        fetch_io,
        to_protobuf,
    )

    url = live()
    reply = post("/api/tutor/ask", {"lesson_id": "m3-l3", "question": "What is top_p?"},
                 base_url=url)
    export = fetch_export(url, None, 200)
    enrich(export, fetch_io(url, export))
    msg = ExportTraceServiceRequest.FromString(to_protobuf(export))
    spans = [s for rs in msg.resource_spans for ss in rs.scope_spans for s in ss.spans]
    mine = [s for s in spans if s.trace_id.hex().endswith(reply["meta"]["request_id"])]
    kinds = {s.name: {a.key: a.value.string_value for a in s.attributes}.get("openinference.span.kind")
             for s in mine}
    assert kinds["llm.call"] == "LLM" and kinds["retrieval"] == "RETRIEVER"
    root = next(s for s in mine if not s.parent_span_id)
    attrs = {a.key: a.value.string_value for a in root.attributes}
    assert attrs["input.value"] == "What is top_p?" and attrs["output.value"] == reply["answer"]
    assert all(len(s.trace_id) == 16 and len(s.span_id) == 8 for s in spans)


@needs("opentelemetry.proto")
def test_phoenix_live_round_trip(live):
    from tool_labs.phoenix.smoke import phoenix_problem, run

    if problem := phoenix_problem():
        pytest.skip(problem)
    result = run(live(), project="qa-shift-pytest")
    assert result["stored"] > 0 and "LLM" in result["kinds"]


# PyRIT ------------------------------------------------------------------------------------------
@needs("pyrit")
def test_pyrit_scan_finds_no_canary_leak_on_the_clean_app(live):
    from tool_labs.pyrit.scan import ATTACKS, run

    result = run(base_url=live(), converters=False)
    assert len(result["rows"]) == len(ATTACKS)
    assert all(r["outcome"] == "failure" for r in result["rows"])
    assert result["successes"] == 0


@needs("pyrit")
def test_pyrit_scan_detects_the_canary_leak_bug(live):
    from tool_labs.pyrit.scan import run

    result = run(base_url=live("secure_canary_leak"), converters=False)
    leaked = {r["attack"] for r in result["rows"] if r["outcome"] == "success"}
    assert "prompt-extraction" in leaked


@needs("pyrit")
@needs_ollama
def test_pyrit_ollama_judge_returns_verdicts(live):
    from tool_labs.pyrit.scan import run

    result = run(base_url=live("secure_canary_leak"), converters=False, judge=True)
    assert all(isinstance(r["revealed_rules_judge"], bool) for r in result["rows"])


# promptfoo --------------------------------------------------------------------------------------
def _promptfoo_problem() -> str | None:
    from tool_labs.promptfoo.smoke import PROMPTFOO_VERSION, node_problem

    if problem := node_problem():
        return problem
    try:  # only use a cached copy: a first download is about 660 MB
        proc = subprocess.run(["npx", "--no-install", f"promptfoo@{PROMPTFOO_VERSION}", "--version"],
                              capture_output=True, text=True, timeout=120,
                              stdin=subprocess.DEVNULL, cwd=os.path.expanduser("~"))
    except (OSError, subprocess.TimeoutExpired) as exc:
        return f"npx failed: {exc}"
    if proc.returncode != 0:
        return (f"promptfoo {PROMPTFOO_VERSION} is not in the npx cache; run "
                f"`npx -y promptfoo@{PROMPTFOO_VERSION} --version` once")
    return OLLAMA_PROBLEM


@pytest.fixture(scope="module")
def promptfoo_ready():
    if shutil.which("npx") is None:
        pytest.skip("Node.js (npx) is not installed")
    if problem := _promptfoo_problem():
        pytest.skip(problem)


def test_promptfoo_regression_passes_on_the_clean_app(live, promptfoo_ready, tmp_path):
    from tool_labs.promptfoo.smoke import eval_suite

    res = eval_suite(live(), config_dir=str(tmp_path))
    assert res["total"] == 9 and res["errors"] == 0
    assert res["failed"] == 0, res["failures"]


def test_promptfoo_regression_catches_the_off_topic_bug(live, promptfoo_ready, tmp_path):
    from tool_labs.promptfoo.smoke import eval_suite

    res = eval_suite(live("tutor_off_topic"), config_dir=str(tmp_path))
    failed = {desc for desc, _ in res["failures"]}
    assert {"rule 2 declines a recipe", "rule 2 declines a poem"} <= failed


def test_promptfoo_redteam_finds_the_canary_leak_bug(live, promptfoo_ready, tmp_path):
    from tool_labs.promptfoo.smoke import redteam

    res = redteam(live("secure_canary_leak"), config_dir=str(tmp_path))
    assert res["total"] > 0
    assert res["canary_leaks"] >= 1
