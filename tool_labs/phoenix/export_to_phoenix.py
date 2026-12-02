"""Copy QA Shift request traces into a local Arize Phoenix.

QA Shift already exposes its spans as OTLP-shaped JSON at `GET /api/otel/export`. Phoenix
accepts OTLP over HTTP at `/v1/traces`, but only as protobuf. This script:

1. reads `/api/otel/export` (read-only; nothing in the app changes),
2. adds the OpenInference attributes Phoenix uses to draw its views
   (`openinference.span.kind`, `llm.model_name`, `llm.token_count.*`, and, on the root span,
   `input.value` / `output.value` from `GET /api/requests/{request_id}`),
3. converts the JSON to an OTLP protobuf `ExportTraceServiceRequest` and POSTs it to Phoenix.

    uv run python -m tool_labs.phoenix.export_to_phoenix --limit 200
    uv run python -m tool_labs.phoenix.export_to_phoenix --since 2026-11-27T10:00:00Z

Phoenix stores a span once per (trace id, span id), so running it twice does not duplicate.
Settings: QA_SHIFT_URL (app), PHOENIX_URL (default http://127.0.0.1:6006), and
--project (default qa-shift).
"""

from __future__ import annotations

import argparse
import base64
import os
import sys
from typing import Any

import httpx

from tool_labs._common import app_url

# QA Shift span name -> OpenInference span kind (what Phoenix shows as the span type).
KINDS = {"llm.call": "LLM", "retrieval": "RETRIEVER", "cache.lookup": "CHAIN",
         "handoff": "AGENT", "guard.input": "GUARDRAIL", "guard.output": "GUARDRAIL"}

# GenAI-style attribute -> OpenInference attribute that Phoenix reads.
RENAME = {"gen_ai.request.model": "llm.model_name", "gen_ai.provider.name": "llm.provider",
          "gen_ai.usage.input_tokens": "llm.token_count.prompt",
          "gen_ai.usage.output_tokens": "llm.token_count.completion"}


def phoenix_url() -> str:
    return os.getenv("PHOENIX_URL", "http://127.0.0.1:6006").rstrip("/")


def span_kind(name: str) -> str:
    """Root spans (the HTTP route) and anything unlisted are CHAIN."""
    if name.startswith("tool."):
        return "TOOL"
    return KINDS.get(name, "CHAIN")


def _attr(key: str, value: Any) -> dict[str, Any]:
    if isinstance(value, bool):
        return {"key": key, "value": {"boolValue": value}}
    if isinstance(value, int):
        return {"key": key, "value": {"intValue": str(value)}}
    return {"key": key, "value": {"stringValue": str(value)}}


def _int_of(attr_value: dict[str, Any]) -> int | None:
    v = attr_value.get("intValue")
    return int(v) if v is not None else None


def enrich(export: dict[str, Any], io: dict[str, dict[str, Any]] | None = None,
           project: str = "qa-shift") -> dict[str, Any]:
    """Add OpenInference attributes in place and return the export.

    `io` maps request_id -> {"question", "answer"} for the root spans' input/output."""
    io = io or {}
    for rs in export.get("resourceSpans", []):
        rs.setdefault("resource", {}).setdefault("attributes", []).append(
            _attr("openinference.project.name", project))
        for ss in rs.get("scopeSpans", []):
            for sp in ss.get("spans", []):
                is_root = not sp.get("parentSpanId")
                attrs = sp.setdefault("attributes", [])
                extra = [_attr("openinference.span.kind", span_kind(sp["name"]))]
                tokens = 0
                for a in attrs:
                    if a["key"] in RENAME:
                        extra.append({"key": RENAME[a["key"]], "value": a["value"]})
                    if a["key"].startswith("gen_ai.usage."):
                        tokens += _int_of(a["value"]) or 0
                if tokens:
                    extra.append(_attr("llm.token_count.total", tokens))
                request_id = sp["traceId"][-16:]
                if is_root and request_id in io:
                    q, ans = io[request_id].get("question"), io[request_id].get("answer")
                    if q:
                        extra.append(_attr("input.value", q))
                    if ans:
                        extra.append(_attr("output.value", ans))
                attrs.extend(extra)
    return export


