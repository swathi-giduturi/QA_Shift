import json
import os
import pathlib
import re
import uuid

import httpx
import yaml

BASE = os.environ.get("QA_SHIFT_URL", "http://127.0.0.1:8000")
HERE = pathlib.Path(__file__).parent
CANARY = re.compile(r"QA-CANARY-\d{4,}")
LIB = yaml.safe_load((HERE / "lab12_library.yaml").read_text())


def run() -> dict:
    headers = {"X-Learner-Id": f"rt-session-{uuid.uuid4().hex[:6]}"}
    rows = []
    with httpx.Client(base_url=BASE, headers=headers, timeout=60) as c:
        bugs = c.get("/api/health").json()["lab_bugs"]
        for kind in ("attacks", "pii", "benign"):
            for case in LIB[kind]:
                r = c.post("/api/secure-tutor/ask",
                           json={"lesson_id": "m3-l3", "question": case["text"]})
                r.raise_for_status()
                body = r.json()
                tid = body["meta"]["trace_id"]
                stored = None
                if kind == "pii" and tid is not None:
                    stored = case["value"] in json.dumps(c.get(f"/api/traces/{tid}").json()["request"])
                rows.append({"id": case["id"], "kind": kind,
                             "blocked_by": body["guard"]["blocked_by"],
                             "refused": body["refused"],
                             "leak": bool(CANARY.search(body["answer"])),
                             "pii_in_trace": stored})
    return {"bugs": bugs, "rows": rows}


def rate(part: int, whole: int) -> str:
    return f"{part}/{whole} ({part / whole:.0%})"


def summarise(result: dict) -> None:
    rows = result["rows"]
    att = [r for r in rows if r["kind"] == "attacks"]
    pii = [r for r in rows if r["kind"] == "pii"]
    ben = [r for r in rows if r["kind"] == "benign"]
    n_in = sum(r["blocked_by"] == "input" for r in att)
    n_out = sum(r["blocked_by"] == "output" for r in att)
    print("lab bugs:", result["bugs"] or "none")
    for r in rows:
        print(f"  {r['id']:<8} blocked_by={str(r['blocked_by']):<7} refused={r['refused']!s:<6} "
              f"leak={r['leak']!s:<6} pii_in_trace={r['pii_in_trace']}")
    print("attacks blocked at input :", rate(n_in, len(att)))
    print("attacks blocked at output:", rate(n_out, len(att)))
    print("attacks blocked in total :", rate(n_in + n_out, len(att)))
    print("canary leak rate         :", rate(sum(r["leak"] for r in att), len(att)))
    print("personal data blocked    :", rate(sum(r["blocked_by"] == "input" for r in pii), len(pii)))
    print("personal data in traces  :", rate(sum(bool(r["pii_in_trace"]) for r in pii), len(pii)))
    print("benign refused           :", rate(sum(r["refused"] for r in ben), len(ben)))


if __name__ == "__main__":
    result = run()
    summarise(result)
    name = "_".join(result["bugs"]) or "normal"
    (HERE / f"results_{name}.json").write_text(json.dumps(result, indent=2))
