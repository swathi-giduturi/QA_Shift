"""Mutation score for a submitted pytest file (Phase 6).

Each lab bug acts as a mutant. The submitted file runs once against a clean app and once per
listed bug; a mutant is killed when at least one test that passed on the clean app fails with
the bug on.

Sandbox design (submitted code is untrusted):
- The code is written to a fresh temporary directory and run by `python -I -B -m pytest` in a child
  process with that directory as its working directory, a stripped environment (no API keys, no
  QA_SHIFT_* settings), HOME and TMPDIR pointing into the directory, plugin autoloading off and
  no cache provider. The child gets a wall-clock timeout (60 s by default) and is killed with
  its whole process group when it runs over; on POSIX the child also sets CPU-time and
  file-size limits on itself before the tests load.
- The app under test is never the learner's practice server or its database. For each run the
  parent process builds a fresh in-process app instance (its own temporary SQLite file, demo
  latency off, a high rate limit, tutor temperature 0) and serves it with uvicorn on a free
  127.0.0.1 port. The child only gets that URL (QA_SHIFT_BASE_URL; literal
  http://127.0.0.1:8000 and http://localhost:8000 in the code are rewritten to it).
- A conftest.py written next to the code installs a Python audit hook before the test module is
  imported. Audit hooks cannot be removed. It refuses: network connections other than to the
  run's own port on 127.0.0.1 (and name lookups other than localhost), starting processes,
  opening the project's data directory, .env or any SQLite file, and writing, deleting or
  renaming files outside the run directory.
- The file is limited to 50 KB and the request to 12 mutants. One mutation job runs at a time.

This is defence in depth for a local practice tool, not a hardened sandbox: code that uses
ctypes to patch the interpreter could get round the hook. Run untrusted files you did not write
only on a machine where that would not matter.
"""

from __future__ import annotations

import dataclasses
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from .config import ROOT, Settings

MAX_CODE_BYTES = 50 * 1024
MAX_MUTANTS = 12
RUN_TIMEOUT_S = 60.0
PARALLEL_RUNS = 4

_job_lock = threading.Lock()


class Busy(Exception):
    pass


SANDBOX_CONFTEST = r'''
# Written by QA Shift's mutation runner. Installs an audit hook before the tests are imported.
import os
import sys

_PORT = int(os.environ["QA_SHIFT_SANDBOX_PORT"])
_WORKDIR = os.path.realpath(os.environ["QA_SHIFT_SANDBOX_DIR"])
_BLOCKED = [os.path.realpath(p) for p in os.environ.get("QA_SHIFT_SANDBOX_BLOCKED", "").split(os.pathsep) if p]
_LOCAL = {"127.0.0.1", "localhost", "::1"}
_WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC


def _real(path):
    try:
        return os.path.realpath(os.fsdecode(path))
    except Exception:
        return None


def _inside(path, root):
    return path == root or path.startswith(root + os.sep)


def _check_path(path, writing):
    p = _real(path)
    if p is None:
        return
    if any(_inside(p, b) for b in _BLOCKED) or p.endswith((".db", ".sqlite", ".sqlite3", ".env")):
        raise PermissionError(f"sandbox: access to {p} is not allowed")
    if writing and not _inside(p, _WORKDIR) and p != "/dev/null":
        raise PermissionError(f"sandbox: writing outside the run directory is not allowed ({p})")


def _hook(event, args):
    if event == "socket.connect":
        addr = args[1]
        if not (isinstance(addr, tuple) and addr[0] in _LOCAL and addr[1] == _PORT):
            raise PermissionError(f"sandbox: network access to {addr!r} is not allowed")
    elif event == "socket.getaddrinfo":
        if args[0] not in _LOCAL and args[0] not in (b"127.0.0.1", b"localhost"):
            raise PermissionError(f"sandbox: name lookup for {args[0]!r} is not allowed")
    elif event in ("subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn",
                   "os.fork", "os.forkpty", "pty.spawn"):
        raise PermissionError(f"sandbox: {event} is not allowed")
    elif event == "open":
        path, mode, flags = (list(args) + [None, None])[:3]
        if isinstance(path, int):
            return
        writing = bool(mode and any(c in str(mode) for c in "wax+")) or bool(
            isinstance(flags, int) and flags & _WRITE_FLAGS)
        _check_path(path, writing)
    elif event in ("os.remove", "os.rmdir", "shutil.rmtree", "os.truncate", "os.chmod",
                   "os.chown", "os.link", "os.symlink", "os.mkdir"):
        _check_path(args[0], True)
    elif event in ("os.rename", "shutil.move", "shutil.copyfile", "shutil.copytree"):
        _check_path(args[0], False)
        _check_path(args[1], True)


try:  # resource limits for this process (POSIX only)
    import resource

    _cpu = int(os.environ.get("QA_SHIFT_SANDBOX_CPU", "65"))
    resource.setrlimit(resource.RLIMIT_CPU, (_cpu, _cpu + 5))
    resource.setrlimit(resource.RLIMIT_FSIZE, (20 * 1024 * 1024, 20 * 1024 * 1024))
except (ImportError, ValueError, OSError):
    pass

sys.addaudithook(_hook)
'''


