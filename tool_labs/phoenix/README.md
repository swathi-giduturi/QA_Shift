# Phoenix lab: view QA Shift traces in Arize Phoenix

[Arize Phoenix](https://github.com/Arize-ai/phoenix) 22.1.0 is an open-source, self-hosted
trace viewer for LLM apps. QA Shift records a span tree for every model-backed request and
already exposes it as OTLP-shaped JSON at `GET /api/otel/export`. This lab copies those spans
into a local Phoenix.

Design choice: a small converter instead of an exporter inside the app. The converter needs no
app change, stays off unless you run it, and only reads from the app, so it is safe to point at
the learners' server. It:

1. reads `GET /api/otel/export` (and `GET /api/requests/{id}` for each trace's question and answer),
2. adds the OpenInference attributes Phoenix reads: `openinference.span.kind` (`llm.call` ->
   LLM, `retrieval` -> RETRIEVER, `tool.*` -> TOOL, `guard.*` -> GUARDRAIL, `handoff` -> AGENT,
   the rest CHAIN), `llm.model_name`, `llm.provider`, `llm.token_count.*`, and `input.value` /
   `output.value` on the root span,
3. converts the hex trace and span ids to bytes, builds an OTLP protobuf
   `ExportTraceServiceRequest` (`opentelemetry-proto`), and POSTs it to Phoenix's `/v1/traces`.
   Phoenix's HTTP endpoint accepts only protobuf (OTLP/JSON gets 415).

| File | What it is |
|---|---|
| `export_to_phoenix.py` | The converter (`--since`, `--limit`, `--project`, `--no-io`) |
| `smoke.py` | One tutor question, then copy and read back through Phoenix's REST API |

## Setup

```bash
uv sync --extra tools                                   # opentelemetry-proto for the converter
uvx --from arize-phoenix==22.1.0 phoenix serve          # another terminal; UI at http://127.0.0.1:6006
uv run qa-shift                                         # the app, port 8000 (another terminal)
```

Phoenix runs in its own `uvx` environment (about 540 MB) because its pins differ from the
project's. To use other ports: `PHOENIX_PORT=6007 PHOENIX_GRPC_PORT=4318 uvx --from
arize-phoenix==22.1.0 phoenix serve` and `export PHOENIX_URL=http://127.0.0.1:6007`. Phoenix
keeps its data in `~/.phoenix` (set `PHOENIX_WORKING_DIR` to change it).

## Run

```bash
uv run python -m tool_labs.phoenix.export_to_phoenix --limit 500
uv run python -m tool_labs.phoenix.export_to_phoenix --since 2026-11-27T10:00:00Z
uv run python -m tool_labs.phoenix.smoke
```

Then open http://127.0.0.1:6006, project `qa-shift`. Each QA Shift request is one trace: the
route span (CHAIN) with `guard.input`, `retrieval`, `cache.lookup`, `llm.call` and
`guard.output` beneath it, with latency, token counts, model name and the question/answer.

## Expected output

```
Sent 300 spans in 92 traces to http://127.0.0.1:6006 (project 'qa-shift'). Open http://127.0.0.1:6006/projects
```

```
Phoenix: sent 200 spans in 67 traces; Phoenix lists 4 spans in project 'qa-shift': {'CHAIN': 2, 'RETRIEVER': 1, 'LLM': 1}
PASS
```

Phoenix's REST API (`GET /v1/projects/qa-shift/spans`) returns an `llm.call` span with
`span_kind: "LLM"` and attributes such as `llm.model_name: "qa-shift-demo-1"`,
`llm.token_count.prompt: 7747`, `llm.token_count.completion: 67`.

## Known limitations

- It is a copy, not live export: run it again to send newer spans (use `--since`). Phoenix
  stores each span once, under the project it first arrived in, so re-running is safe and
  never duplicates, but a span already sent to project A is not copied to project B.
- Span start times come from the app's request timestamp plus each span's offset, so they are
  accurate to the millisecond, not the nanosecond.
- The export follows GenAI semantic-convention names "in style" (see docs/API.md); the converter
  maps the names Phoenix needs. If the export format changes, update `RENAME` and `KINDS`.
- With `QA_SHIFT_LAB_BUGS=trace_missing_spans` the guard and retrieval spans are missing in
  Phoenix too: the converter copies what the app recorded, which makes it a good way to see that
  bug.
- The question and answer come from the app's request log, after the output guard has masked
  personal data.
- No model is needed. Phoenix's own LLM evals (`arize-phoenix-evals`) are not used in this lab.
