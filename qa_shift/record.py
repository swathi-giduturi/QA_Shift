"""The learner's completion record: lessons, quizzes and checked labs, with dates.

This is a self-issued record built from the learner's own activity in this app. It is not a
certification, an exam result or proof of identity, and nothing in it is verified by a third party.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .content import Course
from .db import Store
from .labcheck.registry import LABS

DISCLAIMER = (
    "This is a self-issued record of your own activity in QA Shift. It is not a certification, "
    "qualification or exam result, and nobody has verified it. Lesson completions are marked by you. "
    "Lab checks are run on your own machine by a script in this app; the result is stored as you "
    "reported it. Do not present it as an accredited credential."
)


def _day(stamp: str | None) -> str | None:
    return stamp[:10] if stamp else None


def lab_command(lab_id: str, learner: str = "<your id>") -> str:
    return f"uv run python -m qa_shift.labcheck {lab_id} <your-lab-folder> --learner {learner}"


def build_record(course: Course, store: Store, learner: str) -> dict[str, Any]:
    done = store.completed_dates(learner)
    attempts = store.quiz_attempts(learner)
    history = store.lab_check_history(learner)

    modules = []
    for phase in course.phases:
        for module in phase.modules:
            available = [l for l in module.lessons if l.available]
            finished = [{"id": l.id, "num": l.num, "title": l.title, "kind": l.kind,
                         "completed_on": _day(done[l.id])} for l in available if l.id in done]
            quiz = course.quiz(module.id)
            mine = [a for a in attempts if a["module_id"] == module.id]
            quiz_info = None
            if quiz is not None:
                pass_mark = quiz.get("pass_mark", len(quiz["questions"]))
                best = max(mine, key=lambda a: (a["score"], a["created_at"]), default=None)
                first_pass = next((a for a in mine if a["score"] >= pass_mark), None)
                quiz_info = {
                    "pass_mark": pass_mark, "total": len(quiz["questions"]), "attempts": len(mine),
                    "best_score": best["score"] if best else None,
                    "passed": first_pass is not None,
                    "passed_on": _day(first_pass["created_at"]) if first_pass else None,
                    "last_attempt_on": _day(mine[-1]["created_at"]) if mine else None,
                }
            modules.append({
                "id": module.id, "code": module.code, "title": module.title, "phase": phase.number,
                "lessons_total": len(available), "lessons_completed": len(finished),
                "module_complete": bool(available) and len(finished) == len(available),
                "completed_lessons": finished, "quiz": quiz_info,
            })

    labs = []
    for spec in LABS.values():
        h = history.get(spec.lab_id)
        lesson = course.lessons.get(spec.lab_id)
        labs.append({
            "lab_id": spec.lab_id, "number": spec.number, "title": spec.title,
            "lesson_marked_complete": spec.lab_id in done,
            "status": "not checked" if not h else ("passed" if h["last_passed"] else "checked, not passing yet"),
            "attempts": h["attempts"] if h else 0,
            "first_passed_on": _day(h["first_passed_at"]) if h else None,
            "last_checked_on": _day(h["last_checked_at"]) if h else None,
            "checks_passed": h["checks_passed"] if h else None,
            "checks_total": h["checks_total"] if h else None,
            "ever_passed": bool(h and h["first_passed_at"]),
            "command": lab_command(spec.lab_id, learner),
            "lesson_url": f"/lessons/{spec.lab_id}" if lesson else None,
        })

    lessons_total = sum(m["lessons_total"] for m in modules)
    lessons_done = sum(m["lessons_completed"] for m in modules)
    quizzes = [m for m in modules if m["quiz"]]
    return {
        "learner_id": learner,
        "issued_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "self_issued": True,
        "disclaimer": DISCLAIMER,
        "totals": {
            "lessons_completed": lessons_done, "lessons_total": lessons_total,
            "modules_complete": sum(m["module_complete"] for m in modules), "modules_total": len(modules),
            "quizzes_passed": sum(1 for m in quizzes if m["quiz"]["passed"]), "quizzes_total": len(quizzes),
            "labs_checked_passed": sum(l["ever_passed"] for l in labs), "labs_with_checker": len(labs),
        },
        "modules": modules,
        "labs": labs,
    }
