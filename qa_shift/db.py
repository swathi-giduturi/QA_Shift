"""SQLite storage for progress, quiz attempts, model-call traces, reviews and agent runs."""

from __future__ import annotations

import json
import sqlite3
import threading
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

SCHEMA = """
CREATE TABLE IF NOT EXISTS progress (
    learner_id   TEXT NOT NULL,
    lesson_id    TEXT NOT NULL,
    completed_at TEXT NOT NULL,
    PRIMARY KEY (learner_id, lesson_id)
);
CREATE TABLE IF NOT EXISTS quiz_attempts (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    learner_id TEXT NOT NULL,
    module_id  TEXT NOT NULL,
    score      INTEGER NOT NULL,
    total      INTEGER NOT NULL,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS placement_results (
    learner_id  TEXT PRIMARY KEY,
    result_json TEXT NOT NULL,
    created_at  TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS llm_calls (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at    TEXT NOT NULL,
    feature       TEXT NOT NULL,
    learner_id    TEXT NOT NULL,
    provider      TEXT NOT NULL,
    model         TEXT NOT NULL,
    latency_ms    INTEGER,
    input_tokens  INTEGER,
    output_tokens INTEGER,
    request_json  TEXT NOT NULL,
    response_text TEXT,
    warnings_json TEXT,
    error         TEXT
);
CREATE TABLE IF NOT EXISTS reviews (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    learner_id    TEXT NOT NULL,
    lesson_id     TEXT NOT NULL,
    days_from_now INTEGER NOT NULL,
    due_on        TEXT NOT NULL,
    created_at    TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS agent_runs (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    kind       TEXT NOT NULL,
    learner_id TEXT NOT NULL,
    created_at TEXT NOT NULL,
    run_json   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS requests (
    request_id     TEXT PRIMARY KEY,
    ts             REAL NOT NULL,
    created_at     TEXT NOT NULL,
    endpoint       TEXT NOT NULL,
    name           TEXT NOT NULL,
    learner_id     TEXT NOT NULL,
    simulated      INTEGER NOT NULL DEFAULT 0,
    profile        TEXT,
    status         TEXT NOT NULL,
    http_status    INTEGER,
    latency_ms     INTEGER,
    provider       TEXT,
    model          TEXT,
    prompt_version TEXT,
    input_tokens   INTEGER,
    output_tokens  INTEGER,
    refused        INTEGER,
    cached         INTEGER,
    guard_blocked  INTEGER,
    topic          TEXT,
    lesson_id      TEXT,
    question       TEXT,
    answer         TEXT,
    answer_words   INTEGER,
    canary_leak    INTEGER,
    error          TEXT
);
CREATE INDEX IF NOT EXISTS requests_ts ON requests (ts);
CREATE TABLE IF NOT EXISTS spans (
    span_id         TEXT PRIMARY KEY,
    request_id      TEXT NOT NULL,
    parent_id       TEXT,
    name            TEXT NOT NULL,
    ts              REAL NOT NULL,
    start_ms        REAL NOT NULL,
    duration_ms     REAL,
    status          TEXT NOT NULL,
    attributes_json TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS spans_request ON spans (request_id);
CREATE INDEX IF NOT EXISTS spans_ts ON spans (ts);
CREATE TABLE IF NOT EXISTS ratings (
    learner_id TEXT NOT NULL,
    request_id TEXT NOT NULL,
    rating     TEXT NOT NULL,
    comment    TEXT,
    created_at TEXT NOT NULL,
    PRIMARY KEY (learner_id, request_id)
);
CREATE TABLE IF NOT EXISTS online_evals (
    request_id  TEXT PRIMARY KEY,
    created_at  TEXT NOT NULL,
    passed      INTEGER NOT NULL,
    judge_score INTEGER,
    checks_json TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS lab_checks (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    learner_id   TEXT NOT NULL,
    lab_id       TEXT NOT NULL,
    passed       INTEGER NOT NULL,
    checks_passed INTEGER NOT NULL,
    checks_total INTEGER NOT NULL,
    result_json  TEXT NOT NULL,
    created_at   TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS lab_checks_learner ON lab_checks (learner_id, lab_id);
CREATE TABLE IF NOT EXISTS monitor_state (
    key        TEXT PRIMARY KEY,
    value_json TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


def _scrub(value: Any) -> Any:
    """Mask the canary and personal data in anything stored for monitoring (Phase 5)."""
    from .guard import check  # local import: guard has no dependency on the store

    if isinstance(value, str):
        return check(value, "output", frozenset())["masked_text"] if value else value
    if isinstance(value, dict):
        return {k: _scrub(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_scrub(v) for v in value]
    return value


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(str(path), check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock:
            self._conn.executescript(SCHEMA)
            self._conn.commit()

    # Progress -------------------------------------------------------------
    def completed_lessons(self, learner_id: str) -> list[str]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT lesson_id FROM progress WHERE learner_id = ? ORDER BY completed_at",
                (learner_id,),
            ).fetchall()
        return [r["lesson_id"] for r in rows]

    def set_complete(self, learner_id: str, lesson_id: str, done: bool) -> None:
        with self._lock:
            if done:
                self._conn.execute(
                    "INSERT OR IGNORE INTO progress VALUES (?, ?, ?)",
                    (learner_id, lesson_id, _now()),
                )
            else:
                self._conn.execute(
                    "DELETE FROM progress WHERE learner_id = ? AND lesson_id = ?",
                    (learner_id, lesson_id),
                )
            self._conn.commit()

    def completed_dates(self, learner_id: str) -> dict[str, str]:
        """lesson id -> ISO timestamp of when the learner marked it complete."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT lesson_id, completed_at FROM progress WHERE learner_id = ? ORDER BY completed_at",
                (learner_id,),
            ).fetchall()
        return {r["lesson_id"]: r["completed_at"] for r in rows}

    # Lab checks ------------------------------------------------------------
    def record_lab_check(self, learner_id: str, lab_id: str, checks: list[dict[str, Any]]) -> dict[str, Any]:
        """Store one self-reported lab check. `passed` is derived from the checks, never taken as given."""
        clean = [{"name": str(c.get("name", ""))[:200], "passed": bool(c.get("passed")),
                  "detail": str(c.get("detail", ""))[:300], "hint": str(c.get("hint", ""))[:300]}
                 for c in checks[:100]]
        ok = sum(c["passed"] for c in clean)
        passed = bool(clean) and ok == len(clean)
        created = _now()
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO lab_checks (learner_id, lab_id, passed, checks_passed, checks_total,"
                " result_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (learner_id, lab_id, int(passed), ok, len(clean), json.dumps(clean), created),
            )
            self._conn.commit()
        return {"id": cur.lastrowid, "lab_id": lab_id, "passed": passed, "checks_passed": ok,
                "checks_total": len(clean), "checked_at": created}

    def lab_check_history(self, learner_id: str) -> dict[str, dict[str, Any]]:
        """Per lab: attempts, latest result, and the first time it passed."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT lab_id, passed, checks_passed, checks_total, created_at FROM lab_checks"
                " WHERE learner_id = ? ORDER BY id", (learner_id,),
            ).fetchall()
        out: dict[str, dict[str, Any]] = {}
        for r in rows:
            entry = out.setdefault(r["lab_id"], {"attempts": 0, "first_passed_at": None})
            entry["attempts"] += 1
            entry.update(last_checked_at=r["created_at"], last_passed=bool(r["passed"]),
                         checks_passed=r["checks_passed"], checks_total=r["checks_total"])
            if r["passed"] and entry["first_passed_at"] is None:
                entry["first_passed_at"] = r["created_at"]
        return out

    # Placement -------------------------------------------------------------
    def save_placement(self, learner_id: str, result: dict[str, Any]) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO placement_results (learner_id, result_json, created_at) VALUES (?, ?, ?)"
                " ON CONFLICT(learner_id) DO UPDATE SET result_json = excluded.result_json,"
                " created_at = excluded.created_at",
                (learner_id, json.dumps(result), _now()),
            )
            self._conn.commit()

    def get_placement(self, learner_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT result_json FROM placement_results WHERE learner_id = ?", (learner_id,)
            ).fetchone()
        return json.loads(row["result_json"]) if row else None

    # Quizzes --------------------------------------------------------------
    def record_quiz(self, learner_id: str, module_id: str, score: int, total: int) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO quiz_attempts (learner_id, module_id, score, total, created_at)"
                " VALUES (?, ?, ?, ?, ?)",
                (learner_id, module_id, score, total, _now()),
            )
            self._conn.commit()

    def quiz_attempts(self, learner_id: str) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT module_id, score, total, created_at FROM quiz_attempts WHERE learner_id = ?"
                " ORDER BY id", (learner_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def quiz_best(self, learner_id: str) -> dict[str, int]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT module_id, MAX(score) AS best FROM quiz_attempts"
                " WHERE learner_id = ? GROUP BY module_id",
                (learner_id,),
            ).fetchall()
        return {r["module_id"]: r["best"] for r in rows}

    # Traces ---------------------------------------------------------------
    def log_call(
        self,
        *,
        feature: str,
        learner_id: str,
        provider: str,
        model: str,
        request: dict[str, Any],
        response_text: str | None,
        latency_ms: int | None = None,
        input_tokens: int | None = None,
        output_tokens: int | None = None,
        warnings: list[str] | None = None,
        error: str | None = None,
    ) -> int:
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO llm_calls (created_at, feature, learner_id, provider, model,"
                " latency_ms, input_tokens, output_tokens, request_json, response_text,"
                " warnings_json, error) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    _now(), feature, learner_id, provider, model, latency_ms,
                    input_tokens, output_tokens, json.dumps(request),
                    response_text, json.dumps(warnings or []), error,
                ),
            )
            self._conn.commit()
            return int(cur.lastrowid)

    def list_calls(self, limit: int = 50, feature: str | None = None) -> list[dict[str, Any]]:
        sql = (
            "SELECT id, created_at, feature, learner_id, provider, model, latency_ms,"
            " input_tokens, output_tokens, substr(response_text, 1, 160) AS preview, error"
            " FROM llm_calls"
        )
        params: list[Any] = []
        if feature:
            sql += " WHERE feature = ?"
            params.append(feature)
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        with self._lock:
            rows = self._conn.execute(sql, params).fetchall()
        return [dict(r) for r in rows]

    def get_call(self, call_id: int) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM llm_calls WHERE id = ?", (call_id,)).fetchone()
        if row is None:
            return None
        data = dict(row)
        data["request"] = json.loads(data.pop("request_json"))
        data["warnings"] = json.loads(data.pop("warnings_json") or "[]")
        return data

    def usage(self, learner_id: str) -> list[dict[str, Any]]:
        """Successful model calls per feature for one learner (Phase 4 usage report)."""
        with self._lock:
            rows = self._conn.execute(
                "SELECT feature, provider, COUNT(*) AS calls,"
                " COALESCE(SUM(input_tokens), 0) AS input_tokens,"
                " COALESCE(SUM(output_tokens), 0) AS output_tokens"
                " FROM llm_calls WHERE learner_id = ? AND error IS NULL"
                " GROUP BY feature, provider ORDER BY feature",
                (learner_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    # Reviews (written by the study agent) ------------------------------------
    def add_review(self, learner_id: str, lesson_id: str, days_from_now: int) -> dict[str, Any]:
        due = (date.today() + timedelta(days=days_from_now)).isoformat()
        created = _now()
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO reviews (learner_id, lesson_id, days_from_now, due_on, created_at)"
                " VALUES (?, ?, ?, ?, ?)",
                (learner_id, lesson_id, days_from_now, due, created),
            )
            self._conn.commit()
        return {"id": int(cur.lastrowid), "lesson_id": lesson_id,
                "days_from_now": days_from_now, "due_on": due, "created_at": created}

    def list_reviews(self, learner_id: str) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT id, lesson_id, days_from_now, due_on, created_at FROM reviews"
                " WHERE learner_id = ? ORDER BY id",
                (learner_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def clear_reviews(self, learner_id: str) -> int:
        with self._lock:
            cur = self._conn.execute("DELETE FROM reviews WHERE learner_id = ?", (learner_id,))
            self._conn.commit()
        return cur.rowcount

    # Agent and coach runs ------------------------------------------------------
    def save_run(self, kind: str, learner_id: str, run: dict[str, Any]) -> int:
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO agent_runs (kind, learner_id, created_at, run_json) VALUES (?, ?, ?, ?)",
                (kind, learner_id, _now(), json.dumps(run)),
            )
            self._conn.commit()
        return int(cur.lastrowid)

    def get_run(self, run_id: int, kind: str, learner_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT id, run_json FROM agent_runs WHERE id = ? AND kind = ? AND learner_id = ?",
                (run_id, kind, learner_id),
            ).fetchone()
        if row is None:
            return None
        return {"run_id": row["id"], **json.loads(row["run_json"])}

    # Phase 5: requests and spans ----------------------------------------------------
    def save_request(self, rec) -> None:
        """Store one request recorder (see qa_shift.spans). Text is masked first."""
        from .guard import CANARY_RULE

        info = rec.info
        answer = info.get("answer")
        canary = info.get("canary_leak")
        if answer is not None and canary is None:
            canary = bool(CANARY_RULE.search(answer))
        row = (
            rec.request_id, rec.ts, rec.created_at, rec.endpoint, rec.root["name"], rec.learner,
            int(rec.sim is not None), rec.sim.profile if rec.sim else None, info["status"],
            info["http_status"], rec.latency_ms, info["provider"], info["model"],
            rec.prompt_version, info["input_tokens"], info["output_tokens"],
            _bool(info["refused"]), _bool(info["cached"]), _bool(info["guard_blocked"]),
            info["topic"], info["lesson_id"], _scrub(info["question"]), _scrub(answer),
            len(answer.split()) if answer else None, _bool(canary), _scrub(info["error"]),
        )
        spans = [(s["span_id"], s["request_id"], s["parent_id"], s["name"],
                  rec.ts + s["start_ms"] / 1000, s["start_ms"], s["duration_ms"], s["status"],
                  json.dumps(_scrub(s["attributes"]))) for s in rec.spans]
        with self._lock:
            self._conn.execute(
                f"INSERT INTO requests VALUES ({', '.join('?' * len(row))})", row)
            self._conn.executemany("INSERT INTO spans VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", spans)
            self._conn.commit()

    def get_request(self, request_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM requests WHERE request_id = ?",
                                     (request_id,)).fetchone()
            spans = self._conn.execute(
                "SELECT * FROM spans WHERE request_id = ? ORDER BY start_ms, rowid",
                (request_id,)).fetchall()
        if row is None:
            return None
        return {"request": dict(row), "spans": [_span(s) for s in spans]}

    def list_spans(self, since_ts: float, limit: int) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT s.*, r.learner_id, r.simulated FROM spans s"
                " JOIN requests r ON r.request_id = s.request_id"
                " WHERE s.ts >= ? ORDER BY s.ts DESC LIMIT ?", (since_ts, limit)).fetchall()
        return [{**_span(r), "learner_id": r["learner_id"], "simulated": bool(r["simulated"])}
                for r in rows]

    def requests_since(self, since_ts: float, until_ts: float | None = None) -> list[dict[str, Any]]:
        sql = ("SELECT r.*, e.passed AS eval_passed, e.judge_score AS eval_judge_score,"
               " (SELECT SUM(rating = 'down') FROM ratings g WHERE g.request_id = r.request_id)"
               " AS downs,"
               " (SELECT COUNT(*) FROM ratings g WHERE g.request_id = r.request_id) AS ratings"
               " FROM requests r LEFT JOIN online_evals e ON e.request_id = r.request_id"
               " WHERE r.ts >= ?")
        params: list[Any] = [since_ts]
        if until_ts is not None:
            sql += " AND r.ts < ?"
            params.append(until_ts)
        with self._lock:
            rows = self._conn.execute(sql + " ORDER BY r.ts", params).fetchall()
        return [dict(r) for r in rows]

    def clear_monitoring(self, simulated_only: bool = True) -> int:
        where = "WHERE simulated = 1" if simulated_only else ""
        with self._lock:
            ids = [r[0] for r in self._conn.execute(f"SELECT request_id FROM requests {where}")]
            for table in ("spans", "ratings", "online_evals"):
                self._conn.executemany(f"DELETE FROM {table} WHERE request_id = ?",
                                       [(i,) for i in ids])
            self._conn.executemany("DELETE FROM requests WHERE request_id = ?", [(i,) for i in ids])
            self._conn.commit()
        return len(ids)

    # Phase 5: ratings, online evals, monitor state -------------------------------------
    def save_rating(self, learner_id: str, request_id: str, rating: str,
                    comment: str | None) -> dict[str, Any]:
        created = _now()
        with self._lock:
            self._conn.execute(
                "INSERT INTO ratings VALUES (?, ?, ?, ?, ?) ON CONFLICT (learner_id, request_id)"
                " DO UPDATE SET rating = excluded.rating, comment = excluded.comment,"
                " created_at = excluded.created_at",
                (learner_id, request_id, rating, _scrub(comment), created))
            self._conn.commit()
        return {"request_id": request_id, "rating": rating, "comment": comment,
                "created_at": created}

    def get_ratings(self, request_id: str) -> list[dict[str, Any]]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT learner_id, rating, comment, created_at FROM ratings"
                " WHERE request_id = ? ORDER BY learner_id", (request_id,)).fetchall()
        return [dict(r) for r in rows]

    def save_eval(self, request_id: str, passed: bool, judge_score: int | None,
                  checks: dict[str, Any]) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT OR REPLACE INTO online_evals VALUES (?, ?, ?, ?, ?)",
                (request_id, _now(), int(passed), judge_score, json.dumps(checks)))
            self._conn.commit()

    def get_eval(self, request_id: str) -> dict[str, Any] | None:
        with self._lock:
            row = self._conn.execute("SELECT * FROM online_evals WHERE request_id = ?",
                                     (request_id,)).fetchone()
        if row is None:
            return None
        data = dict(row)
        data["checks"] = json.loads(data.pop("checks_json"))
        data["passed"] = bool(data["passed"])
        return data

    def get_state(self, key: str) -> Any:
        with self._lock:
            row = self._conn.execute("SELECT value_json FROM monitor_state WHERE key = ?",
                                     (key,)).fetchone()
        return json.loads(row["value_json"]) if row else None

    def set_state(self, key: str, value: Any) -> None:
        with self._lock:
            self._conn.execute("INSERT OR REPLACE INTO monitor_state VALUES (?, ?, ?)",
                               (key, json.dumps(value), _now()))
            self._conn.commit()


def _bool(value: Any) -> int | None:
    return None if value is None else int(bool(value))


def _span(row) -> dict[str, Any]:
    data = dict(row)
    data["attributes"] = json.loads(data.pop("attributes_json"))
    return data
