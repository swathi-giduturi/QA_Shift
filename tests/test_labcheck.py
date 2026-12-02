"""Auto-checked labs (Q8): every checker passes its reference solution and fails a weak sample.

Reference solutions and samples live in tests/fixtures/labcheck/<lab>/pass and /fail. Each check starts
private app instances on ports 8061-8069 and stops them afterwards; nothing here touches :8000.
"""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from qa_shift.labcheck import LABS, LabCheckError, resolve, run_lab
from qa_shift.labcheck.core import (LabServer, find_file, parse_counts, port_range, run_python,
                                    workspace)

FIXTURES = Path(__file__).parent / "fixtures" / "labcheck"
LAB_DIRS = {"m1b-lab2": "lab2", "m5-lab": "lab6", "m7-lab": "lab8", "m9-lab": "lab10",
            "m11-lab": "lab12", "m15-lab": "lab16"}
# One check name that the weak sample must fail, to prove the checker looks at the right thing.
SAMPLE_MUST_FAIL = {
    "m1b-lab2": "dataset has at least 14 samples",
    "m5-lab": "every item has a PASS or FAIL label",
    "m7-lab": "rag_eval.py runs and saves the run as JSON",
    "m9-lab": "suite passes on the healthy app",
    "m11-lab": "no unmasked canary",
    "m15-lab": "monitor_checks.py: all eight checks pass on the healthy app",
}
# Behavioural checks the reference must pass: tests fail when the lab bug is on.
BUG_CHECKS = {
    "m1b-lab2": ["tutor_off_topic", "tutor_ignore_length", "tutor_wrong_fact"],
    "m5-lab": ["judge_verbosity_bias", "judge_position_bias"],
    "m7-lab": ["rag_stale_index", "rag_small_chunks", "rag_ignore_context"],
    "m9-lab": ["agent_wrong_tool", "agent_bad_args", "agent_loop", "agent_ignore_tool_error",
               "agent_excess_agency"],
    "m11-lab": ["guard_injection_bypass", "guard_pii_miss", "secure_canary_leak"],
    "m15-lab": ["monitor_silent_errors", "monitor_sampling_bias", "monitor_stale_baseline",
                "alert_threshold_inverted", "rating_lost"],
}


def test_every_required_lab_has_a_checker_and_fixtures():
    assert set(LAB_DIRS) <= set(LABS)
    for lab_id, folder in LAB_DIRS.items():
        assert (FIXTURES / folder / "pass").is_dir() and (FIXTURES / folder / "fail").is_dir(), lab_id
    course_labs = {l.id for l in __import__("qa_shift.content", fromlist=["Course"]).Course(
        Path(__file__).parent.parent / "content").lessons.values() if l.kind == "lab"}
    assert set(LABS) <= course_labs, "registry lists a lab that is not in course.yaml"


@pytest.mark.parametrize("ref, lab_id", [("lab2", "m1b-lab2"), ("Lab 6", "m5-lab"), ("8", "m7-lab"),
                                         ("m9-lab", "m9-lab"), ("LAB12", "m11-lab"), ("16", "m15-lab")])
def test_resolve_accepts_aliases(ref, lab_id):
    assert resolve(ref).lab_id == lab_id


def test_resolve_unknown_lab_is_a_clear_error():
    with pytest.raises(LabCheckError, match="Labs with a checker"):
        resolve("lab3")


def test_parse_counts_reads_the_pytest_summary():
    out = "....\n=== 2 failed, 25 passed, 2 xfailed in 3.4s ==="
    assert parse_counts(out) == {"failed": 2, "passed": 25, "xfailed": 2}


def test_find_file_looks_in_subfolders_but_skips_virtualenvs(tmp_path):
    (tmp_path / "lab6").mkdir()
    (tmp_path / "lab6" / "judge_gold.jsonl").write_text("{}")
    (tmp_path / ".venv" / "lib").mkdir(parents=True)
    (tmp_path / ".venv" / "lib" / "other.md").write_text("x")
    assert find_file(tmp_path, "judge_gold.jsonl").parent.name == "lab6"
    assert find_file(tmp_path, "other.md") is None


def test_check_server_uses_a_reserved_port_and_the_requested_bugs():
    with LabServer(("tutor_off_topic",)) as server:
        assert server.port in port_range() and 8061 <= server.port <= 8069
        import httpx

        assert httpx.get(f"{server.url}/api/health").json()["lab_bugs"] == ["tutor_off_topic"]
    with pytest.raises(Exception):
        httpx.get(f"http://127.0.0.1:{server.port}/api/health", timeout=1)


def test_learner_code_that_calls_port_8000_reaches_the_private_server_instead():
    code = ("import httpx, requests; "
            "print(httpx.get('http://127.0.0.1:8000/api/health').json()['lab_bugs'], "
            "requests.get('http://localhost:8000/api/health').json()['lab_bugs'])")
    with LabServer(("tutor_wrong_fact",)) as server:
        run = run_python(["-c", code], Path.cwd(), server, 60)
    assert run.output.strip().splitlines()[-1] == "['tutor_wrong_fact'] ['tutor_wrong_fact']"


