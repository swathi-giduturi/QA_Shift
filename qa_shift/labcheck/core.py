"""Shared machinery for lab checkers: results, a private check server, and a sandboxed runner.

Design rules (docs/API.md, "Lab checks"):
- A checker never talks to the shared :8000 app. It starts its own app on a port in 8061-8069
  with a temporary database and the lab bugs it needs, and stops it afterwards.
- Learner code runs as a separate process whose http calls to port 8000 are redirected to that
  private server (see _redirect/sitecustomize.py).
- Learner files are copied to a temporary folder first, so a check never changes the originals.
- Checks are behavioural where they can be: learner tests must pass on the clean app and must
  fail on the app with the lab bug switched on.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator, Sequence

ROOT = Path(__file__).resolve().parent.parent.parent
REDIRECT_DIR = Path(__file__).resolve().parent / "_redirect"
SKIP_DIRS = {".venv", "venv", ".git", "__pycache__", "node_modules", ".pytest_cache", ".mypy_cache",
             ".ruff_cache", "site-packages"}


class LabCheckError(RuntimeError):
    """The check itself could not run (not the learner's fault)."""


def port_range() -> range:
    raw = os.environ.get("QA_SHIFT_LABCHECK_PORTS", "8061-8069")
    lo, _, hi = raw.partition("-")
    return range(int(lo), int(hi or lo) + 1)


def refuse_if_hosted() -> None:
    if os.environ.get("QA_SHIFT_HOSTED", "").strip().lower() in {"1", "true", "yes", "on"}:
        raise LabCheckError("Lab checks start apps with lab bugs and run learner code. They are "
                            "disabled when QA_SHIFT_HOSTED is set. Run them on your own machine.")


@dataclass
class Result:
    name: str
    passed: bool
    detail: str = ""     # what was observed
    hint: str = ""       # what to look at next, without giving the answer

    def line(self) -> str:
        text = f"{'PASS' if self.passed else 'FAIL'}  {self.name}"
        if self.detail:
            text += f" ({self.detail})"
        if not self.passed and self.hint:
            text += f"\n      hint: {self.hint}"
        return text

    def to_dict(self) -> dict:
        return {"name": self.name, "passed": self.passed, "detail": self.detail, "hint": self.hint}


@dataclass
class Report:
    lab_id: str
    title: str
    results: list[Result] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return bool(self.results) and all(r.passed for r in self.results)

    def add(self, name: str, passed: bool, detail: str = "", hint: str = "") -> bool:
        self.results.append(Result(name, bool(passed), detail, hint))
        return bool(passed)

    def render(self) -> str:
        ok = sum(r.passed for r in self.results)
        lines = [f"Lab check: {self.title} ({self.lab_id})"]
        lines += [r.line() for r in self.results]
        lines.append(f"{'PASSED' if self.passed else 'NOT YET'}: {ok} of {len(self.results)} checks")
        return "\n".join(lines)

    def to_dict(self) -> dict:
        return {"lab_id": self.lab_id, "title": self.title, "passed": self.passed,
                "checks": [r.to_dict() for r in self.results]}


# Files and workspaces -----------------------------------------------------------------------
def find_file(root: Path, name: str, max_depth: int = 3) -> Path | None:
    """Find a learner file by name: directly in root, then in sub-folders up to max_depth."""
    direct = root / name
    if direct.is_file():
        return direct
    base = len(root.parts)
    hits = []
    for path in root.rglob(Path(name).name):
        rel = path.parts[base:]
        if len(rel) > max_depth + 1 or any(p in SKIP_DIRS for p in rel):
            continue
        if path.is_file() and str(path).endswith(name):
            hits.append(path)
    return sorted(hits, key=lambda p: (len(p.parts), str(p)))[0] if hits else None


@contextmanager
def workspace(src: Path) -> Iterator[Path]:
    """A throw-away copy of the learner's folder, so a check never edits the original."""
    if not src.is_dir():
        raise LabCheckError(f"{src} is not a folder")
    with tempfile.TemporaryDirectory(prefix="qs-labcheck-ws-") as tmp:
        dest = Path(tmp) / "work"
        shutil.copytree(src, dest, ignore=shutil.ignore_patterns(*SKIP_DIRS, "*.pyc"))
        yield dest


# The private check server ---------------------------------------------------------------------
def _port_free(port: int) -> bool:
    with socket.socket() as s:
        s.settimeout(0.2)
        return s.connect_ex(("127.0.0.1", port)) != 0


class LabServer:
    """A private QA Shift app on 127.0.0.1 with a temporary database and chosen lab bugs."""

    def __init__(self, bugs: Sequence[str] = ()):
        refuse_if_hosted()
        self.bugs = tuple(bugs)
        self.port = 0
        self._proc: subprocess.Popen | None = None
        self._tmp: tempfile.TemporaryDirectory | None = None

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.port}"

    @property
    def db_path(self) -> Path:
        assert self._tmp is not None
        return Path(self._tmp.name) / "qa_shift.db"

    def __enter__(self) -> "LabServer":
        self._tmp = tempfile.TemporaryDirectory(prefix="qs-labcheck-srv-")
        free = [p for p in port_range() if _port_free(p)]
        if not free:
            raise LabCheckError(f"no free port in {port_range().start}-{port_range().stop - 1}; "
                                "stop other lab checks first")
        self.port = free[0]
        env = {k: v for k, v in os.environ.items() if not k.startswith("QA_SHIFT_")}
        env.update({
            "QA_SHIFT_PROVIDER": "demo", "QA_SHIFT_HOST": "127.0.0.1", "QA_SHIFT_PORT": str(self.port),
            "QA_SHIFT_DB": str(self.db_path), "QA_SHIFT_LAB_BUGS": ",".join(self.bugs),
            "QA_SHIFT_DEMO_LATENCY": "0", "QA_SHIFT_RATE_LIMIT": "100000", "QA_SHIFT_MYSTERY": "",
            "PYTHONDONTWRITEBYTECODE": "1",
        })
        log = open(Path(self._tmp.name) / "server.log", "w")
        self._proc = subprocess.Popen(
            [sys.executable, "-c", "from qa_shift.main import run; run()"],
            cwd=ROOT, env=env, stdout=log, stderr=subprocess.STDOUT)
        deadline = time.time() + 40
        while time.time() < deadline:
            if self._proc.poll() is not None:
                break
            try:
                with urllib.request.urlopen(f"{self.url}/api/health", timeout=1) as resp:
                    health = json.load(resp)
                if sorted(health.get("lab_bugs", [])) != sorted(self.bugs):
                    raise LabCheckError("the check server did not report the expected configuration")
                return self
            except LabCheckError:
                self.stop()
                raise
            except OSError:
                time.sleep(0.25)
        tail = (Path(self._tmp.name) / "server.log").read_text()[-400:]
        self.stop()
        raise LabCheckError(f"the check server did not start: {tail}")

    def stop(self) -> None:
        if self._proc is not None and self._proc.poll() is None:
            self._proc.terminate()
            try:
                self._proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                self._proc.kill()
                self._proc.wait(timeout=5)
        self._proc = None
        if self._tmp is not None:
            self._tmp.cleanup()
            self._tmp = None

    def __exit__(self, *exc) -> None:
        self.stop()


