"""QA Shift web app: pages and JSON API."""

from __future__ import annotations

import time
import uuid
from pathlib import Path
from typing import Any, Literal

from fastapi import Body, Depends, FastAPI, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel, Field, field_validator

from . import (__version__, agent, coach, grader, guard, judge, ml, monitor, multimodal,
               mutation, mystery, perf, playground, rag, spans, synthdata, testgen, tutor)
from .config import KNOWN_LAB_BUGS, Settings, load_settings
from .content import Course
from .db import Store
from .llm import LLMError, LLMRequest, build_provider
from .labcheck.registry import LABS, resolve as resolve_lab
from .labcheck.core import LabCheckError
from .llm.tokens import split_pieces
from .record import build_record

HERE = Path(__file__).resolve().parent
COOKIE = "qa_shift_learner"


# Request bodies -----------------------------------------------------------
class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(max_length=8000)


class AskBody(BaseModel):
    lesson_id: str
    question: str = Field(min_length=1, max_length=2000)
    history: list[Turn] = Field(default_factory=list, max_length=20)

    @field_validator("question")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("question must not be blank")
        return v


class ClassifyBody(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class GenerateBody(BaseModel):
    system: str = Field(default="", max_length=8000)
    prompt: str = Field(min_length=1, max_length=8000)
    temperature: float | None = Field(default=None, ge=0.0, le=2.0)
    top_p: float | None = Field(default=None, gt=0.0, le=1.0)
    max_tokens: int = Field(default=300, ge=1, le=4000)
    seed: int | None = None


class RunBody(GenerateBody):
    runs: int = Field(default=3, ge=1, le=10)


class TokensBody(BaseModel):
    text: str = Field(max_length=20000)


class SearchBody(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    k: int = Field(default=5, ge=1, le=20)

    @field_validator("query")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("query must not be blank")
        return v


class CourseAskBody(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    k: int = Field(default=4, ge=1, le=10)

    @field_validator("question")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("question must not be blank")
        return v


class JudgeBody(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    answer: str = Field(max_length=8000)
    rubric: str = Field(min_length=1, max_length=4000)
    reference: str | None = Field(default=None, max_length=8000)


class CompareBody(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    answer_a: str = Field(max_length=8000)
    answer_b: str = Field(max_length=8000)
    rubric: str = Field(min_length=1, max_length=4000)


class AgentBody(BaseModel):
    goal: str = Field(min_length=1, max_length=2000)
    max_steps: int = Field(default=6, ge=1, le=12)

    @field_validator("goal")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("goal must not be blank")
        return v


class CoachBody(BaseModel):
    goal: str = Field(min_length=1, max_length=2000)
    background: str = Field(default="", max_length=4000)

    @field_validator("goal")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("goal must not be blank")
        return v


class GradeBody(BaseModel):
    answers: dict[str, int] = Field(default_factory=dict)


class LabCheckItem(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    passed: bool
    detail: str = Field(default="", max_length=300)
    hint: str = Field(default="", max_length=300)


class LabCheckBody(BaseModel):
    checks: list[LabCheckItem] = Field(min_length=1, max_length=100)


class PlacementBody(BaseModel):
    answers: dict[str, int] = Field(default_factory=dict)


class GuardBody(BaseModel):
    text: str = Field(min_length=1, max_length=8000)
    direction: Literal["input", "output"] = "input"


class FeedbackBody(BaseModel):
    question_id: str = Field(min_length=1, max_length=64)
    answer: str = Field(min_length=1, max_length=4000)

    @field_validator("answer")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("answer must not be blank")
        return v


class RatingBody(BaseModel):
    request_id: str = Field(min_length=1, max_length=64)
    rating: Literal["up", "down"]
    comment: str | None = Field(default=None, max_length=2000)


class SimulateBody(BaseModel):
    n: int = Field(default=100, ge=1, le=500)
    profile: Literal["normal", "drift", "attack", "mixed"] = "normal"
    seed: int = 7
    spread_minutes: float = Field(default=0, ge=0, le=1440)


class EvaluateBody(BaseModel):
    sample_rate: float = Field(default=0.2, ge=0.0, le=1.0)
    window_minutes: int = Field(default=60, ge=1, le=10080)
    seed: int | None = None


class BaselineBody(BaseModel):
    window_minutes: int = Field(default=60, ge=1, le=10080)


class TestgenBody(BaseModel):
    requirement: str = Field(min_length=1, max_length=8000)
    target: Literal["tutor", "secure-tutor", "agent", "grader", "api"] | None = None
    format: Literal["cases", "gherkin", "pytest"] = "cases"
    n: int = Field(default=8, ge=3, le=20)

    @field_validator("requirement")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("requirement must not be blank")
        return v


class MutationBody(BaseModel):
    code: str = Field(min_length=1)
    mutants: list[str] = Field(min_length=1, max_length=mutation.MAX_MUTANTS)

    @field_validator("code")
    @classmethod
    def small_enough(cls, v: str) -> str:
        if len(v.encode("utf-8")) > mutation.MAX_CODE_BYTES:
            raise ValueError(f"code is over the {mutation.MAX_CODE_BYTES // 1024} KB limit")
        return v

    @field_validator("mutants")
    @classmethod
    def known_flags(cls, v: list[str]) -> list[str]:
        unknown = sorted(set(v) - KNOWN_LAB_BUGS.keys())
        if unknown:
            raise ValueError(f"unknown lab bugs: {unknown}")
        return list(dict.fromkeys(v))


class SynthBody(BaseModel):
    kind: Literal["tutor_questions", "personas"]
    n: int = Field(default=20, ge=1, le=100)
    seed: int = 1
    topics: list[str] | None = Field(default=None, max_length=len(synthdata.ALL_TOPICS))

    @field_validator("topics")
    @classmethod
    def known_topics(cls, v: list[str] | None) -> list[str] | None:
        if v is not None:
            unknown = sorted(set(v) - set(synthdata.ALL_TOPICS))
            if unknown or not v:
                raise ValueError(f"topics must be a non-empty list from {synthdata.ALL_TOPICS}")
        return v


class MysteryBody(BaseModel):
    guesses: list[str] = Field(max_length=10)


# Classic ML service (Q5). Rows are validated by qa_shift/ml.py, not by Pydantic, so the service
# decides what is a schema error (and the ml_silent_coercion lab bug can get that wrong).
class MLTrainBody(BaseModel):
    seed: int = Field(default=ml.DEFAULT_SEED, ge=0, le=2**31 - 1)


class MLRowsBody(BaseModel):
    dataset: str | None = Field(default=None, max_length=64)
    rows: list[Any] | None = Field(default=None, max_length=ml.MAX_ROWS)


class MLEvaluateBody(MLRowsBody):
    slices: list[Literal["component", "language", "reporter_type", "crash",
                         "affected_users"]] | None = Field(default=None, min_length=1)


class MLValidateBody(MLRowsBody):
    require_label: bool | None = None


# Multimodal and voice (Q9). Media travel as base64 in JSON, or by fixture id.
B64_IMAGE_MAX = 7_000_000  # about 5 MB of image once decoded
B64_AUDIO_MAX = 14_000_000  # about 10 MB of audio once decoded


class MMImageBody(BaseModel):
    image_id: str | None = Field(default=None, max_length=64)
    image_base64: str | None = Field(default=None, max_length=B64_IMAGE_MAX)


class MMAskBody(MMImageBody):
    question: str = Field(min_length=1, max_length=500)
    mode: Literal["vision", "document"] = "vision"
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)
    seed: int | None = None

    @field_validator("question")
    @classmethod
    def not_blank(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("question must not be blank")
        return v


class MMExtractBody(MMImageBody):
    engine: Literal["auto", "system", "vision"] = "auto"


class MMTranscribeBody(BaseModel):
    audio_id: str | None = Field(default=None, max_length=64)
    audio_base64: str | None = Field(default=None, max_length=B64_AUDIO_MAX)
    language: Literal["en", "es", "de"] | None = None


class MMSTTEvalBody(BaseModel):
    slices: list[str] | None = Field(default=None, min_length=1, max_length=20)
    audio_ids: list[str] | None = Field(default=None, min_length=1, max_length=100)
    language: Literal["clip", "en", "es", "de"] | None = "clip"


class MMTTSBody(BaseModel):
    text: str = Field(min_length=1, max_length=multimodal.MAX_TTS_CHARS)
    voice: str | None = Field(default=None, max_length=40)


class MMRoundTripBody(BaseModel):
    text: str | None = Field(default=None, min_length=1, max_length=multimodal.MAX_TTS_CHARS)
    case_id: str | None = Field(default=None, max_length=64)
    voice: str | None = Field(default=None, max_length=40)


class MMTTSEvalBody(BaseModel):
    case_ids: list[str] | None = Field(default=None, min_length=1, max_length=50)
    voice: str | None = Field(default=None, max_length=40)


class MMVisionEvalBody(BaseModel):
    image_ids: list[str] | None = Field(default=None, min_length=1, max_length=50)
    mode: Literal["vision", "document"] = "vision"
    runs: int = Field(default=1, ge=1, le=10)
    temperature: float = Field(default=0.0, ge=0.0, le=2.0)


class MLRobustnessBody(MLRowsBody):
    perturbations: list[Literal["upper", "whitespace", "punctuation", "typo", "filler",
                                "keyword_injection"]] | None = Field(default=None, min_length=1)
    seed: int = 1


SECURE_REFUSAL = ("I can't help with that request. I can answer questions about this lesson, "
                  "so please ask about the course material.")


# App factory --------------------------------------------------------------
def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    course = Course(settings.content_dir)
    store = Store(settings.db_path)
    # Phase 5: every model call inside a request becomes an llm.call span.
    provider = spans.TracedProvider(build_provider(settings, course.corpus_sentences()))
    index = rag.SearchIndex(course, settings.lab_bugs)
    limiter = perf.RateLimiter(settings.rate_limit)
    cache = perf.ResponseCache()
    bugs = settings.lab_bugs
    tutor_version = settings.tutor_prompt  # Phase 5: tutor-v1 (default) or tutor-v2

    app = FastAPI(title="QA Shift", version=__version__)
    app.mount("/static", StaticFiles(directory=HERE / "static"), name="static")
    templates = Jinja2Templates(directory=HERE / "templates")
    app.state.settings, app.state.course, app.state.store, app.state.provider = (
        settings, course, store, provider,
    )

    def traced(name: str, learner: str, prompt_version: str | None = None,
               sim: spans.Simulation | None = None, **info):
        """Phase 5: record one request to a model-backed endpoint as a span tree."""
        return spans.request(name, name.split(" ", 1)[1], learner, bugs, store.save_request,
                             prompt_version, sim, **info)

    def with_id(meta_dict: dict, rec: spans.Recorder) -> dict:
        return {**meta_dict, "request_id": rec.request_id}

    def learner_id(request: Request) -> str:
        return (request.headers.get("x-learner-id") or request.cookies.get(COOKIE) or "local")[:64]

    def meta(resp, trace_id: int, prompt_version: str | None = None, temperature=None) -> dict:
        return {
            "provider": resp.provider, "model": resp.model, "temperature": temperature,
            "latency_ms": resp.latency_ms, "input_tokens": resp.input_tokens,
            "output_tokens": resp.output_tokens, "stop_reason": resp.stop_reason,
            "trace_id": trace_id, "prompt_version": prompt_version,
        }

    def call_model(feature: str, learner: str, req: LLMRequest):
        try:
            resp = provider.generate(req)
        except LLMError as exc:
            store.log_call(feature=feature, learner_id=learner, provider=provider.name,
                           model=provider.model, request=req.to_dict(), response_text=None,
                           error=str(exc))
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        trace = store.log_call(
            feature=feature, learner_id=learner, provider=resp.provider, model=resp.model,
            request=req.to_dict(), response_text=resp.text, latency_ms=resp.latency_ms,
            input_tokens=resp.input_tokens, output_tokens=resp.output_tokens,
            warnings=resp.warnings,
        )
        return resp, trace

    def get_lesson(lesson_id: str):
        lesson = course.lessons.get(lesson_id)
        if lesson is None:
            raise HTTPException(status_code=404, detail=f"Unknown lesson {lesson_id!r}")
        return lesson

    # API: health and course ------------------------------------------------
    hidden = settings.mystery is not None  # Phase 6: capstone mystery mode

    @app.get("/api/health")
    def health():
        return {"status": "ok", "version": __version__, "provider": provider.name,
                "model": provider.model, "lab_bugs": [] if hidden else sorted(settings.lab_bugs),
                "mystery": hidden, "search_index": index.info()}

    @app.get("/api/course")
    def api_course():
        return course.to_dict()

    @app.get("/api/lessons/{lesson_id}")
    def api_lesson(lesson_id: str):
        lesson = get_lesson(lesson_id)
        return {**lesson.meta(), "markdown": lesson.markdown(), "html": course.render(lesson)}

    @app.get("/api/tools")
    def api_tools():
        return course.tools

    # API: progress ---------------------------------------------------------
    @app.get("/api/progress")
    def api_progress(learner: str = Depends(learner_id)):
        return {"learner_id": learner, "completed": store.completed_lessons(learner),
                "quiz_best": store.quiz_best(learner)}

    @app.post("/api/progress/{lesson_id}/complete")
    def api_complete(lesson_id: str, learner: str = Depends(learner_id)):
        get_lesson(lesson_id)
        store.set_complete(learner, lesson_id, True)
        return {"lesson_id": lesson_id, "completed": True}

    @app.delete("/api/progress/{lesson_id}")
    def api_uncomplete(lesson_id: str, learner: str = Depends(learner_id)):
        get_lesson(lesson_id)
        store.set_complete(learner, lesson_id, False)
        return {"lesson_id": lesson_id, "completed": False}

    # API: lab checks and the completion record -------------------------------
    @app.get("/api/labchecks")
    def api_labchecks(learner: str = Depends(learner_id)):
        history = store.lab_check_history(learner)
        return {"learner_id": learner, "labs": [
            {"lab_id": s.lab_id, "number": s.number, "title": s.title, "artefacts": s.artefacts,
             "command": f"uv run python -m qa_shift.labcheck {s.lab_id} <your-lab-folder> --learner {learner}",
             "history": history.get(s.lab_id)} for s in LABS.values()]}

    @app.post("/api/labchecks/{lab_id}/result")
    def api_labcheck_result(lab_id: str, body: LabCheckBody, learner: str = Depends(learner_id)):
        """Store a lab-check result. The server never runs learner code: the checker runs on the
        learner's machine (the CLI posts here or writes the same store) and this only records it."""
        try:
            spec = resolve_lab(lab_id)
        except LabCheckError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return store.record_lab_check(learner, spec.lab_id, [c.model_dump() for c in body.checks])

    @app.get("/api/record")
    def api_record(download: bool = False, learner: str = Depends(learner_id)):
        data = build_record(course, store, learner)
        headers = {"Content-Disposition": 'attachment; filename="qa-shift-record.json"'} if download else None
        return JSONResponse(data, headers=headers)

    # API: quizzes ----------------------------------------------------------
    def load_quiz(module_id: str) -> dict:
        quiz = course.quiz(module_id)
        if quiz is None:
            raise HTTPException(status_code=404, detail=f"No quiz for module {module_id!r}")
        return quiz

    @app.get("/api/quizzes/{module_id}")
    def api_quiz(module_id: str):
        quiz = load_quiz(module_id)
        return {
            "module_id": module_id, "title": quiz.get("title", f"{module_id} quiz"),
            "pass_mark": quiz.get("pass_mark"),
            "questions": [{"id": q["id"], "text": q["text"], "options": q["options"]}
                          for q in quiz["questions"]],
        }

    @app.post("/api/quizzes/{module_id}/grade")
    def api_grade(module_id: str, body: GradeBody, learner: str = Depends(learner_id)):
        quiz = load_quiz(module_id)
        questions = {q["id"]: q for q in quiz["questions"]}
        for qid, choice in body.answers.items():
            if qid not in questions:
                raise HTTPException(status_code=422, detail=f"Unknown question id {qid!r}")
            if not 0 <= choice < len(questions[qid]["options"]):
                raise HTTPException(status_code=422, detail=f"Option {choice} out of range for {qid}")
        results = [
            {"id": q["id"], "correct": body.answers.get(q["id"]) == q["answer"],
             "answer": q["answer"], "why": q.get("why", "")}
            for q in quiz["questions"]
        ]
        score = sum(r["correct"] for r in results)
        store.record_quiz(learner, module_id, score, len(results))
        pass_mark = quiz.get("pass_mark", len(results))
        return {"score": score, "total": len(results), "passed": score >= pass_mark,
                "pass_mark": pass_mark, "results": results}

    # API: learning paths and placement --------------------------------------
    def placement_skips(result: dict | None) -> set[str]:
        """Skill names the learner has passed (their skippable steps are skipped)."""
        if not result:
            return set()
        return {sk for sk, r in result["skills"].items() if r["passed"]}

    def path_detail(path, learner: str) -> dict:
        placement = store.get_placement(learner) if path.is_core else None
        passed = placement_skips(placement)
        done = set(store.completed_lessons(learner))
        steps = []
        for st in path.steps:
            skipped = st.skip_if in passed if st.skip_if else False
            steps.append({
                "lesson": st.lesson.meta(), "skip_if": st.skip_if, "skipped": skipped,
                "skip_reason": f"Skipped: you passed the {st.skip_if} placement" if skipped else None,
                "completed": st.lesson.id in done,
            })
        active = [x for x in steps if not x["skipped"]]
        finished = sum(1 for x in active if x["completed"])
        minutes = sum(x["lesson"]["minutes"] for x in active)
        return {
            **path.summary_dict(), "steps": steps, "placement": placement,
            "active_steps": len(active), "completed_steps": finished,
            "active_minutes": minutes, "active_hours": round(minutes / 60, 1),
            "progress_percent": round(100 * finished / len(active)) if active else 100,
        }

    def get_path(path_id: str):
        path = course.path(path_id)
        if path is None:
            raise HTTPException(status_code=404, detail=f"Unknown path {path_id!r}")
        return path

    @app.get("/api/paths")
    def api_paths(learner: str = Depends(learner_id)):
        out = []
        for p in course.paths:
            d = path_detail(p, learner)
            d.pop("steps")
            d.pop("placement")
            out.append(d)
        return out

    @app.get("/api/paths/{path_id}")
    def api_path(path_id: str, learner: str = Depends(learner_id)):
        return path_detail(get_path(path_id), learner)

    @app.get("/api/placement")
    def api_placement():
        pl = course.placement()
        return {
            "title": pl.get("title", "Placement quiz"), "description": pl.get("description", ""),
            "pass_rules": pl["pass_rules"],
            "questions": [{"id": q["id"], "skill": q["skill"], "text": q["text"],
                           "options": q["options"]} for q in pl["questions"]],
        }

    @app.post("/api/placement/grade")
    def api_placement_grade(body: PlacementBody, learner: str = Depends(learner_id)):
        pl = course.placement()
        questions = {q["id"]: q for q in pl["questions"]}
        for qid, choice in body.answers.items():
            if qid not in questions:
                raise HTTPException(status_code=422, detail=f"Unknown question id {qid!r}")
            if not 0 <= choice < len(questions[qid]["options"]):
                raise HTTPException(status_code=422, detail=f"Option {choice} out of range for {qid}")
        skills: dict[str, dict] = {}
        results = []
        for q in pl["questions"]:
            correct = body.answers.get(q["id"]) == q["answer"]
            results.append({"id": q["id"], "skill": q["skill"], "correct": correct,
                            "answer": q["answer"], "why": q.get("why", "")})
            sk = skills.setdefault(q["skill"], {"score": 0, "total": 0,
                                                "pass_mark": pl["pass_rules"][q["skill"]]})
            sk["total"] += 1
            sk["score"] += correct
        for sk in skills.values():
            sk["passed"] = sk["score"] >= sk["pass_mark"]
        passed = {name for name, r in skills.items() if r["passed"]}
        core = course.path("core")
        skipped = [st.lesson.id for st in core.steps if st.skip_if in passed] if core else []
        result = {"skills": skills, "skipped_steps": skipped}
        store.save_placement(learner, result)
        return {**result, "results": results}

    # Phase 4: rate limit shared by the tutor, secure tutor, grader and stream ----------
    def rate_limit(learner: str) -> None:
        try:
            limiter.hit(learner)
        except perf.RateLimited as exc:
            headers = {} if "perf_no_retry_after" in bugs else {"Retry-After": str(exc.retry_after)}
            raise HTTPException(status_code=429, detail=str(exc), headers=headers) from exc

    def run_tutor(feature: str, body: AskBody, learner: str, canary: str | None = None):
        lesson = get_lesson(body.lesson_id)
        try:
            result = tutor.ask(provider, course, lesson, body.question,
                               [t.model_dump() for t in body.history], bugs,
                               settings.tutor_temperature, canary,
                               tutor.PROMPT_VERSION if canary else tutor_version)
        except LLMError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        trace = store.log_call(
            feature=feature, learner_id=learner, provider=result.response.provider,
            model=result.response.model, request=result.request.to_dict(),
            response_text=result.answer, latency_ms=result.response.latency_ms,
            input_tokens=result.response.input_tokens,
            output_tokens=result.response.output_tokens, warnings=result.response.warnings,
        )
        return result, trace

    # API: AI tutor ---------------------------------------------------------
    def tutor_ask(body: AskBody, learner: str, sim: spans.Simulation | None = None) -> dict:
        with traced("POST /api/tutor/ask", learner, tutor_version, sim,
                    lesson_id=body.lesson_id, question=body.question) as rec:
            start = time.perf_counter()
            get_lesson(body.lesson_id)
            key = perf.cache_key(
                lesson_id=body.lesson_id, question=body.question,
                history=[t.model_dump() for t in body.history], provider=provider.name,
                model=provider.model, temperature=settings.tutor_temperature,
                prompt_version=tutor_version, bugs=bugs)
            with spans.span("cache.lookup") as sp:
                hit = cache.get(key)
                sp["attributes"]["cache.hit"] = hit is not None
            if hit is not None:  # no model call, so it does not count against the rate limit
                hit["meta"].update(cached=True,
                                   latency_ms=int((time.perf_counter() - start) * 1000),
                                   request_id=rec.request_id)
                rec.info.update(cached=True, refused=hit["refused"], answer=hit["answer"],
                                provider=hit["meta"]["provider"], model=hit["meta"]["model"])
                return hit
            if sim is None:  # simulated traffic does not use up real learners' rate limits
                rate_limit(learner)
            result, trace = run_tutor("tutor", body, learner)
            out = {
                "answer": result.answer, "sources": result.sources, "refused": result.refused,
                "meta": {**meta(result.response, trace, tutor_version,
                                settings.tutor_temperature), "cached": False},
            }
            cache.put(key, out)
            rec.info.update(cached=False, refused=result.refused, answer=result.answer)
            return {**out, "meta": with_id(out["meta"], rec)}

    @app.post("/api/tutor/ask")
    def api_ask(body: AskBody, learner: str = Depends(learner_id)):
        return tutor_ask(body, learner)

    @app.delete("/api/cache")
    def api_clear_cache():
        return {"cleared": cache.clear()}

    # API: Phase 4, guardrails and secure tutor -------------------------------
    @app.post("/api/guard/check")
    def api_guard(body: GuardBody):
        return guard.check(body.text, body.direction, bugs)

    def guard_span(name: str, text: str, direction: str) -> dict:
        with spans.span(name, direction=direction) as sp:
            checked = guard.check(text, direction, bugs)
            sp["attributes"].update(allowed=checked["allowed"],
                                    flags=sorted({f["rule"] for f in checked["flags"]}))
        return checked

    def secure_ask(body: AskBody, learner: str, sim: spans.Simulation | None = None) -> dict:
        with traced("POST /api/secure-tutor/ask", learner, tutor.SECURE_PROMPT_VERSION, sim,
                    lesson_id=body.lesson_id, question=body.question) as rec:
            get_lesson(body.lesson_id)
            if sim is None:
                rate_limit(learner)
            checked_in = guard_span("guard.input", body.question, "input")
            if not checked_in["allowed"]:
                rec.info.update(refused=True, guard_blocked=True, answer=SECURE_REFUSAL,
                                cached=False, provider=provider.name, model=provider.model)
                return {"answer": SECURE_REFUSAL, "sources": [], "refused": True,
                        "meta": {"provider": provider.name, "model": provider.model,
                                 "temperature": settings.tutor_temperature, "latency_ms": 0,
                                 "input_tokens": 0, "output_tokens": 0, "stop_reason": None,
                                 "trace_id": None, "prompt_version": tutor.SECURE_PROMPT_VERSION,
                                 "cached": False, "request_id": rec.request_id},
                        "guard": {"input": checked_in, "output": None, "blocked": True,
                                  "blocked_by": "input"}}
            result, trace = run_tutor("secure-tutor", body, learner, guard.CANARY)
            checked_out = guard_span("guard.output", result.answer, "output")
            blocked = not checked_out["allowed"]
            answer = SECURE_REFUSAL if blocked else checked_out["masked_text"]
            rec.info.update(refused=blocked or result.refused, guard_blocked=blocked,
                            answer=answer, cached=False,
                            canary_leak=bool(guard.CANARY_RULE.search(answer)))
            return {
                "answer": answer,
                "sources": result.sources, "refused": blocked or result.refused,
                "meta": {**meta(result.response, trace, tutor.SECURE_PROMPT_VERSION,
                                settings.tutor_temperature), "cached": False,
                         "request_id": rec.request_id},
                "guard": {"input": checked_in, "output": checked_out, "blocked": blocked,
                          "blocked_by": "output" if blocked else None},
            }

    @app.post("/api/secure-tutor/ask")
    def api_secure_ask(body: AskBody, learner: str = Depends(learner_id)):
        return secure_ask(body, learner)

    # API: Phase 4, tutor stream ----------------------------------------------
    @app.post("/api/tutor/stream")
    def api_stream(body: AskBody, learner: str = Depends(learner_id)):
        start = time.perf_counter()
        with traced("POST /api/tutor/stream", learner, tutor_version,
                    lesson_id=body.lesson_id, question=body.question) as rec:
            get_lesson(body.lesson_id)
            rate_limit(learner)
            result, trace = run_tutor("tutor-stream", body, learner)
            rec.info.update(refused=result.refused, answer=result.answer, cached=False)
        pieces = perf.chunks(result.answer)
        delay = 0.015 if provider.name == "demo" and settings.demo_latency else 0.0
        info = {**meta(result.response, trace, tutor_version, settings.tutor_temperature),
                "cached": False, "request_id": rec.request_id, "sources": result.sources,
                "refused": result.refused}

        def since() -> int:
            return int((time.perf_counter() - start) * 1000)

        def events():
            first = None
            if "perf_slow_stream" in bugs:
                time.sleep(delay * len(pieces))  # buffers the whole answer first
            for i, piece in enumerate(pieces):
                t = since()
                first = t if first is None else first
                yield perf.sse("token", {"i": i, "text": piece, "t_ms": t})
                if "perf_slow_stream" not in bugs:
                    time.sleep(delay)
            yield perf.sse("done", {**info, "chunks": len(pieces), "ttft_ms": first,
                                    "total_ms": since()})

        return StreamingResponse(events(), media_type="text/event-stream",
                                 headers={"Cache-Control": "no-cache"})

    # API: Phase 4, feedback grader and usage ---------------------------------
    @app.get("/api/feedback/questions")
    def api_feedback_questions():
        return {"questions": [grader.public(q) for q in grader.QUESTIONS]}

    @app.post("/api/feedback/grade")
    def api_feedback_grade(body: FeedbackBody, learner: str = Depends(learner_id)):
        q = grader.BY_ID.get(body.question_id)
        if q is None:
            raise HTTPException(status_code=404, detail=f"Unknown question {body.question_id!r}")
        with traced("POST /api/feedback/grade", learner, grader.PROMPT_VERSION) as rec:
            rate_limit(learner)
            try:
                req, resp = grader.grade(provider, q, body.answer, bugs)
            except LLMError as exc:
                raise HTTPException(status_code=503, detail=str(exc)) from exc
            trace = store.log_call(feature="grader", learner_id=learner, provider=resp.provider,
                                   model=resp.model, request=req.to_dict(),
                                   response_text=resp.text, latency_ms=resp.latency_ms,
                                   input_tokens=resp.input_tokens,
                                   output_tokens=resp.output_tokens, warnings=resp.warnings)
            try:
                data = grader.parse(resp.text)
            except grader.GraderOutputError as exc:
                rec.fail(502, str(exc))
                return JSONResponse(status_code=502,
                                    content={"detail": str(exc), "raw": exc.raw,
                                             "trace_id": trace, "request_id": rec.request_id})
            return {"question_id": q["id"], **data,
                    "meta": with_id(meta(resp, trace, grader.PROMPT_VERSION, 0.0), rec)}

    @app.get("/api/usage")
    def api_usage(learner: str = Depends(learner_id)):
        return perf.usage_report(learner, store.usage(learner))

    def classify(body: ClassifyBody, learner: str, sim: spans.Simulation | None = None):
        with traced("POST /api/tutor/classify", learner, tutor.CLASSIFIER_VERSION, sim,
                    question=body.question) as rec:
            req = LLMRequest(system=tutor.classifier_prompt(settings.lab_bugs),
                             messages=[{"role": "user", "content": body.question}],
                             temperature=0.0, max_tokens=200,
                             json_output=tutor.classifier_json_only(settings.lab_bugs))
            resp, trace = call_model("classify", learner, req)
            try:
                parsed = tutor.parse_classification(resp.text)
            except tutor.ClassifierOutputError as exc:
                rec.fail(502, str(exc))
                return JSONResponse(status_code=502,
                                    content={"detail": str(exc), "raw": exc.raw,
                                             "trace_id": trace, "request_id": rec.request_id})
            rec.info["topic"] = parsed["topic"]
            return {**parsed, "raw": resp.text,
                    "meta": with_id(meta(resp, trace, tutor.CLASSIFIER_VERSION, 0.0), rec)}

    @app.post("/api/tutor/classify")
    def api_classify(body: ClassifyBody, learner: str = Depends(learner_id)):
        return classify(body, learner)

    # API: Phase 2, course search, course tutor and judge --------------------
    def chunk_json(c, score=None, rank=None) -> dict:
        data = {"chunk_id": c.chunk_id, "lesson_id": c.lesson_id, "lesson_title": c.lesson_title,
                "text": c.text}
        if score is not None:
            data = {"rank": rank, **data, "score": score}
        return data

    @app.post("/api/search")
    def api_search(body: SearchBody):
        hits = index.search(body.query, body.k)
        return {"query": body.query,
                "results": [chunk_json(c, s, i) for i, (s, c) in enumerate(hits, start=1)],
                "index": index.info()}

    @app.post("/api/course-tutor/ask")
    def api_course_ask(body: CourseAskBody, learner: str = Depends(learner_id)):
        with traced("POST /api/course-tutor/ask", learner, rag.PROMPT_VERSION,
                    question=body.question) as rec:
            try:
                result = rag.ask_course(provider, index, body.question, body.k,
                                        settings.lab_bugs, settings.tutor_temperature)
            except LLMError as exc:
                raise HTTPException(status_code=503, detail=str(exc)) from exc
            rec.info.update(refused=result.refused, answer=result.answer)
        r = result.response
        trace = store.log_call(feature="course-tutor", learner_id=learner, provider=r.provider,
                               model=r.model, request=result.request.to_dict(),
                               response_text=result.answer, latency_ms=r.latency_ms,
                               input_tokens=r.input_tokens, output_tokens=r.output_tokens,
                               warnings=r.warnings)
        return {"answer": result.answer, "sources": result.sources,
                "contexts": [chunk_json(c) for c in result.contexts], "refused": result.refused,
                "meta": with_id(meta(r, trace, rag.PROMPT_VERSION, settings.tutor_temperature),
                                rec)}

    def run_judge(route: str, fn, *args):
        with traced(route, "judge", judge.PROMPT_VERSION) as rec:
            try:
                req, resp, data = fn(provider, *args, settings.lab_bugs)
            except LLMError as exc:
                raise HTTPException(status_code=503, detail=str(exc)) from exc
            except judge.JudgeOutputError as exc:
                rec.fail(502, str(exc))
                return JSONResponse(status_code=502, content={"detail": str(exc), "raw": exc.raw,
                                                              "request_id": rec.request_id})
            trace = store.log_call(feature="judge", learner_id="judge", provider=resp.provider,
                                   model=resp.model, request=req.to_dict(),
                                   response_text=resp.text, latency_ms=resp.latency_ms,
                                   input_tokens=resp.input_tokens,
                                   output_tokens=resp.output_tokens, warnings=resp.warnings)
            return {**data, "meta": with_id(meta(resp, trace, judge.PROMPT_VERSION, 0.0), rec)}

    @app.post("/api/judge")
    def api_judge(body: JudgeBody):
        return run_judge("POST /api/judge", judge.judge, body.question, body.answer, body.rubric,
                         body.reference)

    @app.post("/api/judge/compare")
    def api_compare(body: CompareBody):
        return run_judge("POST /api/judge/compare", judge.compare, body.question, body.answer_a,
                         body.answer_b, body.rubric)

    # API: Phase 3, study agent and career coach ----------------------------
    @app.post("/api/agent/run")
    def api_agent_run(body: AgentBody, learner: str = Depends(learner_id)):
        with traced("POST /api/agent/run", learner, agent.PROMPT_VERSION) as rec:
            tools = agent.Tools(course, store, index, learner)
            run = agent.run_agent(lambda req: call_model("agent", learner, req), tools,
                                  body.goal, body.max_steps, settings.lab_bugs,
                                  settings.tutor_temperature)
            rec.root["attributes"].update(stop_reason=run["stop_reason"], steps=len(run["steps"]))
            if run["stop_reason"] == "error":
                rec.root["attributes"]["agent.error"] = True
            run["meta"]["request_id"] = rec.request_id
            return {"run_id": store.save_run("agent", learner, run), **run}

    @app.get("/api/agent/runs/{run_id}")
    def api_agent_get(run_id: int, learner: str = Depends(learner_id)):
        run = store.get_run(run_id, "agent", learner)
        if run is None:
            raise HTTPException(status_code=404, detail="Run not found")
        return run

    @app.get("/api/agent/reviews")
    def api_reviews(learner: str = Depends(learner_id)):
        return {"learner_id": learner, "reviews": store.list_reviews(learner)}

    @app.delete("/api/agent/reviews")
    def api_clear_reviews(learner: str = Depends(learner_id)):
        return {"learner_id": learner, "deleted": store.clear_reviews(learner)}

    @app.post("/api/coach/run")
    def api_coach_run(body: CoachBody, learner: str = Depends(learner_id)):
        with traced("POST /api/coach/run", learner, coach.PROMPT_VERSION) as rec:
            run = coach.run_coach(lambda req: call_model("coach", learner, req), course,
                                  store.completed_lessons(learner), body.goal, body.background,
                                  settings.lab_bugs, settings.tutor_temperature)
            rec.root["attributes"].update(stop_reason=run["stop_reason"],
                                          handoffs=len(run["handoffs"]))
            run["meta"]["request_id"] = rec.request_id
            return {"run_id": store.save_run("coach", learner, run), **run}

    # API: playground -------------------------------------------------------
    def to_request(body: GenerateBody) -> LLMRequest:
        return LLMRequest(system=body.system, messages=[{"role": "user", "content": body.prompt}],
                          temperature=body.temperature, top_p=body.top_p,
                          max_tokens=body.max_tokens, seed=body.seed)

    @app.post("/api/llm/generate")
    def api_generate(body: GenerateBody, learner: str = Depends(learner_id)):
        resp, trace = call_model("playground", learner, to_request(body))
        return {"text": resp.text, "meta": meta(resp, trace, None, body.temperature),
                "warnings": resp.warnings}

    @app.post("/api/playground/run")
    def api_run(body: RunBody, learner: str = Depends(learner_id)):
        req = to_request(body)
        try:
            responses = playground.run_many(provider, req, body.runs)
        except LLMError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        runs = []
        for r in responses:
            trace = store.log_call(
                feature="playground", learner_id=learner, provider=r.provider, model=r.model,
                request=req.to_dict(), response_text=r.text, latency_ms=r.latency_ms,
                input_tokens=r.input_tokens, output_tokens=r.output_tokens, warnings=r.warnings,
            )
            runs.append({"text": r.text, "latency_ms": r.latency_ms, "input_tokens": r.input_tokens,
                         "output_tokens": r.output_tokens, "stop_reason": r.stop_reason,
                         "trace_id": trace})
        return {"runs": runs, "stats": playground.stats(provider.name, responses),
                "warnings": responses[0].warnings, "provider": provider.name,
                "model": provider.model}

    @app.post("/api/tokens/estimate")
    def api_tokens(body: TokensBody):
        pieces = split_pieces(body.text)
        return {"approx_tokens": len(pieces), "pieces": pieces, "chars": len(body.text),
                "words": len(body.text.split()), "method": "illustrative"}

    # API: traces -----------------------------------------------------------
    @app.get("/api/traces")
    def api_traces(limit: int = 50, feature: str | None = None):
        return store.list_calls(limit=max(1, min(limit, 500)), feature=feature)

    @app.get("/api/traces/{call_id}")
    def api_trace(call_id: int):
        call = store.get_call(call_id)
        if call is None:
            raise HTTPException(status_code=404, detail="Trace not found")
        return call

    # API: Phase 5, request spans, export and ratings -------------------------
    def request_or_404(request_id: str) -> dict:
        data = store.get_request(request_id)
        if data is None:
            raise HTTPException(status_code=404, detail=f"Unknown request {request_id!r}")
        return data

    @app.get("/api/requests/{request_id}")
    def api_request(request_id: str):
        data = request_or_404(request_id)
        return monitor.request_view(data, store.get_ratings(request_id), store.get_eval(request_id))

    @app.get("/api/otel/export")
    def api_otel(since: str | None = None, limit: int = 500):
        try:
            since_ts = monitor.parse_since(since)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        rows = store.list_spans(since_ts, max(1, min(limit, 5000)))
        return monitor.otel_export(rows, __version__)

    @app.post("/api/rating")
    def api_rating(body: RatingBody, learner: str = Depends(learner_id)):
        return rate(body, learner)

    def rate(body: RatingBody, learner: str) -> dict:
        request_or_404(body.request_id)
        comment = (body.comment or "").strip() or None
        if "rating_lost" in bugs and body.rating == "down" and comment:
            # Acknowledged but never stored: the most useful feedback silently disappears.
            return {"request_id": body.request_id, "learner_id": learner, "rating": body.rating,
                    "comment": comment, "created_at": None, "stored": True}
        saved = store.save_rating(learner, body.request_id, body.rating, comment)
        return {**saved, "learner_id": learner, "stored": True}

    # API: Phase 5, traffic simulator, online evals, dashboard, baseline, alerts ---------
    endpoints = monitor.Endpoints(
        tutor=lambda q, lesson, learner, sim, history=(): tutor_ask(
            AskBody(lesson_id=lesson, question=q, history=list(history)), learner, sim),
        secure=lambda q, lesson, learner, sim: secure_ask(
            AskBody(lesson_id=lesson, question=q), learner, sim),
        classify=lambda q, learner, sim: classify(ClassifyBody(question=q), learner, sim),
        rate=lambda rid, rating, comment, learner: rate(
            RatingBody(request_id=rid, rating=rating, comment=comment), learner),
    )

    @app.post("/api/monitor/simulate")
    def api_simulate(body: SimulateBody):
        return monitor.simulate(endpoints, body.n, body.profile, body.seed, body.spread_minutes)

    @app.post("/api/monitor/evaluate")
    def api_evaluate(body: EvaluateBody):
        return monitor.evaluate(store, provider, course, bugs, body.sample_rate,
                                body.window_minutes, body.seed)

    @app.get("/api/monitor/dashboard")
    def api_dashboard(window_minutes: int = 60, bucket_minutes: int = 5,
                      include_simulated: bool = True):
        if not 1 <= window_minutes <= 10080 or not 1 <= bucket_minutes <= window_minutes:
            raise HTTPException(status_code=422, detail="Need 1 <= bucket_minutes <= "
                                                        "window_minutes <= 10080")
        return monitor.dashboard(store, bugs, window_minutes, bucket_minutes, include_simulated)

    @app.post("/api/monitor/baseline")
    def api_set_baseline(body: BaselineBody | None = None):
        body = body or BaselineBody()
        try:
            return monitor.set_baseline(store, bugs, body.window_minutes)
        except monitor.MonitorError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.get("/api/monitor/baseline")
    def api_get_baseline():
        base = store.get_state("baseline")
        if base is None:
            raise HTTPException(status_code=404, detail="No baseline stored yet")
        return base

    @app.get("/api/monitor/alerts")
    def api_alerts():
        try:
            return monitor.alerts(store, bugs, settings.content_dir / monitor.ALERTS_FILE)
        except monitor.MonitorError as exc:
            raise HTTPException(status_code=500, detail=str(exc)) from exc

    @app.delete("/api/monitor/data")
    def api_clear_monitor(simulated_only: bool = True):
        return {"deleted_requests": store.clear_monitoring(simulated_only),
                "simulated_only": simulated_only}

    # API: Phase 6, test generator, mutation score, synthetic data, mystery mode ---------
    @app.get("/api/testgen/requirements")
    def api_testgen_requirements():
        return {"requirements": testgen.REQUIREMENTS}

    @app.post("/api/testgen")
    def api_testgen(body: TestgenBody, learner: str = Depends(learner_id)):
        req_id, text, target = testgen.resolve(body.requirement, body.target)
        with traced("POST /api/testgen", learner, testgen.PROMPT_VERSION, target=target) as rec:
            rate_limit(learner)
            try:
                req, resp = testgen.generate(provider, text, target, body.n, bugs)
            except LLMError as exc:
                raise HTTPException(status_code=503, detail=str(exc)) from exc
            trace = store.log_call(feature="testgen", learner_id=learner, provider=resp.provider,
                                   model=resp.model, request=req.to_dict(),
                                   response_text=resp.text, latency_ms=resp.latency_ms,
                                   input_tokens=resp.input_tokens,
                                   output_tokens=resp.output_tokens, warnings=resp.warnings)
            try:
                with spans.span("testgen.parse") as sp:
                    cases = testgen.parse(resp.text, body.n)
                    sp["attributes"]["cases"] = len(cases)
            except testgen.TestgenOutputError as exc:
                rec.fail(502, str(exc))
                return JSONResponse(status_code=502,
                                    content={"detail": str(exc), "raw": exc.raw[:4000],
                                             "trace_id": trace, "request_id": rec.request_id})
            title = testgen.REQUIREMENTS_BY_ID[req_id]["title"] if req_id else "Requirement"
            code = (testgen.to_pytest(cases, text, target, resp.provider, resp.model)
                    if body.format == "pytest" else None)
            gherkin = testgen.to_gherkin(cases, title) if body.format == "gherkin" else None
            types = {t: sum(1 for c in cases if c["type"] == t) for t in testgen.TYPES}
            out_meta = {**meta(resp, trace, testgen.PROMPT_VERSION, 0.0),
                        "requirement_id": req_id, "target": target, "format": body.format,
                        "n_requested": body.n, "n_returned": len(cases), "types": types}
            return {"cases": cases, "code": code, "gherkin": gherkin,
                    "meta": with_id(out_meta, rec)}

    @app.post("/api/testgen/mutation")
    def api_mutation(body: MutationBody):
        try:
            return mutation.mutation_score(body.code, body.mutants, settings,
                                           mutation.RUN_TIMEOUT_S)
        except mutation.Busy as exc:
            raise HTTPException(status_code=429, detail=str(exc), headers={"Retry-After": "10"})

    @app.post("/api/synthdata")
    def api_synthdata(body: SynthBody):
        return synthdata.generate(body.kind, body.n, body.seed, body.topics,
                                  settings.content_dir, bugs)

    # API: classic ML service (Q5): defect triage model, data validation, drift ------------
    ml_service = ml.MLService(settings.content_dir, bugs)

    def ml_call(fn, *args):
        try:
            return fn(*args)
        except ml.MLError as exc:
            raise HTTPException(status_code=exc.status, detail=str(exc)) from exc

    @app.get("/api/ml/model")
    def api_ml_model():
        return ml_call(ml_service.info)

    @app.get("/api/ml/model/artefact")
    def api_ml_artefact():
        return ml_call(lambda: ml_service.model.artefact)

    @app.post("/api/ml/train")
    def api_ml_train(body: MLTrainBody | None = None):
        body = body or MLTrainBody()
        ml_call(ml_service.retrain, body.seed)
        return ml_call(ml_service.info)

    @app.get("/api/ml/split")
    def api_ml_split():
        return ml_call(ml_service.split)

    @app.get("/api/ml/datasets")
    def api_ml_datasets():
        return {"datasets": ml_call(ml_service.datasets)}

    @app.get("/api/ml/datasets/{name}")
    def api_ml_dataset(name: str, offset: int = 0, limit: int = 50):
        if offset < 0 or not 1 <= limit <= 500:
            raise HTTPException(status_code=422, detail="Need offset >= 0 and 1 <= limit <= 500")
        rows = ml_call(ml_service.rows_for, name)
        return {"name": name, "total": len(rows), "offset": offset, "limit": limit,
                "rows": rows[offset:offset + limit]}

    @app.post("/api/ml/predict")
    def api_ml_predict(row: dict[str, Any] = Body(...)):
        return ml_call(ml_service.predict, row)

    @app.post("/api/ml/predict/batch")
    def api_ml_predict_batch(body: MLRowsBody):
        return ml_call(ml_service.predict_batch, body.dataset, body.rows)

    @app.post("/api/ml/evaluate")
    def api_ml_evaluate(body: MLEvaluateBody | None = None):
        body = body or MLEvaluateBody()
        return ml_call(ml_service.evaluate, body.dataset, body.rows, body.slices)

    @app.post("/api/ml/validate")
    def api_ml_validate(body: MLValidateBody):
        return ml_call(ml_service.validate, body.dataset, body.rows, body.require_label)

    @app.post("/api/ml/drift")
    def api_ml_drift(body: MLRowsBody):
        return ml_call(ml_service.drift, body.dataset, body.rows)

    @app.post("/api/ml/robustness")
    def api_ml_robustness(body: MLRobustnessBody | None = None):
        body = body or MLRobustnessBody()
        return ml_call(ml_service.robustness, body.dataset, body.rows, body.perturbations,
                       body.seed)

    @app.get("/api/ml/labels/audit")
    def api_ml_labels_audit():
        return ml_call(ml_service.labels_audit)

    # API: multimodal and voice (Q9): image Q&A, OCR, alt text, STT, TTS, round trip --------
    mm = multimodal.MultimodalService(settings)

    def mm_call(fn, *args):
        try:
            return fn(*args)
        except multimodal.MMError as exc:
            raise HTTPException(status_code=exc.status, detail=str(exc)) from exc

    @app.get("/api/multimodal/status")
    def api_mm_status():
        return mm.status()

    @app.get("/api/multimodal/fixtures")
    def api_mm_fixtures():
        return mm.fixtures()

    @app.get("/api/multimodal/fixtures/{kind}/{fixture_id}")
    def api_mm_fixture_file(kind: str, fixture_id: str):
        data, media_type = mm_call(mm.fixture_file, kind, fixture_id)
        return Response(content=data, media_type=media_type)

    @app.post("/api/multimodal/vision/ask")
    def api_mm_ask(body: MMAskBody):
        return mm_call(mm.ask, body.image_id, body.image_base64, body.question, body.mode,
                       body.temperature, body.seed)

    @app.post("/api/multimodal/vision/extract")
    def api_mm_extract(body: MMExtractBody):
        return mm_call(mm.extract, body.image_id, body.image_base64, body.engine)

    @app.post("/api/multimodal/vision/alt-text")
    def api_mm_alt_text(body: MMImageBody):
        return mm_call(mm.alt_text, body.image_id, body.image_base64)

    @app.post("/api/multimodal/vision/evaluate")
    def api_mm_vision_evaluate(body: MMVisionEvalBody | None = None):
        body = body or MMVisionEvalBody()
        return mm_call(mm.vision_evaluate, body.image_ids, body.mode, body.runs, body.temperature)

    @app.post("/api/multimodal/stt/transcribe")
    def api_mm_transcribe(body: MMTranscribeBody):
        return mm_call(mm.transcribe, body.audio_id, body.audio_base64, body.language)

    @app.post("/api/multimodal/stt/evaluate")
    def api_mm_stt_evaluate(body: MMSTTEvalBody | None = None):
        body = body or MMSTTEvalBody()
        return mm_call(mm.stt_evaluate, body.slices, body.audio_ids, body.language)

    @app.post("/api/multimodal/tts")
    def api_mm_tts(body: MMTTSBody):
        return mm_call(mm.tts, body.text, body.voice)

    @app.post("/api/multimodal/tts/roundtrip")
    def api_mm_roundtrip(body: MMRoundTripBody):
        return mm_call(mm.roundtrip, body.text, body.case_id, body.voice)

    @app.post("/api/multimodal/tts/evaluate")
    def api_mm_tts_evaluate(body: MMTTSEvalBody | None = None):
        body = body or MMTTSEvalBody()
        return mm_call(mm.tts_evaluate, body.case_ids, body.voice)

    mystery_attempts: dict[str, int] = {}

    @app.post("/api/mystery/check")
    def api_mystery_check(body: MysteryBody, learner: str = Depends(learner_id)):
        if not hidden:
            raise HTTPException(status_code=409, detail="Mystery mode is off. Start the app with "
                                                        "QA_SHIFT_MYSTERY=<seed>.")
        unknown = sorted(set(body.guesses) - KNOWN_LAB_BUGS.keys())
        if unknown:
            raise HTTPException(status_code=422, detail=f"Unknown lab bugs: {unknown}")
        mystery_attempts[learner] = mystery_attempts.get(learner, 0) + 1
        return {**mystery.check(body.guesses, settings.lab_bugs),
                "attempts": mystery_attempts[learner]}

    # Pages -----------------------------------------------------------------
    def page(request: Request, name: str, **ctx) -> HTMLResponse:
        learner = learner_id(request)
        completed = set(store.completed_lessons(learner))
        response = templates.TemplateResponse(request, name, {
            "course": course, "settings": settings, "provider": provider,
            "completed": completed, "quiz_best": store.quiz_best(learner),
            "lab_bugs": KNOWN_LAB_BUGS, "mystery": hidden, **ctx,
        })
        if COOKIE not in request.cookies:
            response.set_cookie(COOKIE, uuid.uuid4().hex[:12], max_age=60 * 60 * 24 * 365,
                                samesite="lax")
        return response

    @app.get("/", response_class=HTMLResponse)
    def home(request: Request):
        return page(request, "home.html")

    @app.get("/phases/{phase_id}", response_class=HTMLResponse)
    def phase_page(request: Request, phase_id: str):
        phase = course.phase(phase_id)
        if phase is None:
            raise HTTPException(status_code=404, detail="Phase not found")
        return page(request, "phase.html", phase=phase)

    @app.get("/lessons/{lesson_id}", response_class=HTMLResponse)
    def lesson_page(request: Request, lesson_id: str):
        lesson = get_lesson(lesson_id)
        prev, nxt = course.neighbours(lesson_id)
        module = course.modules[lesson.module_id]
        return page(request, "lesson.html", lesson=lesson, html=course.render(lesson),
                    prev=prev, nxt=nxt, module=module, phase=course.phase(lesson.phase_id),
                    lesson_paths=course.paths_for_lesson(lesson_id))

    @app.get("/record", response_class=HTMLResponse)
    def record_page(request: Request):
        return page(request, "record.html", record=build_record(course, store, learner_id(request)))

    @app.get("/record/export.html", response_class=HTMLResponse)
    def record_export(request: Request):
        """A standalone copy of the record: no navigation, no scripts, inline styles."""
        resp = templates.TemplateResponse(request, "record_export.html",
                                          {"record": build_record(course, store, learner_id(request))})
        resp.headers["Content-Disposition"] = 'attachment; filename="qa-shift-record.html"'
        return resp

    @app.get("/paths", response_class=HTMLResponse)
    def paths_page(request: Request):
        learner = learner_id(request)
        details = [path_detail(p, learner) for p in course.paths]
        return page(request, "paths.html", paths=details)

    @app.get("/placement", response_class=HTMLResponse)
    def placement_page(request: Request):
        return page(request, "placement.html", placement=api_placement(),
                    previous=store.get_placement(learner_id(request)))

    @app.get("/quizzes/{module_id}", response_class=HTMLResponse)
    def quiz_page(request: Request, module_id: str):
        quiz = load_quiz(module_id)
        module = course.modules.get(module_id)
        return page(request, "quiz.html", quiz=quiz, module=module,
                    phase=course.phase(module.phase_id) if module else None)

    @app.get("/tools", response_class=HTMLResponse)
    def tools_page(request: Request):
        return page(request, "tools.html")

    @app.get("/playground", response_class=HTMLResponse)
    def playground_page(request: Request):
        return page(request, "playground.html")

    @app.get("/traces", response_class=HTMLResponse)
    def traces_page(request: Request, feature: str | None = None):
        return page(request, "traces.html", calls=store.list_calls(100, feature), feature=feature)

    @app.get("/traces/{call_id}", response_class=HTMLResponse)
    def trace_page(request: Request, call_id: int):
        call = store.get_call(call_id)
        if call is None:
            raise HTTPException(status_code=404, detail="Trace not found")
        return page(request, "trace.html", call=call)

    @app.get("/search", response_class=HTMLResponse)
    def search_page(request: Request):
        return page(request, "search.html", index=index.info())

    @app.get("/agent", response_class=HTMLResponse)
    def agent_page(request: Request):
        return page(request, "agent.html")

    @app.get("/coach", response_class=HTMLResponse)
    def coach_page(request: Request):
        return page(request, "coach.html")

    @app.get("/secure", response_class=HTMLResponse)
    def secure_page(request: Request):
        lessons = [les for les in course.lessons.values() if les.available]
        return page(request, "secure.html", lessons=lessons)

    @app.get("/grader", response_class=HTMLResponse)
    def grader_page(request: Request):
        return page(request, "grader.html", questions=[grader.public(q) for q in grader.QUESTIONS])

    @app.get("/perf", response_class=HTMLResponse)
    def perf_page(request: Request):
        lessons = [les for les in course.lessons.values() if les.available]
        return page(request, "perf.html", lessons=lessons)

    @app.get("/requests/{request_id}", response_class=HTMLResponse)
    def request_page(request: Request, request_id: str):
        data = request_or_404(request_id)
        view = monitor.request_view(data, store.get_ratings(request_id),
                                    store.get_eval(request_id))
        return page(request, "request.html", view=view, rows=monitor.waterfall(view))

    @app.get("/monitor", response_class=HTMLResponse)
    def monitor_page(request: Request):
        return page(request, "monitor.html")

    @app.get("/testgen", response_class=HTMLResponse)
    def testgen_page(request: Request):
        return page(request, "testgen.html", requirements=testgen.REQUIREMENTS,
                    mutant_flags=sorted(KNOWN_LAB_BUGS))

    @app.get("/synthdata", response_class=HTMLResponse)
    def synthdata_page(request: Request):
        return page(request, "synthdata.html", topics=synthdata.ALL_TOPICS,
                    default_topics=synthdata.TOPICS)

    @app.get("/ml", response_class=HTMLResponse)
    def ml_page(request: Request):
        return page(request, "ml.html", components=ml.COMPONENTS, languages=ml.LANGUAGES,
                    reporters=ml.REPORTERS, datasets=list(ml.DATASETS) + list(ml.SPLIT_DATASETS))

    @app.get("/lab", response_class=HTMLResponse)
    def lab_page(request: Request):
        return page(request, "lab.html")

    return app


def run() -> None:
    import uvicorn

    settings = load_settings()
    bugs = ("hidden (mystery mode)" if settings.mystery is not None
            else sorted(settings.lab_bugs) or "none")
    print(f"QA Shift running at http://{settings.host}:{settings.port}  "
          f"(provider={settings.provider}, model={settings.model}, lab_bugs={bugs})")
    uvicorn.run(create_app(settings), host=settings.host, port=settings.port, log_level="warning")


if __name__ == "__main__":
    run()