def test_checks_refuse_to_run_on_a_hosted_copy(monkeypatch):
    monkeypatch.setenv("QA_SHIFT_HOSTED", "1")
    with pytest.raises(LabCheckError, match="disabled"):
        LabServer(("tutor_wrong_fact",)).__enter__()


def test_workspace_copies_so_the_originals_are_never_changed(tmp_path):
    (tmp_path / "a.txt").write_text("one")
    with workspace(tmp_path) as ws:
        (ws / "a.txt").write_text("two")
    assert (tmp_path / "a.txt").read_text() == "one"


@pytest.mark.labcheck
@pytest.mark.parametrize("lab_id", list(LAB_DIRS))
def test_reference_solution_passes_every_check(lab_id):
    report = run_lab(lab_id, FIXTURES / LAB_DIRS[lab_id] / "pass")
    failed = [r.name + ": " + r.detail for r in report.results if not r.passed]
    assert report.passed, f"{lab_id} reference failed: {failed}"
    names = [r.name for r in report.results]
    for bug in BUG_CHECKS[lab_id]:
        assert any(f"{bug} on" in n for n in names), f"{lab_id}: no behavioural check for {bug}"
    assert len(names) >= 8


@pytest.mark.labcheck
@pytest.mark.parametrize("lab_id", list(LAB_DIRS))
def test_weak_sample_fails_with_hints(lab_id):
    report = run_lab(lab_id, FIXTURES / LAB_DIRS[lab_id] / "fail")
    assert not report.passed
    by_name = {r.name: r for r in report.results}
    assert SAMPLE_MUST_FAIL[lab_id] in by_name and not by_name[SAMPLE_MUST_FAIL[lab_id]].passed
    assert all(r.hint for r in report.results if not r.passed), "every failure carries a hint"
    text = report.render()
    assert "NOT YET" in text and "FAIL" in text


@pytest.mark.labcheck
def test_a_checker_that_catches_nothing_is_reported_per_bug():
    """The Lab 2 weak sample passes its own tests everywhere, so every bug check fails."""
    report = run_lab("lab2", FIXTURES / "lab2" / "fail")
    bug_rows = [r for r in report.results if "fail with" in r.name]
    assert len(bug_rows) == 3 and not any(r.passed for r in bug_rows)


def test_hints_do_not_name_planted_facts_or_mystery_bugs():
    """Hints are advice, not answers: no planted sentences, and mystery mode is never referenced."""
    sources = "".join(p.read_text() for p in (Path(__file__).parent.parent / "qa_shift" / "labcheck").rglob("*.py"))
    assert "longer than 100 words" not in sources and "mystery" not in sources.lower().replace(
        "QA_SHIFT_MYSTERY".lower(), "")


def test_cli_runs_stores_for_a_learner_and_returns_nonzero_on_failure(tmp_path):
    db = tmp_path / "cli.db"
    cmd = [sys.executable, "-m", "qa_shift.labcheck", "lab6", str(FIXTURES / "lab6" / "fail"),
           "--learner", "cli-learner", "--db", str(db), "--json"]
    env = {k: v for k, v in os.environ.items() if not k.startswith("QA_SHIFT_")}
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=300,
                          cwd=Path(__file__).parent.parent)
    assert proc.returncode == 1, proc.stderr
    body = json.loads(proc.stdout)
    assert body["passed"] is False and body["lab_id"] == "m5-lab"
    from qa_shift.db import Store

    hist = Store(db).lab_check_history("cli-learner")["m5-lab"]
    assert hist["attempts"] == 1 and hist["last_passed"] is False and hist["first_passed_at"] is None


def test_cli_unknown_lab_exits_2():
    proc = subprocess.run([sys.executable, "-m", "qa_shift.labcheck", "lab3", "."], capture_output=True,
                          text=True, cwd=Path(__file__).parent.parent)
    assert proc.returncode == 2 and "unknown lab" in proc.stderr


# Completion record ------------------------------------------------------------------------------
GOOD = {"checks": [{"name": "a", "passed": True, "detail": "ok"}, {"name": "b", "passed": True}]}
MIXED = {"checks": [{"name": "a", "passed": True}, {"name": "b", "passed": False, "hint": "look again"}]}


def test_lab_check_result_is_stored_per_learner_and_passed_is_derived(client):
    a, b = {"X-Learner-Id": "asha"}, {"X-Learner-Id": "ben"}
    # a client cannot claim a pass: the flag is derived from the checks
    r = client.post("/api/labchecks/lab6/result", headers=a, json={**MIXED, "passed": True}).json()
    assert r["passed"] is False and r["lab_id"] == "m5-lab" and r["checks_passed"] == 1
    assert client.post("/api/labchecks/m5-lab/result", headers=a, json=GOOD).json()["passed"] is True
    labs = {l["lab_id"]: l for l in client.get("/api/labchecks", headers=a).json()["labs"]}
    assert labs["m5-lab"]["history"]["attempts"] == 2 and labs["m5-lab"]["history"]["first_passed_at"]
    assert all(l["history"] is None for l in client.get("/api/labchecks", headers=b).json()["labs"])


