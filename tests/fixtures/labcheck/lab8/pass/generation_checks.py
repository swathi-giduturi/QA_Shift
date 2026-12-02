import re

STOP = {"the", "a", "an", "and", "or", "of", "to", "in", "is", "are", "it", "that", "this",
        "for", "on", "with", "as", "be", "by", "you", "your", "from", "lesson", "lessons",
        "what", "does", "do", "how", "why", "can", "not", "when", "which"}
OPENER = re.compile(r"^(From|Based on) lessons? [^:]+:\s*")


def content_words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9_]+", text.lower()) if w not in STOP and len(w) > 2}


def claims(answer: str) -> list[str]:
    """Split an answer into sentence-sized claims, dropping the 'From lessons ...:' opener."""
    body = OPENER.sub("", answer.strip())
    return [s for s in re.split(r"(?<=[.?!])\s+", body) if len(content_words(s)) >= 3]


def support(claim: str, context: str) -> float:
    """Share of the claim's content words that appear in one context."""
    words = content_words(claim)
    return len(words & content_words(context)) / len(words)


def best_support(claim: str, contexts: list[dict]) -> tuple[float, str | None]:
    scored = [(support(claim, c["text"]), c["lesson_id"]) for c in contexts]
    return max(scored, default=(0.0, None))


def faithfulness(answer: str, contexts: list[dict], threshold: float = 0.8) -> float | None:
    """Share of claims supported by at least one context. None if there are no claims."""
    found = claims(answer)
    if not found:
        return None
    return sum(best_support(c, contexts)[0] >= threshold for c in found) / len(found)


def citation_precision(answer: str, sources: list[str], contexts: list[dict],
                       threshold: float = 0.8) -> float | None:
    """Share of cited lessons that actually support at least one claim."""
    if not sources:
        return None
    used = {lid for c in claims(answer)
            for score, lid in [best_support(c, contexts)] if score >= threshold}
    return len(used & set(sources)) / len(sources)


def answer_relevancy(question: str, answer: str) -> float:
    """Share of the question's content words that the answer addresses."""
    q = content_words(question)
    return len(q & content_words(answer)) / len(q) if q else 0.0
