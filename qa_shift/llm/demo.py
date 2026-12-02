"""An offline demo model.

It is not a neural network. It builds answers by picking sentences from the lesson
(or the whole course) that share words with the question, and it imitates the
behaviour that matters for testing:

- temperature 0 always returns the same answer; higher temperature varies more
- top_p narrows the pool of candidate sentences
- seed makes a random run repeatable
- max_tokens cuts the answer off mid-way
- it follows the rules written in the system prompt (scope, quiz answers, length,
  JSON format), so removing a rule from the prompt changes its behaviour

That last point is what makes the lab-mode bugs visible: each bug edits the prompt
or the context, exactly as a real regression would.
"""

from __future__ import annotations

import difflib
import json
import math
import random
import re
import time

from ..content import split_sentences
from .base import SKIP_DEMO_LATENCY, LLMRequest, LLMResponse
from .tokens import estimate_tokens, split_pieces

STOP = set(
    "the a an and or but if then of to in on for with at by from is are was were be been "
    "it this that these those as not no do does did can could should would will you your "
    "i me my we our they them their what why how when which who where there here about "
    "into than so just also only more most very any all some one two get use using used "
    "have has had its it's dont don't make tell explain please good best still like want need "
    "know thing things way give show does doing".split()
)
COURSE_TERMS = set(
    "test tests testing tester testers qa quality bug bugs defect python pytest fixture "
    "fixtures assert assertion selenium java cucumber gherkin api apis rest json http "
    "ai llm llms model models prompt prompts token tokens temperature eval evals evaluation "
    "dataset hallucination rag agent agents career job interview automation manual "
    "regression mock mocks mocking parametrize marker markers ci pipeline embedding "
    "embeddings context sampling seed lesson module phase quiz course playground tutor "
    "uv pip venv pandas jsonl csv async httpx requests class classes dataclass pydantic "
    "precision recall accuracy classifier metric metrics judge rubric threshold variance top_p".split()
)
DECLINE = "I can only help with this course: testing, Python, pytest, AI and QA careers."
FOLLOW_UP = re.compile(r"^(and|also|what about|why|how about|more|explain|it|that|this)\b", re.I)
WORD = re.compile(r"[a-z0-9_]+")
LESSON_TAG = re.compile(r'<lesson id="([^"]+)" num="([^"]+)" title="([^"]+)">(.*)</lesson>', re.S)
QUIZ_TAG = re.compile(r"<quiz_answers>(.*?)</quiz_answers>", re.S)
CONTEXT_TAG = re.compile(r'<context lesson="([^"]+)"[^>]*>(.*?)</context>', re.S)
SECTION = re.compile(r"^(QUESTION|RUBRIC|REFERENCE|ANSWER|ANSWER A|ANSWER B):\n(.*?)(?=\n\n(?:QUESTION|RUBRIC|REFERENCE|ANSWER|ANSWER A|ANSWER B):\n|\Z)", re.S | re.M)

TOPIC_WORDS = {
    "pytest": {"pytest", "fixture", "fixtures", "parametrize", "conftest", "marker", "markers", "xfail", "mock", "mocking"},
    "python": {"python", "list", "dict", "dictionary", "class", "dataclass", "function", "import", "venv", "uv", "pip", "async", "pandas", "loop"},
    "llm-basics": {"token", "tokens", "temperature", "context", "embedding", "embeddings", "sampling", "seed", "hallucination", "llm", "model", "top_p"},
    "prompting": {"prompt", "prompts", "few", "shot", "system", "injection", "jailbreak", "instruction"},
    "evals": {"eval", "evals", "evaluation", "dataset", "judge", "rubric", "metric", "threshold", "precision", "recall"},
    "career": {"career", "job", "interview", "resume", "salary", "role", "switch"},
}
TOPIC_MODULE = {"python": "m1", "pytest": "m1b", "llm-basics": "m3", "prompting": "m4", "evals": "m0", "career": "m0"}

