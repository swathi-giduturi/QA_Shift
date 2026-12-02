"""Loads the course structure, lessons and quizzes from the content folder."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import markdown
import yaml

MD_EXTENSIONS = ["fenced_code", "tables", "md_in_html", "sane_lists", "attr_list", "toc"]


@dataclass
class Lesson:
    id: str
    num: str
    title: str
    minutes: int
    kind: str
    module_id: str
    phase_id: str
    path: Path

    @property
    def available(self) -> bool:
        return self.path.exists()

    def markdown(self) -> str:
        if not self.available:
            return "_This lesson is being written. Check back soon._"
        return self.path.read_text(encoding="utf-8")

    def meta(self) -> dict[str, Any]:
        return {
            "id": self.id, "num": self.num, "title": self.title, "minutes": self.minutes,
            "kind": self.kind, "module_id": self.module_id, "phase_id": self.phase_id,
            "available": self.available,
        }


@dataclass
class Module:
    id: str
    code: str
    title: str
    phase_id: str
    outcome: str = ""
    weeks: str = ""
    topics: list[str] = field(default_factory=list)
    lessons: list[Lesson] = field(default_factory=list)


@dataclass
class Phase:
    id: str
    number: int
    title: str
    weeks: str
    status: str
    summary: str
    outcomes: list[str]
    modules: list[Module]


@dataclass
class PathStep:
    lesson: Lesson
    skip_if: str | None = None


@dataclass
class LearningPath:
    id: str
    title: str
    summary: str
    hours_note: str
    steps: list[PathStep]
    is_core: bool = False

    @property
    def lessons(self) -> list[Lesson]:
        return [s.lesson for s in self.steps]

    @property
    def total_minutes(self) -> int:
        return sum(s.lesson.minutes for s in self.steps)

    @property
    def required_minutes(self) -> int:
        """Minutes if every skippable step is skipped."""
        return sum(s.lesson.minutes for s in self.steps if not s.skip_if)

    @property
    def total_hours(self) -> float:
        return round(self.total_minutes / 60, 1)

    @property
    def required_hours(self) -> float:
        return round(self.required_minutes / 60, 1)

    def summary_dict(self) -> dict[str, Any]:
        return {
            "id": self.id, "title": self.title, "summary": self.summary,
            "hours_note": self.hours_note, "is_core": self.is_core,
            "lesson_count": len(self.steps), "total_minutes": self.total_minutes,
            "total_hours": self.total_hours,
            "required_minutes": self.required_minutes, "required_hours": self.required_hours,
            "has_skippable": self.required_minutes != self.total_minutes,
        }


SKILLS = ("python", "pytest", "ml")


class Course:
    def __init__(self, content_dir: Path):
        self.dir = content_dir
        raw = yaml.safe_load((content_dir / "course.yaml").read_text(encoding="utf-8"))
        self.title: str = raw["title"]
        self.tagline: str = raw.get("tagline", "")
        self.description: str = raw.get("description", "")
        self.tools: list[dict[str, Any]] = raw.get("tools", [])
        self.phases: list[Phase] = []
        self.lessons: dict[str, Lesson] = {}
        self.modules: dict[str, Module] = {}
        for p in raw["phases"]:
            modules = []
            for m in p.get("modules", []):
                module = Module(
                    id=m["id"], code=m["code"], title=m["title"], phase_id=p["id"],
                    outcome=m.get("outcome", ""), weeks=m.get("weeks", ""),
                    topics=m.get("topics", []),
                )
                for les in m.get("lessons", []):
                    lesson = Lesson(
                        id=les["id"], num=str(les["num"]), title=les["title"],
                        minutes=int(les.get("minutes", 30)), kind=les.get("kind", "lesson"),
                        module_id=m["id"], phase_id=p["id"],
                        path=content_dir / "lessons" / m["id"] / f"{les['id']}.md",
                    )
                    if lesson.id in self.lessons:
                        raise ValueError(f"Duplicate lesson id {lesson.id}")
                    self.lessons[lesson.id] = lesson
                    module.lessons.append(lesson)
                self.modules[module.id] = module
                modules.append(module)
            self.phases.append(Phase(
                id=p["id"], number=int(p["number"]), title=p["title"], weeks=p.get("weeks", ""),
                status=p.get("status", "coming_soon"), summary=p.get("summary", "").strip(),
                outcomes=p.get("outcomes", []), modules=modules,
            ))
        self.paths: list[LearningPath] = []
        for pr in raw.get("paths", []):
            steps: list[PathStep] = []
            if "steps" in pr:
                for st in pr["steps"]:
                    steps.append(PathStep(self.lessons[st["lesson"]], st.get("skip_if")))
            else:
                for mid in pr.get("modules", []):
                    steps.extend(PathStep(les) for les in self.modules[mid].lessons)
            self.paths.append(LearningPath(
                id=pr["id"], title=pr["title"], summary=" ".join(pr.get("summary", "").split()),
                hours_note=pr.get("hours_note", ""), steps=steps, is_core=pr["id"] == "core",
            ))
        self._order = list(self.lessons)
        self._html_cache: dict[str, str] = {}

    # Lookups --------------------------------------------------------------
    def path(self, path_id: str) -> LearningPath | None:
        return next((p for p in self.paths if p.id == path_id), None)

    def paths_for_lesson(self, lesson_id: str) -> list[LearningPath]:
        return [p for p in self.paths if any(s.lesson.id == lesson_id for s in p.steps)]

    def placement(self) -> dict[str, Any]:
        return yaml.safe_load((self.dir / "placement.yaml").read_text(encoding="utf-8"))

    def phase(self, phase_id: str) -> Phase | None:
        return next((p for p in self.phases if p.id == phase_id), None)

    def neighbours(self, lesson_id: str) -> tuple[Lesson | None, Lesson | None]:
        i = self._order.index(lesson_id)
        prev = self.lessons[self._order[i - 1]] if i > 0 else None
        nxt = self.lessons[self._order[i + 1]] if i + 1 < len(self._order) else None
        return prev, nxt

    def render(self, lesson: Lesson) -> str:
        if lesson.id not in self._html_cache or not lesson.available:
            html = markdown.markdown(lesson.markdown(), extensions=MD_EXTENSIONS)
            if not lesson.available:
                return html
            self._html_cache[lesson.id] = html
        return self._html_cache[lesson.id]

    def quiz(self, module_id: str) -> dict[str, Any] | None:
        path = self.dir / "quizzes" / f"{module_id}.yaml"
        if not path.exists():
            return None
        return yaml.safe_load(path.read_text(encoding="utf-8"))

    def corpus_sentences(self) -> list[str]:
        """Plain sentences from every available lesson, used by the demo model."""
        out: list[str] = []
        for lesson in self.lessons.values():
            if lesson.available:
                out.extend(split_sentences(lesson.markdown()))
        return out

    def to_dict(self) -> dict[str, Any]:
        return {
            "title": self.title,
            "tagline": self.tagline,
            "phases": [
                {
                    "id": p.id, "number": p.number, "title": p.title, "weeks": p.weeks,
                    "status": p.status, "summary": p.summary, "outcomes": p.outcomes,
                    "modules": [
                        {
                            "id": m.id, "code": m.code, "title": m.title, "weeks": m.weeks,
                            "outcome": m.outcome, "topics": m.topics,
                            "lessons": [les.meta() for les in m.lessons],
                        }
                        for m in p.modules
                    ],
                }
                for p in self.phases
            ],
        }


_CODE_BLOCK = re.compile(r"```.*?```", re.S)
_TAGS = re.compile(r"<[^>]+>")
_MD_MARKS = re.compile(r"[*_`#>|]+")
_SENT_SPLIT = re.compile(r"(?<=[.?!])\s+(?=[A-Z0-9\"(])")


def plain_text(md: str) -> str:
    text = _CODE_BLOCK.sub(" ", md)
    text = _TAGS.sub(" ", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = re.sub(r"^\s*[-+]\s+", "", text, flags=re.M)
    text = re.sub(r"^\s*\d+\.\s+", "", text, flags=re.M)
    text = re.sub(r"^\s*\|?\s*:?-{3,}.*$", " ", text, flags=re.M)
    text = _MD_MARKS.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def split_sentences(md: str) -> list[str]:
    sentences = []
    for block in re.split(r"\n\s*\n", _CODE_BLOCK.sub("\n\n", md)):
        if block.lstrip().startswith("|"):
            continue  # tables read badly as sentences
        text = plain_text(block)
        for s in _SENT_SPLIT.split(text):
            s = s.strip()
            if 25 <= len(s) <= 400:
                sentences.append(s if s[-1] in ".?!:" else s + ".")
    return sentences