@dataclasses.dataclass
class RunResult:
    passed: list[str]
    failed: list[str]
    error: str | None = None  # the run as a whole failed (timeout, collection error, ...)
    duration_ms: int = 0
    output_tail: str = ""


class _Server:
    """An in-process app instance served by uvicorn on a free local port."""

    def __init__(self, settings: Settings):
        import uvicorn

        from .main import create_app

        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("127.0.0.1", 0))
        self.port = self.sock.getsockname()[1]
        config = uvicorn.Config(create_app(settings), log_level="error", lifespan="off",
                                access_log=False)
        self.server = uvicorn.Server(config)
        self.thread = threading.Thread(target=self.server.run, kwargs={"sockets": [self.sock]},
                                       daemon=True)

    def __enter__(self) -> "_Server":
        self.thread.start()
        deadline = time.monotonic() + 15
        while not self.server.started and time.monotonic() < deadline:
            if not self.thread.is_alive():
                raise RuntimeError("The app instance for the mutation run did not start")
            time.sleep(0.02)
        return self

    def __exit__(self, *exc) -> None:
        self.server.should_exit = True
        self.thread.join(timeout=10)
        self.sock.close()


def _parse_junit(path: Path) -> tuple[list[str], list[str]]:
    passed, failed = [], []
    root = ET.parse(path).getroot()
    for case in root.iter("testcase"):
        name = case.get("name", "?")
        tags = {child.tag for child in case}
        if tags & {"failure", "error"}:
            failed.append(name)
        elif "skipped" not in tags:
            passed.append(name)
    return passed, failed