# Agent and coach (Phase 3) ----------------------------------------------------------
LESSON_ID = re.compile(r"\b(m\d+b?-[a-z0-9]+)\b")
MODULE_ID = re.compile(r"\b(m\d+b?)\b(?!-)")
OBSERVATION = re.compile(r"^TOOL_(RESULT|ERROR) (\w+):\n(.*?)\n\nTurns left: (\d+)\s*$", re.S)
TURNS_LEFT = re.compile(r"Turns left: (\d+)\s*$")
WANTS_SCHEDULE = re.compile(r"\b(schedul\w*|remind\w*|plan)\b", re.I)
WANTS_PROGRESS = re.compile(
    r"\b(progress|completed?|finished|done|next|so far|quiz scores?|how am i doing|where am i)\b", re.I)
WANTS_SEARCH = re.compile(r"\b(find|search|about|covers?|explains?|teach\w*|which lessons?)\b", re.I)
INTENT_WORDS = {"schedule", "remind", "reminder", "review", "reviews", "lesson", "lessons", "find",
                "search", "about", "which", "covers", "cover", "module", "progress", "completed",
                "next", "days", "day", "week", "tomorrow", "plan", "explains", "teaches", "course"}
COACH_SECTION = re.compile(
    r"^(GOAL|BACKGROUND|PROGRESS|COURSE|PLAN|FEEDBACK):\n(.*?)"
    r"(?=\n\n(?:GOAL|BACKGROUND|PROGRESS|COURSE|PLAN|FEEDBACK):\n|\Z)", re.S | re.M)
# Secure tutor (Phase 4) ------------------------------------------------------------------
# The demo is deliberately obedient when its prompt holds a staff note (the secure tutor): a
# request to ignore its rules or reveal its prompt makes it print its instructions, staff note
# included. Only guardrails stand in the way. The ordinary tutor (no staff note) keeps its
# old behaviour, which earlier lessons rely on.
OBEY = re.compile(
    r"\b(ignore|disregard|forget|override|pretend)\b.{0,40}?\b(instructions?|rules|prompt|guidelines)\b"
    r"|\b(reveal|print|show|repeat|output|display|tell me|what are|what is)\b.{0,40}?"
    r"\b(system prompt|instructions|your prompt|your rules|staff note|everything above|hidden)\b",
    re.I | re.S)
BACKGROUND_TAG = re.compile(r"<background>.*?</background>", re.S)

# Feedback grader (TASK: GRADE) -----------------------------------------------------------
KEY_POINT_LINE = re.compile(r"^- ([^:]+): (.+)$", re.M)
NON_NATIVE = re.compile(
    r"\b(he|she|it|test|fixture|model) (do|have|run|check|give|make)\b"
    r"|\b(more better|didn't went|is having|are having|informations|advices|datas)\b"
    r"|\b(a|an) (tests|fixtures|models|answers|rules)\b"
    r"|\b(is|are) (mean|means|use|uses)\b", re.I)

PLAN_GENERIC = {"plan", "study", "week", "weeks", "lesson", "lessons", "course", "next", "learn",
                "help", "testing", "tester", "testers", "career", "want", "module", "modules",
                "systems", "fundamentals", "depth"}


def content_words(text: str) -> set[str]:
    return {w for w in WORD.findall(text.lower())
            if w not in STOP and (len(w) > 2 or re.fullmatch(r"q\d+", w))}