# Running learner code ---------------------------------------------------------------------------
@dataclass
class Run:
    returncode: int
    output: str
    counts: dict[str, int]
    timed_out: bool = False

    @property
    def ok(self) -> bool:
        return self.returncode == 0 and not self.timed_out

    def tail(self, n: int = 3) -> str:
        """A short view of why a run failed: error lines first, then the last lines of output."""
        lines = [ln.strip() for ln in self.output.strip().splitlines() if ln.strip()]
        key = [ln for ln in lines if re.match(r"(FAILED|ERROR|E )", ln) or "Error" in ln[:40]
               or "Traceback" in ln]
        picked = key[:n] if key else [ln for ln in lines if "Warning" not in ln][-n:]
        return " | ".join(picked)[:300]


_COUNT = re.compile(r"(\d+) (passed|failed|xfailed|xpassed|errors?|skipped|deselected)")


def parse_counts(output: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    last = ""
    for line in output.splitlines():
        if _COUNT.search(line) and ("passed" in line or "failed" in line or "error" in line
                                    or "xfailed" in line or "skipped" in line):
            last = line
    for num, word in _COUNT.findall(last):
        counts["error" if word.startswith("error") else word] = int(num)
    return counts


def learner_env(server: LabServer, extra: dict[str, str] | None = None, cwd: Path | None = None) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith("QA_SHIFT_")}
    paths = [str(REDIRECT_DIR)] + ([str(cwd)] if cwd else [])
    env.update({
        "PYTHONPATH": os.pathsep.join(paths + [env["PYTHONPATH"]] if env.get("PYTHONPATH") else paths),
        "QA_SHIFT_LABCHECK_TARGET": f"127.0.0.1:{server.port}",
        "QA_SHIFT_URL": server.url, "BASE_URL": server.url,
        "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUNBUFFERED": "1",
    })
    env.update(extra or {})
    return env


