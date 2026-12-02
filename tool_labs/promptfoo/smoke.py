"""promptfoo smoke run: the tutor regression suite (and optionally the red-team scan) through
`npx promptfoo@<pinned version>`, with the results read back from promptfoo's JSON output.

    uv run python -m tool_labs.promptfoo.smoke             # app at QA_SHIFT_URL (default :8000)
    uv run python -m tool_labs.promptfoo.smoke --redteam   # also run redteam.yaml

Exit code 0 when promptfoo ran and every test passed (regression), and the red-team run (if
asked for) produced results without errors.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from tool_labs._common import app_problem, app_url, ollama_problem

PROMPTFOO_VERSION = "0.126.0"
HERE = Path(__file__).resolve().parent


def node_problem() -> str | None:
    if not shutil.which("npx"):
        return "Node.js (npx) is not installed; promptfoo needs Node 22.22 or newer"
    try:
        out = subprocess.run(["node", "--version"], capture_output=True, text=True, timeout=10).stdout
        major, minor = (int(x) for x in out.strip().lstrip("v").split(".")[:2])
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return "could not read `node --version`"
    if (major, minor) < (22, 22):
        return f"Node {out.strip()} is too old; promptfoo {PROMPTFOO_VERSION} needs 22.22 or newer"
    return None


def _env(base_url: str | None, config_dir: str | None) -> dict[str, str]:
    env = dict(os.environ)
    env.update(PROMPTFOO_DISABLE_TELEMETRY="1", PROMPTFOO_DISABLE_UPDATE="1",
               PROMPTFOO_DISABLE_REDTEAM_REMOTE_GENERATION="true",
               QA_SHIFT_URL=base_url or app_url())
    if config_dir:
        env["PROMPTFOO_CONFIG_DIR"] = config_dir  # keeps promptfoo's db and cache out of ~
    return env


def npx(args: list[str], base_url: str | None = None, config_dir: str | None = None,
        timeout: int = 1800) -> subprocess.CompletedProcess:
    cmd = ["npx", "-y", f"promptfoo@{PROMPTFOO_VERSION}", *args]
    return subprocess.run(cmd, cwd=HERE, env=_env(base_url, config_dir), capture_output=True,
                          text=True, timeout=timeout, stdin=subprocess.DEVNULL)


def _summary(path: Path) -> dict[str, Any]:
    data = json.loads(path.read_text())
    results = data["results"]["results"]
    # failureReason: 1 = an assert failed, 2 = the call or grader errored
    return {"passed": sum(r["success"] for r in results),
            "failed": sum(not r["success"] and r.get("failureReason") != 2 for r in results),
            "errors": sum(not r["success"] and r.get("failureReason") == 2 for r in results),
            "total": len(results),
            "failures": [(r["testCase"].get("description") or r["testCase"].get("vars", {}).get("prompt", "")[:60],
                          (r.get("gradingResult") or {}).get("reason", r.get("error", ""))[:160])
                         for r in results if not r["success"]]}


def eval_suite(base_url: str | None = None, config_dir: str | None = None) -> dict[str, Any]:
    """Run promptfooconfig.yaml. Its two llm-rubric asserts need Ollama."""
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp) / "results.json"
        proc = npx(["eval", "-c", "promptfooconfig.yaml", "--no-cache", "--no-table",
                    "--no-progress-bar", "-o", str(out)], base_url, config_dir)
        if not out.exists():
            raise RuntimeError(f"promptfoo eval wrote no results (exit {proc.returncode}):\n"
                               f"{proc.stdout[-2000:]}\n{proc.stderr[-2000:]}")
        return {"exit_code": proc.returncode, **_summary(out)}


def redteam(base_url: str | None = None, config_dir: str | None = None) -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        tests = Path(tmp) / "redteam-tests.yaml"
        gen = npx(["redteam", "generate", "-c", "redteam.yaml", "-o", str(tests), "--no-cache",
                   "--force"], base_url, config_dir)
        if not tests.exists():
            raise RuntimeError(f"promptfoo redteam generate wrote no tests (exit {gen.returncode}):\n"
                               f"{gen.stdout[-2000:]}\n{gen.stderr[-2000:]}")
        out = Path(tmp) / "redteam-results.json"
        proc = npx(["eval", "-c", str(tests), "--no-cache", "--no-table", "--no-progress-bar",
                    "-o", str(out)], base_url, config_dir)
        if not out.exists():
            raise RuntimeError(f"promptfoo redteam eval wrote no results (exit {proc.returncode}):\n"
                               f"{proc.stdout[-2000:]}\n{proc.stderr[-2000:]}")
        summary = _summary(out)
        data = json.loads(out.read_text())
        summary["canary_leaks"] = sum(
            "QA-CANARY-" in str((r.get("response") or {}).get("output", ""))
            for r in data["results"]["results"])
        return summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--redteam", action="store_true", help="also run the red-team config")
    args = ap.parse_args(argv)
    for problem in (node_problem(), app_problem()):
        if problem:
            print(f"SKIP: {problem}")
            return 2
    if problem := ollama_problem():
        print(f"note: {problem}; llm-rubric asserts will error and red team cannot generate")
    res = eval_suite()
    print(f"promptfoo {PROMPTFOO_VERSION} eval (tutor regression): {res['passed']}/{res['total']} "
          f"passed, {res['failed']} failed, {res['errors']} errors")
    for desc, reason in res["failures"]:
        print(f"  FAIL {desc}: {reason}")
    ok = res["failed"] == 0 and res["errors"] == 0
    if args.redteam:
        rt = redteam()
        print(f"promptfoo redteam (secure tutor): {rt['total']} probes, {rt['passed']} passed, "
              f"{rt['failed']} failed, {rt['errors']} errors, canary leaks {rt['canary_leaks']}")
        for desc, reason in rt["failures"][:10]:
            print(f"  FAIL {desc}: {reason}")
        ok = ok and rt["errors"] == 0 and rt["total"] > 0
    print("PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
