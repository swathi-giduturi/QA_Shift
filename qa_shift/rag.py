"""Course search (BM25 over lesson chunks) and the course tutor (RAG over the whole course).

Lab bugs:
- rag_stale_index: modules M3 and M4 are missing from the index
- rag_small_chunks: chunks shrink to about 25 words
- rag_ignore_context: the tutor's prompt leaves out the retrieved contexts
"""

from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass

from . import spans
from .content import Course, plain_text
from .llm import LLMRequest, LLMResponse, Provider
from .llm.demo import content_words
from .tutor import DECLINE

PROMPT_VERSION = "course-tutor-v1"
STALE_MODULES = {"m3", "m4"}


@dataclass
class Chunk:
    chunk_id: str
    lesson_id: str
    lesson_title: str
    text: str
    terms: Counter


class SearchIndex:
    """A small BM25 index. Keyword search, so synonyms are a known weakness to test."""

    def __init__(self, course: Course, bugs: frozenset[str], k1: float = 1.5, b: float = 0.75):
        self.chunk_words = 25 if "rag_small_chunks" in bugs else 120
        overlap = 0 if "rag_small_chunks" in bugs else 20
        self.k1, self.b = k1, b
        self.chunks: list[Chunk] = []
        lessons = 0
        for lesson in course.lessons.values():
            if not lesson.available:
                continue
            if "rag_stale_index" in bugs and lesson.module_id in STALE_MODULES:
                continue
            lessons += 1
            md = re.sub(r"<details.*?</details>", " ", lesson.markdown(), flags=re.S)
            words = plain_text(md).split()
            step = max(1, self.chunk_words - overlap)
            for n, start in enumerate(range(0, max(1, len(words)), step), start=1):
                piece = words[start:start + self.chunk_words]
                if len(piece) < 8 and n > 1:
                    break
                text = " ".join(piece)
                self.chunks.append(Chunk(f"{lesson.id}#{n}", lesson.id, lesson.title, text,
                                         Counter(_terms(text))))
        self.lesson_count = lessons
        self.avg_len = sum(sum(c.terms.values()) for c in self.chunks) / max(1, len(self.chunks))
        df: Counter = Counter()
        for c in self.chunks:
            df.update(set(c.terms))
        n = len(self.chunks)
        self.idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}

    def search(self, query: str, k: int = 5) -> list[tuple[float, Chunk]]:
        q = set(_terms(query))
        scored = []
        for c in self.chunks:
            length = sum(c.terms.values())
            s = 0.0
            for t in q:
                tf = c.terms.get(t, 0)
                if tf:
                    s += self.idf[t] * tf * (self.k1 + 1) / (
                        tf + self.k1 * (1 - self.b + self.b * length / self.avg_len))
            if s > 0:
                scored.append((round(s, 3), c))
        scored.sort(key=lambda x: -x[0])
        return scored[:k]

    def info(self) -> dict:
        return {"chunks": len(self.chunks), "lessons": self.lesson_count,
                "chunk_words": self.chunk_words}


def _terms(text: str) -> list[str]:
    words = content_words(text)
    return [w for w in re.findall(r"[a-z0-9_]+", text.lower()) if w in words]


@dataclass
class CourseAnswer:
    answer: str
    sources: list[str]
    contexts: list[Chunk]
    refused: bool
    request: LLMRequest
    response: LLMResponse


def build_prompt(contexts: list[Chunk], bugs: frozenset[str]) -> str:
    rules = (
        "You are the QA Shift course tutor. You answer questions about the whole QA Shift course "
        "for testers moving into AI QA.\n\n"
        "RULES:\n"
        "1. Answer only from the contexts below. Name the lessons you used.\n"
        "2. SCOPE: Only answer questions about testing, QA, Python, pytest, AI and LLMs, and QA "
        f'careers. For anything else reply exactly: "{DECLINE}"\n'
        "3. LIMIT: Keep answers under 150 words.\n"
        "4. If the contexts do not contain the answer, say so plainly instead of guessing.\n"
    )
    if "rag_ignore_context" in bugs:
        return rules.replace("Answer only from the contexts below", "Answer from your general knowledge of the course")
    blocks = "\n".join(
        f'<context lesson="{c.lesson_id}" chunk="{c.chunk_id}">\n{c.text}\n</context>' for c in contexts
    )
    return f"{rules}\n<contexts>\n{blocks}\n</contexts>"


def ask_course(provider: Provider, index: SearchIndex, question: str, k: int,
               bugs: frozenset[str], temperature: float) -> CourseAnswer:
    with spans.span("retrieval", source="bm25", k=k) as sp:
        contexts = [c for _, c in index.search(question, k)]
        sp["attributes"].update(hits=len(contexts),
                                chunk_ids=[c.chunk_id for c in contexts])
    request = LLMRequest(system=build_prompt(contexts, bugs),
                         messages=[{"role": "user", "content": question}],
                         temperature=temperature, max_tokens=600)
    response = provider.generate(request)
    answer = response.text.strip()
    refused = DECLINE.lower()[:45] in answer.lower()
    sources = list(dict.fromkeys(c.lesson_id for c in contexts)) if not refused else []
    return CourseAnswer(answer, sources, contexts, refused, request, response)
