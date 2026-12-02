"""Phoenix smoke run: make one tutor request, copy recent traces into Phoenix, read them back.

    uv run python -m tool_labs.phoenix.smoke     # app at QA_SHIFT_URL, Phoenix at PHOENIX_URL

The one tutor call is the only write to the app (it adds a trace, as any learner question does).
Pass --read-only to skip it and copy whatever traces already exist.
Exit code 0 when Phoenix lists at least one QA Shift span with an OpenInference span kind.
"""

from __future__ import annotations

import argparse
import sys
import time

import httpx

from tool_labs._common import app_problem, post
from tool_labs.phoenix.export_to_phoenix import export_to_phoenix, phoenix_url


def phoenix_problem(url: str | None = None) -> str | None:
    url = url or phoenix_url()
    try:
        httpx.get(f"{url}/v1/projects", timeout=3).raise_for_status()
    except httpx.HTTPError as exc:
        return (f"Phoenix is not reachable at {url} ({exc.__class__.__name__}); start it with "
                "`uvx --from arize-phoenix==22.1.0 phoenix serve`")
    return None


def phoenix_spans(project: str, url: str | None = None, request_id: str | None = None,
                  wait_s: float = 15) -> list[dict]:
    """Spans Phoenix has stored for the project. Phoenix ingests in the background, so poll
    until the LLM span of `request_id` (or any span, when None) is listed or `wait_s` runs out.

    Phoenix keeps a span once, under the project it first arrived in, so spans copied earlier
    into another project are not listed again here."""
    url = url or phoenix_url()
    deadline = time.monotonic() + wait_s
    data: list[dict] = []
    while True:
        r = httpx.get(f"{url}/v1/projects/{project}/spans", params={"limit": 1000}, timeout=10)
        if r.status_code == 200:
            data = r.json().get("data", [])
        found = any(s["context"]["trace_id"].endswith(request_id) and s.get("span_kind") == "LLM"
                    for s in data) if request_id else bool(data)
        if found or time.monotonic() > deadline:
            return data
        time.sleep(0.5)


def run(base_url: str | None = None, phoenix: str | None = None, project: str = "qa-shift",
        read_only: bool = False) -> dict:
    request_id = None
    if not read_only:
        # A new question each run: a repeated one is served from the tutor's response cache
        # and has no llm.call span.
        question = f"What does a seed do? (Phoenix smoke {int(time.time())})"
        reply = post("/api/tutor/ask", {"lesson_id": "m3-l3", "question": question},
                     base_url=base_url, learner="phoenix-smoke")
        request_id = reply["meta"]["request_id"]
    sent = export_to_phoenix(base_url, phoenix, limit=200, project=project)
    spans = phoenix_spans(project, phoenix, request_id)
    kinds: dict[str, int] = {}
    for s in spans:
        kinds[s.get("span_kind") or "?"] = kinds.get(s.get("span_kind") or "?", 0) + 1
    return {**sent, "stored": len(spans), "kinds": kinds, "request_id": request_id}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--read-only", action="store_true", help="do not make a tutor request first")
    ap.add_argument("--project", default="qa-shift")
    args = ap.parse_args(argv)
    for problem in (app_problem(), phoenix_problem()):
        if problem:
            print(f"SKIP: {problem}")
            return 2
    result = run(project=args.project, read_only=args.read_only)
    print(f"Phoenix: sent {result['spans']} spans in {result['traces']} traces; Phoenix lists "
          f"{result['stored']} spans in project {result['project']!r}: {result['kinds']}")
    ok = result["stored"] > 0 and "LLM" in result["kinds"]
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