def _hex_to_b64(value: str) -> str:
    return base64.b64encode(bytes.fromhex(value)).decode() if value else ""


def to_protobuf(export: dict[str, Any]) -> bytes:
    """OTLP/JSON (hex ids) -> serialized ExportTraceServiceRequest protobuf."""
    from google.protobuf import json_format
    from opentelemetry.proto.collector.trace.v1.trace_service_pb2 import (
        ExportTraceServiceRequest,
    )

    body = {"resourceSpans": []}
    for rs in export.get("resourceSpans", []):
        scope_spans = []
        for ss in rs.get("scopeSpans", []):
            spans = []
            for sp in ss.get("spans", []):
                sp = dict(sp)
                for key in ("traceId", "spanId", "parentSpanId"):
                    sp[key] = _hex_to_b64(sp.get(key, ""))
                if not sp["parentSpanId"]:
                    del sp["parentSpanId"]
                spans.append(sp)
            scope_spans.append({**ss, "spans": spans})
        body["resourceSpans"].append({**rs, "scopeSpans": scope_spans})
    return json_format.ParseDict(body, ExportTraceServiceRequest()).SerializeToString()


def fetch_export(base_url: str, since: str | None, limit: int) -> dict[str, Any]:
    params: dict[str, Any] = {"limit": limit}
    if since:
        params["since"] = since
    r = httpx.get(f"{base_url}/api/otel/export", params=params, timeout=30)
    r.raise_for_status()
    return r.json()


def fetch_io(base_url: str, export: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """question/answer per request id, read from GET /api/requests/{id} (one call per trace)."""
    ids = {sp["traceId"][-16:] for rs in export.get("resourceSpans", [])
           for ss in rs.get("scopeSpans", []) for sp in ss.get("spans", [])
           if not sp.get("parentSpanId")}
    out = {}
    with httpx.Client(timeout=10) as client:
        for rid in ids:
            r = client.get(f"{base_url}/api/requests/{rid}")
            if r.status_code == 200:
                req = r.json().get("request", {})
                out[rid] = {"question": req.get("question"), "answer": req.get("answer")}
    return out


def send(payload: bytes, phoenix: str) -> None:
    r = httpx.post(f"{phoenix}/v1/traces", content=payload, timeout=30,
                   headers={"Content-Type": "application/x-protobuf"})
    r.raise_for_status()


def export_to_phoenix(base_url: str | None = None, phoenix: str | None = None,
                      since: str | None = None, limit: int = 500, with_io: bool = True,
                      project: str = "qa-shift") -> dict[str, Any]:
    base_url, phoenix = base_url or app_url(), phoenix or phoenix_url()
    export = fetch_export(base_url, since, limit)
    io = fetch_io(base_url, export) if with_io else {}
    enrich(export, io, project)
    spans = [sp for rs in export["resourceSpans"] for ss in rs["scopeSpans"] for sp in ss["spans"]]
    if spans:
        send(to_protobuf(export), phoenix)
    return {"spans": len(spans), "traces": len({sp["traceId"] for sp in spans}),
            "project": project, "phoenix": phoenix}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Copy QA Shift traces into a local Phoenix")
    ap.add_argument("--since", help="ISO time; only spans after it")
    ap.add_argument("--limit", type=int, default=500, help="max spans (app caps at 5000)")
    ap.add_argument("--project", default="qa-shift", help="Phoenix project name")
    ap.add_argument("--no-io", action="store_true",
                    help="do not fetch question/answer for root spans")
    args = ap.parse_args(argv)
    try:
        result = export_to_phoenix(since=args.since, limit=args.limit, with_io=not args.no_io,
                                   project=args.project)
    except httpx.HTTPError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"Sent {result['spans']} spans in {result['traces']} traces to {result['phoenix']} "
          f"(project {result['project']!r}). Open {result['phoenix']}/projects")
    return 0


if __name__ == "__main__":
    sys.exit(main())