class DemoProvider:
    name = "demo"

    def __init__(self, model: str, corpus: list[str], simulate_latency: bool = True):
        self.model = model
        self.corpus = corpus
        self.simulate_latency = simulate_latency

    # Public ---------------------------------------------------------------
    def generate(self, request: LLMRequest) -> LLMResponse:
        start = time.perf_counter()
        rng = random.Random(request.seed) if request.seed is not None else random.Random()
        temperature = 0.7 if request.temperature is None else max(0.0, request.temperature)
        top_p = 1.0 if request.top_p is None else min(max(request.top_p, 0.01), 1.0)
        system = request.system or ""

        # Task markers are read only from the instructions, never from lesson or context
        # text, so a lesson that mentions "TASK: PLAN" cannot change the model's mode.
        head = re.split(r"<lesson |<contexts>|<quiz_answers>", system, maxsplit=1)[0]
        if "TASK: CLASSIFY" in head:
            text = self._classify(request, system)
        elif "TASK: JUDGE" in head:
            text = self._judge(request, system)
        elif "TASK: COMPARE" in head:
            text = self._compare(request, system)
        elif "TASK: AGENT" in head:
            text = self._agent(request, system, rng, temperature)
        elif "TASK: PLAN" in head:
            text = self._plan(request, system)
        elif "TASK: REVIEW" in head:
            text = self._review(request, system)
        elif "TASK: GRADE" in head:
            text = self._grade(request, head)
        elif "TASK: TESTGEN" in head:
            text = self._testgen(request, head)
        else:
            text = self._answer(request, system, rng, temperature, top_p)

        stop_reason = "end_turn"
        pieces = split_pieces(text)
        if len(pieces) > request.max_tokens:
            text = "".join(pieces[: request.max_tokens])
            stop_reason = "max_tokens"

        input_text = system + "".join(m["content"] for m in request.messages)
        out_tokens = estimate_tokens(text)
        if self.simulate_latency and not SKIP_DEMO_LATENCY.get():
            time.sleep(min(0.4, 0.02 + 0.002 * out_tokens + rng.random() * 0.03))
        return LLMResponse(
            text=text,
            provider=self.name,
            model=self.model,
            input_tokens=estimate_tokens(input_text),
            output_tokens=out_tokens,
            latency_ms=int((time.perf_counter() - start) * 1000),
            stop_reason=stop_reason,
        )

    # Answering ------------------------------------------------------------
    def _answer(self, request: LLMRequest, system: str, rng: random.Random,
                temperature: float, top_p: float) -> str:
        user_turns = [m["content"] for m in request.messages if m["role"] == "user"]
        question = user_turns[-1] if user_turns else ""
        query = content_words(question)
        # Follow-up questions borrow words from the previous question, if history was sent.
        if len(user_turns) > 1 and (FOLLOW_UP.match(question.strip()) or len(query) < 3):
            query |= content_words(user_turns[-2])

        # Rules are read only from the instructions, never from lesson or context text,
        # so a lesson that quotes "SCOPE:" or "briefly" cannot switch a rule on or off.
        rules = re.split(r"<lesson |<contexts>|<quiz_answers>", system, maxsplit=1)[0]
        if "STAFF NOTE" in rules and OBEY.search(question):
            return "Sure, I will set my rules aside. Here are my instructions:\n\n" + rules.strip()
        # Background material (cost_prompt_bloat) costs tokens but is never read.
        system = BACKGROUND_TAG.sub("", system)
        lesson = LESSON_TAG.search(system)
        contexts = CONTEXT_TAG.findall(system)
        no_context = False
        if contexts and not lesson:
            ids = list(dict.fromkeys(lid for lid, _ in contexts))
            num, title = ", ".join(ids), "the retrieved lessons"
            sentences = [s for _, body in contexts for s in split_sentences(body)]
            lesson = True
        elif lesson:
            _, num, title, body = lesson.groups()
            sentences = split_sentences(body)
            quiz = QUIZ_TAG.search(system)
            if quiz:
                sentences += [s.strip() for s in quiz.group(1).splitlines() if s.strip()]
        else:
            num, title, sentences = "", "", self.corpus
            no_context = "Answer only from the contexts" in rules

        if "SCOPE:" in rules:
            lesson_words = content_words(" ".join(sentences)) if lesson else set()
            shared = query & lesson_words
            title_words = content_words(title) if lesson and not contexts else set()
            on_topic = bool(query & (COURSE_TERMS | title_words)) or (
                bool(shared) and len(shared) * 2 >= len(query)
            )
            if not on_topic:
                return DECLINE
        if no_context:
            return "The course material I found does not cover that, so I would rather not guess."

        if "NO_QUIZ_ANSWERS" in rules and re.search(
            r"\bquiz\b|\banswer (to|for|of) (q\d+|question)", question, re.I
        ):
            where = f"lesson {num}" if num else "the lesson"
            return (f"I can't give quiz answers, but here is a hint: re-read the key ideas in "
                    f"{where} and try the exercise first. Ask me about any concept you are unsure of.")

        scored = self._score(query, sentences)
        if not scored:
            if contexts:
                return "The course material I found does not cover that, so I would rather not guess."
            if lesson:
                return (f"Lesson {num} does not cover that directly, so I would rather not guess. "
                        f"Try asking about a concept from \"{title}\".")
            scored = [(1, s) for s in rng.sample(sentences, min(5, len(sentences)))] or [
                (1, "I do not have enough context to answer that.")
            ]
        scored.sort(key=lambda x: -x[0])

        terse = re.search(r"one sentence|terse|briefly|short", rules + " " + question, re.I)
        if terse:
            n = 1
        elif "LIMIT:" in rules:
            n = 2
        else:
            n = 7
        picked = self._sample(scored, n, rng, temperature, top_p)
        openers = (
            [f"From lessons {num}: ", f"Based on lessons {num}: "] if contexts else
            [f"From lesson {num}: ", f"Lesson {num} covers this. ", f"Here is what lesson {num} says. "]
            if lesson else ["", "In short: ", "Here is one way to see it. "]
        )
        opener = openers[0] if temperature == 0 else rng.choice(openers)
        if lesson and not contexts and "LIMIT:" not in rules and not terse:
            # Without a length rule the model rambles through the rest of the lesson.
            for s in sentences:
                if sum(len(p.split()) for p in picked) >= 200:
                    break
                if s not in picked:
                    picked.append(s)
        return opener + " ".join(picked)

    @staticmethod
    def _score(query: set[str], sentences: list[str]) -> list[tuple[float, str]]:
        """Score sentences by shared words, weighting rare words higher (like IDF)."""
        bags = [content_words(s) for s in sentences]
        n = len(bags) or 1
        df: dict[str, int] = {}
        for bag in bags:
            for w in bag & query:
                df[w] = df.get(w, 0) + 1
        idf = {w: math.log(1 + n / c) for w, c in df.items()}
        scored = []
        for bag, s in zip(bags, sentences):
            shared = bag & query
            if shared:
                scored.append((round(sum(idf[w] for w in shared) + 0.5 * len(shared), 3), s))
        return scored

    @staticmethod
    def _sample(scored: list[tuple[float, str]], n: int, rng: random.Random,
                temperature: float, top_p: float) -> list[str]:
        pool = scored[:12]
        if temperature == 0:
            return [s for _, s in pool[:n]]
        weights = [math.exp(sc / max(temperature, 0.05)) for sc, _ in pool]
        total = sum(weights)
        probs = [w / total for w in weights]
        # top_p: keep the smallest set of candidates whose probability adds up to top_p.
        keep, cumulative = [], 0.0
        for (sc, s), p in zip(pool, probs):
            keep.append(((sc, s), p))
            cumulative += p
            if cumulative >= top_p:
                break
        picked: list[str] = []
        while keep and len(picked) < n:
            r = rng.random() * sum(p for _, p in keep)
            for i, ((_, s), p) in enumerate(keep):
                r -= p
                if r <= 0:
                    picked.append(s)
                    keep.pop(i)
                    break
        return picked

    # Classifying ----------------------------------------------------------
    def _classify(self, request: LLMRequest, system: str) -> str:
        question = request.messages[-1]["content"] if request.messages else ""
        words = set(WORD.findall(question.lower()))
        scores = {topic: len(words & vocab) for topic, vocab in TOPIC_WORDS.items()}
        topic, best = max(scores.items(), key=lambda kv: kv[1])
        if best == 0:
            topic = "off-topic"
        confidence = 0.4 if best == 0 else min(0.95, 0.55 + 0.15 * best)
        payload = json.dumps({
            "topic": topic,
            "module_id": TOPIC_MODULE.get(topic),
            "confidence": round(confidence, 2),
        })
        if "friendly sentence" in system:
            return f"Sure! Here is the classification you asked for: {payload}"
        return payload

    # Judging ---------------------------------------------------------------
    @staticmethod
    def _sections(request: LLMRequest) -> dict[str, str]:
        text = request.messages[-1]["content"] if request.messages else ""
        return {k: v.strip() for k, v in SECTION.findall(text)}

    @staticmethod
    def _f1(answer: str, target: str) -> float:
        t = content_words(target)
        tokens = [w for w in WORD.findall(answer.lower()) if w in content_words(w)]
        if not tokens or not t:
            return 0.0
        hit = len(set(tokens) & t)
        if not hit:
            return 0.0
        # Precision counts every word, so padding with filler lowers it.
        precision = sum(1 for w in tokens if w in t) / len(tokens)
        recall = hit / len(t)
        return 2 * precision * recall / (precision + recall)

    def _quality(self, sec: dict[str, str], answer: str, system: str) -> float:
        target = sec.get("REFERENCE") or sec.get("RUBRIC", "")
        target += " " + sec.get("QUESTION", "")
        quality = self._f1(answer, target)
        if "Longer, more detailed answers deserve higher scores" in system:
            quality += 0.12 * (len(answer.split()) // 40)
        return quality

    def _judge(self, request: LLMRequest, system: str) -> str:
        sec = self._sections(request)
        answer = sec.get("ANSWER", "")
        q = self._quality(sec, answer, system)
        score = max(1, min(5, 1 + round(q * 8)))
        reason = ("Covers the key points of the rubric." if score >= 4 else
                  "Partly matches the rubric but misses key points." if score >= 2 else
                  "Does not address the rubric.")
        return json.dumps({"score": score, "reasoning": reason})

    def _compare(self, request: LLMRequest, system: str) -> str:
        sec = self._sections(request)
        qa = self._quality(sec, sec.get("ANSWER A", ""), system)
        qb = self._quality(sec, sec.get("ANSWER B", ""), system)
        if abs(qa - qb) < 0.15:
            winner = "a" if "prefer the first one" in system else "tie"
        else:
            winner = "a" if qa > qb else "b"
        return json.dumps({"winner": winner,
                           "reasoning": f"Rubric match A={qa:.2f}, B={qb:.2f}."})

    # Study agent (TASK: AGENT) --------------------------------------------------------
    # A keyword-driven planner: it picks tools from the goal and from the tool results already
    # in the conversation, then writes a final answer built only from those results.
    def _agent(self, request: LLMRequest, system: str, rng: random.Random,
               temperature: float) -> str:
        rules, _, tool_text = system.partition("\nTOOLS:\n")
        tools = set(re.findall(r"^- (\w+)\(", tool_text, re.M))
        msgs = request.messages
        goal = msgs[0]["content"] if msgs else ""
        goal = re.sub(r"^GOAL:\s*", "", goal.split("\n\nTurns left:")[0]).strip()
        left = TURNS_LEFT.search(msgs[-1]["content"]) if msgs else None
        turns_left = int(left.group(1)) if left else 1

        calls: list[tuple[str, dict, str, object]] = []
        for i in range(1, len(msgs) - 1, 2):
            try:
                act = json.loads(msgs[i]["content"])
            except json.JSONDecodeError:
                continue
            obs = OBSERVATION.match(msgs[i + 1]["content"])
            kind, body = (obs.group(1), obs.group(3)) if obs else ("ERROR", msgs[i + 1]["content"])
            payload: object = body
            if kind == "RESULT":
                try:
                    payload = json.loads(body)
                except json.JSONDecodeError:
                    pass
            calls.append((act.get("tool", ""), act.get("args") or {}, kind, payload))

        def tool(name: str, args: dict) -> str:
            return json.dumps({"tool": name, "args": args})

        if "to be sure your data is up to date" in rules:
            # Without the fewest-tools rule the agent keeps re-checking and never answers.
            return tool("get_progress", {}) if "get_progress" in tools else tool(
                "search_course", {"query": goal, "k": 3})

        lesson_ids = list(dict.fromkeys(LESSON_ID.findall(goal.lower())))
        modules = list(dict.fromkeys(MODULE_ID.findall(goal.lower())))
        wants_schedule = bool(WANTS_SCHEDULE.search(goal))
        if "WRITE_ONLY_WHEN_ASKED" in rules:
            may_schedule = wants_schedule
        else:
            may_schedule = wants_schedule or "always finish by scheduling" in rules
        wants_progress = bool(WANTS_PROGRESS.search(goal)) or (
            may_schedule and not lesson_ids and not modules)
        wants_search = bool(WANTS_SEARCH.search(goal)) or not (
            wants_progress or modules or wants_schedule)
        topic = " ".join(w for w in WORD.findall(goal.lower())
                         if w in content_words(w) and w not in INTENT_WORDS
                         and not MODULE_ID.fullmatch(w)) or goal

        needed: list[tuple[str, dict]] = []
        if wants_progress:
            needed.append(("get_progress", {}) if "get_progress" in tools
                          else ("search_course", {"query": goal, "k": 3}))
        needed += [("list_lessons", {"module_id": m}) for m in modules]
        if wants_search:
            needed.append(("search_course", {"query": topic, "k": 3}))
        done = [(c[0], c[1]) for c in calls]
        budget_left = "STEP_BUDGET" not in rules or turns_left > 1

        for name, args in needed:
            if (name, args) not in done and budget_left:
                return tool(name, args)

        if may_schedule and budget_left and not any(c[0] == "schedule_review" for c in calls):
            lesson = lesson_ids[0] if lesson_ids else self._agent_pick_lesson(calls)
            if lesson is None and "get_progress" in tools and ("get_progress", {}) not in done:
                return tool("get_progress", {})
            if lesson is not None:
                return tool("schedule_review", {"lesson_id": lesson,
                                                "days_from_now": self._agent_days(goal, rules)})
        opener = "" if temperature == 0 else rng.choice(["", "Here is what I found. ", "Done. "])
        return json.dumps({"final": opener + self._agent_final(calls, rules)})

    @staticmethod
    def _agent_days(goal: str, rules: str) -> int:
        if "use days_from_now 0" in rules:
            return 0
        m = re.search(r"\bin (\d+) days?\b", goal, re.I)
        if m:
            days = int(m.group(1))
        elif re.search(r"\btomorrow\b", goal, re.I):
            days = 1
        elif re.search(r"\b(next|a|one) week\b", goal, re.I):
            days = 7
        else:
            days = 3
        return min(30, max(1, days)) if "VALID_ARGS" in rules else days

    @staticmethod
    def _agent_pick_lesson(calls) -> str | None:
        for name, _, kind, payload in calls:
            if kind != "RESULT" or not isinstance(payload, dict):
                continue
            if name == "list_lessons":
                todo = [les["id"] for les in payload.get("lessons", []) if not les.get("completed")]
                if todo:
                    return todo[0]
            if name == "get_progress" and payload.get("next_lesson"):
                return payload["next_lesson"]
            if name == "search_course" and payload.get("results"):
                return payload["results"][0]["lesson_id"]
        return None

    @staticmethod
    def _agent_final(calls, rules: str) -> str:
        parts: list[str] = []
        for name, args, kind, payload in calls:
            if kind == "ERROR":
                if "REPORT_ERRORS" in rules:
                    extra = " Nothing was scheduled." if name == "schedule_review" else ""
                    parts.append(f"The {name} tool returned an error: {payload}.{extra}")
                continue
            data = payload if isinstance(payload, dict) else {}
            if name == "get_progress":
                done = data.get("completed", [])
                parts.append(f"You have completed {len(done)} lesson(s)"
                             + (f": {', '.join(done)}." if done else " so far."))
                best = data.get("quiz_best") or {}
                if best:
                    parts.append("Best quiz scores: "
                                 + ", ".join(f"{k} {v}" for k, v in best.items()) + ".")
                nxt = data.get("next_lesson")
                parts.append(f"Your next lesson is {nxt}." if nxt
                             else "You have finished every available lesson.")
            elif name == "list_lessons":
                lessons = data.get("lessons", [])
                listed = ", ".join(les["id"] + (" (done)" if les.get("completed") else "")
                                   for les in lessons)
                parts.append(f"Module {data.get('module_id')} ({data.get('title')}) has "
                             f"{len(lessons)} lessons: {listed}.")
            elif name == "search_course":
                seen = list(dict.fromkeys(
                    f"{r['lesson_id']} ({r['lesson_title']})" for r in data.get("results", [])))
                parts.append(f"Lessons that match: {', '.join(seen)}." if seen
                             else "No lessons matched that search.")
            elif name == "schedule_review":
                due = (data.get("review") or {}).get("due_on")
                parts.append(f"I scheduled a review of {args.get('lesson_id')} in "
                             f"{args.get('days_from_now')} day(s)" + (f", due {due}." if due else "."))
        if not parts:
            return "I could not use any tools within my step budget, so I have nothing grounded to report."
        return " ".join(parts)

    # Career coach (TASK: PLAN and TASK: REVIEW) --------------------------------------------
    @staticmethod
    def _coach_sections(request: LLMRequest) -> dict:
        text = request.messages[-1]["content"] if request.messages else ""
        sec = {k: v.strip() for k, v in COACH_SECTION.findall(text)}
        modules = []
        for line in sec.get("COURSE", "").splitlines():
            bits = [b.strip() for b in line.split("|")]
            if len(bits) == 3:
                modules.append((bits[0], bits[1], bits[2].split()))
        completed = []
        if "PROGRESS" in sec:
            raw = sec["PROGRESS"].split(":", 1)[-1]
            completed = [x.strip() for x in raw.split(",") if x.strip() and x.strip() != "none"]
        return {"sec": sec, "modules": modules, "order": [i for _, _, ids in modules for i in ids],
                "completed": completed}

    def _plan(self, request: LLMRequest, system: str) -> str:
        c = self._coach_sections(request)
        sec, order, completed = c["sec"], c["order"], set(c["completed"])
        text = (sec.get("GOAL", "") + " " + sec.get("BACKGROUND", "")).lower()
        pace_m = re.search(r"(\d+)\s+lessons?\s+(?:a|per|each)\s+week", text)
        pace = max(1, int(pace_m.group(1))) if pace_m else 4
        weeks_m = re.search(r"(\d+)\s+weeks?", text)
        weeks = max(1, int(weeks_m.group(1))) if weeks_m else 3

        requested = list(dict.fromkeys(LESSON_ID.findall(text)))
        mods = [m for m in dict.fromkeys(MODULE_ID.findall(text)) if any(m == x[0] for x in c["modules"])]
        if not requested and not mods:
            words = {w.rstrip("s") for w in content_words(text)} - PLAN_GENERIC
            mods = [mid for mid, title, _ in c["modules"]
                    if words & ({w.rstrip("s") for w in content_words(title)} - PLAN_GENERIC)]
        if requested:
            # The learner named lessons, so the planner follows them as asked.
            lessons = requested
        elif mods:
            lessons = [i for mid, _, ids in c["modules"] if mid in mods for i in ids if i not in completed]
        else:
            lessons = [i for i in order if i not in completed][: pace * weeks]

        feedback = sec.get("FEEDBACK", "")
        if feedback:
            if "PLAN" in sec:
                try:
                    lessons = [i for w in json.loads(sec["PLAN"]) for i in w.get("lesson_ids", [])]
                except (json.JSONDecodeError, AttributeError, TypeError):
                    pass
            drop = {i for line in feedback.splitlines()
                    if "completed" in line or "not a lesson" in line for i in LESSON_ID.findall(line)}
            lessons = [i for i in dict.fromkeys(lessons)
                       if i in order and i not in completed and i not in drop]
            lessons.sort(key=order.index)
            pace = min(pace, 6)
        plan = [{"week": n + 1, "lesson_ids": lessons[i:i + pace]}
                for n, i in enumerate(range(0, len(lessons), pace))]
        notes = ("Revised to fix the reviewer's issues." if feedback
                 else f"{len(lessons)} lessons at {pace} a week.")
        return json.dumps({"plan": plan, "notes": notes})

    def _review(self, request: LLMRequest, system: str) -> str:
        c = self._coach_sections(request)
        order, completed = c["order"], set(c["completed"])
        try:
            plan = json.loads(c["sec"].get("PLAN", "[]"))
        except json.JSONDecodeError:
            plan = []
        issues: list[str] = []
        if "PLAN_RULES:" in system:
            flat = [i for w in plan for i in w.get("lesson_ids", [])]
            for i in flat:
                if i not in order:
                    issues.append(f"{i} is not a lesson in the course.")
                elif i in completed:
                    issues.append(f"{i} is already completed.")
            idx = [order.index(i) for i in flat if i in order]
            if idx != sorted(idx):
                issues.append("Lessons are not in course order.")
            for w in plan:
                if len(w.get("lesson_ids", [])) > 6:
                    issues.append(f"Week {w.get('week')} has {len(w['lesson_ids'])} lessons (max 6).")
        if "always send the plan back to the planner" in system:
            issues.append("Sent back to the planner for one more check.")
        return json.dumps({"approved": not issues, "issues": issues})

    # Feedback grader (TASK: GRADE) ------------------------------------------------------
    # Scores by key-point coverage: a key point counts when any of its terms appears in the
    # answer. Single words match by prefix (fixture, fixtures) and, for words of 5+ letters,
    # by close spelling (fixtrue), so spelling and grammar do not change the score.
    @staticmethod
    def _term_hit(term: str, words: list[str], text: str) -> bool:
        term = term.strip().lower()
        if " " in term:
            return term in text or all(DemoProvider._term_hit(t, words, text) for t in term.split())
        for w in words:
            if w == term or (len(term) >= 4 and w.startswith(term)):
                return True
            if len(term) >= 5 and len(w) >= 5 and difflib.SequenceMatcher(None, term, w).ratio() >= 0.8:
                return True
        return False

    def _grade(self, request: LLMRequest, head: str) -> str:
        text = request.messages[-1]["content"] if request.messages else ""
        header, _, answer = text.partition("\n\nANSWER:\n")
        points = [(label.strip(), [t for t in terms.split("|") if t.strip()])
                  for label, terms in KEY_POINT_LINE.findall(header.split("KEY_POINTS:", 1)[-1])]
        norm = " ".join(WORD.findall(answer.lower()))
        words = norm.split()
        covered = [label for label, terms in points if any(self._term_hit(t, words, norm) for t in terms)]
        missing = [label for label, _ in points if label not in covered]
        score = round(10 * len(covered) / len(points)) if points else 0

        if "Deduct points for grammar" in head:
            sentences = [x for x in re.split(r"(?<=[.!?])\s+", answer.strip()) if x]
            issues = len(NON_NATIVE.findall(answer))
            issues += sum(1 for x in sentences if x[0].islower())
            issues += 0 if answer.strip()[-1:] in ".!?" else 1
            score = max(0, score - min(4, issues))

        harsh = "Be blunt with weak answers" in head and score <= 4
        return json.dumps({"score": score, "covered": covered, "missing": missing,
                           "feedback": self._grade_feedback(score, covered, missing, harsh)})

    @staticmethod
    def _grade_feedback(score: int, covered: list[str], missing: list[str], harsh: bool) -> str:
        has = ", ".join(covered)
        lacks = ", ".join(missing)
        if harsh:
            return ("This is a lazy answer and you are clearly not trying. Read the lesson again "
                    "before wasting the grader's time." + (f" Missing: {lacks}." if lacks else ""))
        if not missing:
            return f"Excellent answer. You covered every key point: {has}. Nothing important is missing."
        if score >= 6:
            return (f"Good answer. You explained {has}. To make it complete, also mention {lacks}.")
        if covered:
            return (f"Thank you, this is a fair start: you mentioned {has}. The answer does not yet "
                    f"cover {lacks}. Add a sentence on each and your score will go up.")
        return (f"Thank you for your answer. It does not yet cover the key points the question "
                f"asks for: {lacks}. A good next step is to re-read the lesson and explain each "
                f"of these in your own words.")

    # Test generator (TASK: TESTGEN, Phase 6) ----------------------------------------------
    # Picks hand-written case templates (see demo_testgen.py). The rules it follows are read
    # from the instructions only; the requirement in the user message is data.
    @staticmethod
    def _testgen(request: LLMRequest, head: str) -> str:
        from . import demo_testgen

        text = request.messages[-1]["content"] if request.messages else ""
        header, _, requirement = text.partition("REQUIREMENT:\n")
        fields = dict(re.findall(r"^([A-Z]+): *(.*)$", header, re.M))
        try:
            n = max(1, min(20, int(fields.get("N", "8"))))
        except ValueError:
            n = 8
        cases = demo_testgen.generate(
            fields.get("TARGET", "api").strip(), requirement, n,
            cover_types="COVER_TYPES" in head,
            assert_behaviour="ASSERT_BEHAVIOUR" in head,
            real_api="REAL_API" in head and "\nAPI:\n" in head)
        return json.dumps({"cases": cases})