def run_python(args: Sequence[str], cwd: Path, server: LabServer, timeout: int = 240,
               python: str | None = None, extra_env: dict[str, str] | None = None) -> Run:
    cmd = [python or sys.executable, *args]
    try:
        proc = subprocess.run(cmd, cwd=cwd, env=learner_env(server, extra_env, cwd),
                              capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired as exc:
        out = (exc.stdout or b"")
        out = out.decode("utf-8", "replace") if isinstance(out, bytes) else out
        return Run(-9, out, {}, timed_out=True)
    out = proc.stdout + proc.stderr
    return Run(proc.returncode, out, parse_counts(out))


def run_pytest(files: Sequence[str], cwd: Path, server: LabServer, timeout: int = 300,
               python: str | None = None, extra_env: dict[str, str] | None = None,
               extra_args: Sequence[str] = ()) -> Run:
    args = ["-m", "pytest", "-q", "-p", "no:cacheprovider", "-rx", *extra_args, *files]
    return run_python(args, cwd, server, timeout, python, extra_env)


def caught(run: Run) -> bool:
    """True when a pytest run failed because a test failed, not because the run broke."""
    return run.returncode != 0 and not run.timed_out and run.counts.get("failed", 0) >= 1 \
        and run.counts.get("error", 0) == 0


def clean_run_result(report: Report, name: str, run: Run, min_passed: int = 1) -> bool:
    if run.timed_out:
        return report.add(name, False, "timed out", "Check for an endless loop or a call that waits forever.")
    if run.ok and run.counts.get("passed", 0) >= min_passed:
        return report.add(name, True, f"{run.counts.get('passed', 0)} passed")
    if run.ok:
        return report.add(name, False, f"{run.counts.get('passed', 0)} passed, expected at least {min_passed}",
                          "Add the missing tests.")
    detail = f"{run.counts.get('failed', 0)} failed" if run.counts.get("failed") else run.tail()
    return report.add(name, False, detail,
                      "Run the same command by hand against `uv run qa-shift` with no lab bugs "
                      "and fix what it reports.")


def bug_results(report: Report, files: Sequence[str], cwd: Path, bugs: Sequence[tuple[str, str]],
                timeout: int = 300, **kw) -> dict[str, Run]:
    """For each (bug, hint) start a server with that bug and require the learner's tests to fail.

    Returns the run for each bug so a checker can look at the failure output too."""
    runs: dict[str, Run] = {}
    for bug, label in bugs:
        with LabServer([bug]) as server:
            run = run_pytest(files, cwd, server, timeout, **kw)
        runs[bug] = run
        if caught(run):
            report.add(f"tests fail with {bug} on", True, f"{run.counts.get('failed', 0)} failed")
        elif run.timed_out or run.counts.get("error", 0) or run.counts.get("passed", 0) == 0:
            report.add(f"tests fail with {bug} on", False, run.tail(),
                       "The run broke instead of failing a test. Fix the clean run first.")
        else:
            report.add(f"tests fail with {bug} on", False, "every test still passed",
                       label)
    return runs


# Dataset helpers --------------------------------------------------------------------------------
def read_jsonl(path: Path) -> tuple[list[dict], str | None]:
    rows = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            return rows, f"line {i} is not valid JSON ({exc.msg})"
        if not isinstance(row, dict):
            return rows, f"line {i} is not a JSON object"
        rows.append(row)
    return rows, None


def sections_present(text: str, wanted: dict[str, Sequence[str]]) -> tuple[list[str], list[str]]:
    """wanted maps a section label to words that may name it. Returns (found, missing) labels."""
    low = text.lower()
    found, missing = [], []
    for label, words in wanted.items():
        (found if any(w.lower() in low for w in words) else missing).append(label)
    return found, missing


def check_markdown(report: Report, label: str, path: Path | None, wanted: dict[str, Sequence[str]],
                   max_words: int | None = None, need_trace: bool = False, filename: str = "") -> str:
    """Structural check of a written report: required sections, length, evidence. Returns its text."""
    if path is None:
        report.add(f"{label} exists", False, f"{filename} not found", f"Write {filename} as the lab describes.")
        return ""
    text = path.read_text(encoding="utf-8", errors="replace")
    if wanted:
        found, missing = sections_present(text, wanted)
        report.add(f"{label} has the required sections", not missing,
                   f"missing: {', '.join(missing)}" if missing else f"{len(found)} of {len(wanted)} sections",
                   "Follow the structure given in the lab, one labelled part for each item.")
    if max_words is not None:
        words = len(text.split())
        report.add(f"{label} is about one page", 80 <= words <= max_words, f"{words} words",
                   f"Aim for fewer than {max_words} words and more than a stub.")
    if need_trace:
        report.add(f"{label} cites trace ids as evidence",
                   bool(re.search(r"trace\W{0,4}(id)?\W{0,4}\d+", text, re.I)), "",
                   "Evidence you cannot reopen is an opinion: quote a trace id.")
    return text