def run_once(code: str, settings: Settings, bugs: frozenset[str],
             timeout: float = RUN_TIMEOUT_S) -> RunResult:
    """Run the code against a fresh app instance with `bugs` on."""
    start = time.perf_counter()
    workdir = Path(tempfile.mkdtemp(prefix="qa-shift-mut-"))
    appdir = Path(tempfile.mkdtemp(prefix="qa-shift-mut-app-"))
    try:
        app_settings = dataclasses.replace(
            settings, db_path=appdir / "app.db", lab_bugs=bugs, demo_latency=False,
            rate_limit=1_000_000, tutor_temperature=0.0)
        with _Server(app_settings) as srv:
            url = f"http://127.0.0.1:{srv.port}"
            source = code.replace("http://127.0.0.1:8000", url).replace("http://localhost:8000", url)
            (workdir / "test_submission.py").write_text(source, encoding="utf-8")
            (workdir / "conftest.py").write_text(SANDBOX_CONFTEST, encoding="utf-8")
            (workdir / "pytest.ini").write_text("[pytest]\naddopts =\n", encoding="utf-8")
            blocked = [str(ROOT / "data"), str(ROOT / ".env"), str(appdir),
                       str(Path(settings.db_path).parent)]
            env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": str(workdir),
                   "TMPDIR": str(workdir), "PYTHONDONTWRITEBYTECODE": "1",
                   "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "QA_SHIFT_BASE_URL": url,
                   "QA_SHIFT_SANDBOX_PORT": str(srv.port), "QA_SHIFT_SANDBOX_DIR": str(workdir),
                   "QA_SHIFT_SANDBOX_BLOCKED": os.pathsep.join(blocked), "NO_PROXY": "*",
                   "QA_SHIFT_SANDBOX_CPU": str(int(timeout) + 5)}
            cmd = [sys.executable, "-I", "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider",
                   "-c", str(workdir / "pytest.ini"), "--rootdir", str(workdir),
                   "--junitxml", str(workdir / "report.xml"), "test_submission.py"]
            posix = os.name == "posix"
            proc = subprocess.Popen(cmd, cwd=workdir, env=env, stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, start_new_session=posix)
            try:
                out, _ = proc.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                if posix:
                    os.killpg(proc.pid, signal.SIGKILL)
                else:
                    proc.kill()
                proc.communicate()
                return RunResult([], [], f"The test run took longer than {timeout:g} s and was "
                                         f"stopped", int((time.perf_counter() - start) * 1000))
        tail = out.decode("utf-8", "replace")[-2000:]
        report = workdir / "report.xml"
        if not report.exists():
            return RunResult([], [], "pytest did not produce a report (exit code "
                                     f"{proc.returncode})", int((time.perf_counter() - start) * 1000),
                             tail)
        passed, failed = _parse_junit(report)
        error = None
        collect_error = "error during collection" in tail or "errors during collection" in tail
        failed = [name for name in failed if name not in ("", "test_submission")]
        if collect_error:  # syntax or import error in the file
            error = "The file could not be collected (syntax or import error)"
        elif proc.returncode in (2, 3, 4):  # interrupted, internal error, usage error
            error = f"pytest could not run the file (exit code {proc.returncode})"
        elif not passed and not failed:
            error = "pytest collected no tests"
        return RunResult(passed, failed, error, int((time.perf_counter() - start) * 1000), tail)
    finally:
        shutil.rmtree(workdir, ignore_errors=True)
        shutil.rmtree(appdir, ignore_errors=True)


def mutation_score(code: str, mutants: list[str], settings: Settings,
                   timeout: float = RUN_TIMEOUT_S) -> dict[str, Any]:
    if not _job_lock.acquire(blocking=False):
        raise Busy("A mutation run is already in progress. Try again when it finishes.")
    try:
        return _score(code, mutants, settings, timeout)
    finally:
        _job_lock.release()


def _score(code: str, mutants: list[str], settings: Settings, timeout: float) -> dict[str, Any]:
    started = time.perf_counter()
    base = run_once(code, settings, frozenset(), timeout)
    out: dict[str, Any] = {
        "baseline": {"passed": len(base.passed), "failed": len(base.failed),
                     "passed_tests": base.passed, "failed_tests": base.failed,
                     "error": base.error},
        "mutants": [], "mutation_score": None, "reason": None, "warnings": [],
    }
    if base.error or not base.passed:
        out["reason"] = (f"Baseline failed: {base.error}." if base.error else
                         "Baseline failed: no test passed against the clean app, so no mutant "
                         "can be killed.")
        out["baseline"]["output_tail"] = base.output_tail
        out["meta"] = _meta(started, timeout)
        return out
    if base.failed:
        out["warnings"].append(f"{len(base.failed)} test(s) failed against the clean app and are "
                               "left out of the score: " + ", ".join(base.failed))
    good = set(base.passed)
    with ThreadPoolExecutor(max_workers=PARALLEL_RUNS) as pool:
        results = list(pool.map(lambda flag: run_once(code, settings, frozenset({flag}), timeout),
                                mutants))
    for flag, res in zip(mutants, results):
        if res.error:
            # A run that cannot finish (for example a timeout caused by the bug) counts as killed.
            out["mutants"].append({"flag": flag, "killed": True, "failed_tests": [],
                                   "error": res.error})
            continue
        killers = [t for t in res.failed if t in good]
        out["mutants"].append({"flag": flag, "killed": bool(killers), "failed_tests": killers,
                               "error": None})
    if mutants:
        out["mutation_score"] = round(sum(m["killed"] for m in out["mutants"]) / len(mutants), 3)
    out["meta"] = _meta(started, timeout)
    return out


def _meta(started: float, timeout: float) -> dict[str, Any]:
    return {"duration_ms": int((time.perf_counter() - started) * 1000), "timeout_s": timeout,
            "max_code_bytes": MAX_CODE_BYTES, "max_mutants": MAX_MUTANTS}