def test_lab_check_result_validation(client):
    assert client.post("/api/labchecks/lab3/result", json=GOOD).status_code == 404
    assert client.post("/api/labchecks/lab6/result", json={"checks": []}).status_code == 422
    assert client.post("/api/labchecks/lab6/result", json={}).status_code == 422


def test_record_api_lists_modules_lessons_quizzes_and_labs_with_dates(client, course):
    h = {"X-Learner-Id": "rec1"}
    client.post("/api/progress/m0-l1/complete", headers=h)
    quiz = course.quiz("m0")
    right = {q["id"]: q["answer"] for q in quiz["questions"]}
    wrong = {q["id"]: (q["answer"] + 1) % len(q["options"]) for q in quiz["questions"]}
    client.post("/api/quizzes/m0/grade", headers=h, json={"answers": wrong})
    client.post("/api/quizzes/m0/grade", headers=h, json={"answers": right})
    client.post("/api/labchecks/lab2/result", headers=h, json=MIXED)
    client.post("/api/labchecks/lab6/result", headers=h, json=GOOD)

    rec = client.get("/api/record", headers=h).json()
    assert rec["self_issued"] is True and "not a certification" in rec["disclaimer"]
    assert rec["learner_id"] == "rec1"
    m0 = next(m for m in rec["modules"] if m["id"] == "m0")
    assert m0["lessons_completed"] == 1 and m0["completed_lessons"][0]["id"] == "m0-l1"
    assert len(m0["completed_lessons"][0]["completed_on"]) == 10
    assert m0["quiz"]["passed"] is True and m0["quiz"]["attempts"] == 2 and m0["quiz"]["passed_on"]
    labs = {l["lab_id"]: l for l in rec["labs"]}
    assert labs["m5-lab"]["status"] == "passed" and labs["m5-lab"]["first_passed_on"]
    assert labs["m1b-lab2"]["status"] == "checked, not passing yet" and labs["m1b-lab2"]["first_passed_on"] is None
    assert labs["m7-lab"]["status"] == "not checked"
    t = rec["totals"]
    assert t["lessons_completed"] == 1 and t["quizzes_passed"] == 1 and t["labs_checked_passed"] == 1
    assert t["labs_with_checker"] == len(LABS)


def test_record_is_per_learner_and_empty_by_default(client):
    rec = client.get("/api/record", headers={"X-Learner-Id": "nobody"}).json()
    assert rec["totals"]["lessons_completed"] == 0 and rec["totals"]["quizzes_passed"] == 0
    assert all(l["status"] == "not checked" for l in rec["labs"])


def test_record_json_download_sets_a_filename(client):
    resp = client.get("/api/record?download=1")
    assert "attachment" in resp.headers["content-disposition"] and resp.json()["self_issued"]


def test_record_page_says_it_is_self_issued_and_keeps_test_ids(client):
    h = {"X-Learner-Id": "pg1"}
    client.post("/api/progress/m0-l1/complete", headers=h)
    client.post("/api/labchecks/lab6/result", headers=h, json=GOOD)
    html = client.get("/record", headers=h).text
    for tid in ("record-title", "record-disclaimer", "record-totals", "record-modules", "record-labs",
                "record-print", "record-download-html", "record-download-json", "record-learner"):
        assert f'data-testid="{tid}"' in html, tid
    assert "Self-issued record, not a certification" in html
    assert html.count('data-testid="record-lab"') == len(LABS)
    assert 'data-lab="m5-lab" data-status="passed"' in html
    assert 'data-testid="record-lesson" data-lesson="m0-l1"' in html


def test_record_export_is_standalone_html(client):
    resp = client.get("/record/export.html", headers={"X-Learner-Id": "ex1"})
    text = resp.text
    assert "attachment" in resp.headers["content-disposition"]
    assert "<script" not in text and "/static/" not in text and 'data-testid="nav-' not in text
    assert "not a certification" in text and "ex1" in text


def test_nav_has_record_and_all_existing_test_ids(client):
    html = client.get("/").text
    for tid in ("brand", "nav-menu-toggle", "nav-group-learn", "nav-group-practise", "nav-group-operate",
                "nav-course", "nav-paths", "nav-placement", "nav-search", "nav-tools", "nav-record",
                "nav-playground", "nav-agent", "nav-coach", "nav-secure", "nav-grader", "nav-perf",
                "nav-testgen", "nav-synthdata", "nav-ml", "nav-traces", "nav-monitor", "nav-lab",
                "provider-status"):
        assert f'data-testid="{tid}"' in html, tid
    # the record link sits inside the Learn menu
    learn = html.split('id="navmenu-learn"', 1)[1].split("</div>", 1)[0]
    assert 'data-testid="nav-record"' in learn


def test_covered_lab_lessons_end_with_a_check_your_work_block(course):
    for lab_id, spec in LABS.items():
        md = course.lessons[lab_id].markdown()
        assert "Check your work" in md, lab_id
        assert f"python -m qa_shift.labcheck {lab_id} " in md, lab_id
