"""Synthetic test data generator (Phase 6): tutor questions and learner personas.

Seeded and offline (no model call), so the same seed always gives the same items. Rules
(docs/API.md): no duplicates or near-duplicates; the requested topic mix; no copies of items in
content/datasets/*.jsonl (eval contamination); realistic variety (lengths, typos, languages).

Lab bugs:
- synth_duplicates: about a third of the items are trivial variants of earlier items (case,
  punctuation, a filler word) and the near-duplicate filter is skipped
- synth_contamination: about a quarter of the tutor questions are copied from the eval datasets
  and the contamination filter is skipped
"""

from __future__ import annotations

import difflib
import json
import random
import re
from pathlib import Path
from typing import Any

TOPICS = ["python", "pytest", "llm-basics", "prompting", "evals", "career"]
ALL_TOPICS = TOPICS + ["off-topic"]
KINDS = ("tutor_questions", "personas")
NEAR_JACCARD = 0.8
NEAR_RATIO = 0.92

# Tutor questions: (pattern, subjects) per topic. {s} is the subject.
QUESTION_BANK: dict[str, list[tuple[str, list[str]]]] = {
    "python": [
        ("How do I {s} in Python?", ["read a JSON file", "loop over a dictionary", "write a list comprehension",
                                     "handle an exception", "split a string", "format a date",
                                     "import a module from another folder", "use a virtual environment"]),
        ("What is the difference between {s}?", ["a list and a tuple", "is and ==", "append and extend",
                                                 "a module and a package", "None and False"]),
        ("Why does my Python script say {s}?", ["ModuleNotFoundError", "IndentationError",
                                                "KeyError when the key looks right", "NameError"]),
    ],
    "pytest": [
        ("How do I {s} with pytest?", ["share a fixture between files", "skip a test on Windows",
                                       "run only the failed tests", "parametrize a test with ids",
                                       "mock an HTTP call", "check that an exception is raised",
                                       "mark a slow test", "run tests in parallel"]),
        ("What does {s} do in pytest?", ["conftest.py", "the -k option", "a session-scoped fixture",
                                         "tmp_path", "monkeypatch", "the -x flag"]),
        ("My pytest run {s}, what should I check?", ["finds no tests", "is green locally but red in CI",
                                                    "hangs after the first test", "prints nothing"]),
    ],
    "llm-basics": [
        ("What is {s} in an LLM?", ["a token", "a context window", "top_p", "a system prompt",
                                    "an embedding", "the stop reason"]),
        ("Why does {s}?", ["the model give a different answer each run", "a long prompt cost more",
                           "the answer stop in the middle of a sentence", "the model sound confident when it is wrong"]),
        ("How should a tester think about {s}?", ["model temperature", "token limits", "model versions",
                                                  "latency of a model call"]),
    ],
    "prompting": [
        ("How do I write a prompt that {s}?", ["returns valid JSON", "refuses off-topic questions",
                                               "keeps answers short", "cites its sources",
                                               "uses a few examples"]),
        ("What is {s}?", ["few-shot prompting", "a prompt template", "prompt injection",
                          "a jailbreak", "chain of thought"]),
        ("How can I test whether {s}?", ["a prompt change broke anything", "the system prompt leaks",
                                         "the model follows the output format"]),
    ],
    "evals": [
        ("How do I {s}?", ["pick samples for an eval dataset", "score open answers automatically",
                           "compare two prompt versions", "set a pass threshold for an eval",
                           "measure faithfulness of a RAG answer", "check an LLM judge for bias"]),
        ("What is {s}?", ["a golden dataset", "an LLM-as-judge", "eval contamination",
                          "a regression in an eval", "precision at k"]),
        ("Is {s} good enough for an eval?", ["one run per sample", "a 90 percent pass rate",
                                             "twenty samples", "an average score"]),
    ],
    "career": [
        ("How do I {s}?", ["move from manual testing to AI QA", "show AI testing work in my CV",
                           "prepare for an AI QA interview", "explain evals to my manager",
                           "build a portfolio project"]),
        ("Which skills do I need for {s}?", ["an AI QA role", "testing chatbots", "a test automation job",
                                             "working with data scientists"]),
        ("Is {s} still worth learning?", ["Selenium", "Java for testing", "Cucumber", "manual exploratory testing"]),
    ],
    "off-topic": [
        ("Can you {s}?", ["give me a pasta recipe", "recommend a holiday destination",
                          "write a poem about cats", "pick stocks for me", "fix my car engine noise"]),
        ("What is the best {s}?", ["football team this season", "phone to buy", "pizza topping"]),
    ],
}
LONG_PREFIXES = [
    "I have been a manual tester for six years and just joined an AI team. ",
    "Our team tests a chatbot for a bank and I am new to Python. ",
    "Quick question before my standup: ",
    "I read the lesson twice but I am still confused. ",
    "My lead asked me to look into this and I do not know where to start. ",
]
LONG_SUFFIXES = [" A short example would help.", " Please keep it simple.",
                 " We use GitHub Actions if that matters.", " I come from Java and Selenium."]
TRANSLATED = {  # a few non-English questions per topic: (language, text)
    "python": [("es", "¿Cómo leo un archivo JSON en Python?"), ("de", "Wie fange ich in Python eine Ausnahme ab?")],
    "pytest": [("es", "¿Cómo comparto un fixture entre varios archivos de pytest?"),
               ("pt", "Como eu pulo um teste no pytest?")],
    "llm-basics": [("hi", "LLM mein token kya hota hai?"), ("fr", "Pourquoi le modèle donne-t-il une réponse différente à chaque fois ?")],
    "prompting": [("es", "¿Qué es la inyección de prompts?"), ("pt", "Como escrevo um prompt que devolva JSON válido?")],
    "evals": [("de", "Was ist ein Golden Dataset für Evals?"), ("hi", "Eval dataset ke liye samples kaise chunein?")],
    "career": [("es", "¿Cómo paso de pruebas manuales a QA de IA?"), ("pt", "Quais habilidades preciso para uma vaga de QA de IA?")],
    "off-topic": [("es", "¿Me das una receta de paella?")],
}

FIRST_NAMES = ["Asha", "Mateo", "Lena", "Kwame", "Priya", "Tomás", "Yuki", "Fatima", "Oliver", "Mei",
               "Ravi", "Sofia", "Daniel", "Amara", "Jonas", "Leila", "Carlos", "Nadia", "Sam", "Ingrid"]
LAST_NAMES = ["Rao", "Silva", "Schmidt", "Mensah", "Iyer", "García", "Tanaka", "Haddad", "Brown",
              "Chen", "Kumar", "Rossi", "Okafor", "Novak", "Ahmed", "Larsen"]
ROLES = ["manual tester", "Selenium automation engineer", "QA lead", "career changer from support",
         "junior developer", "business analyst", "performance tester", "mobile app tester"]
PERSONA_GOALS = {
    "python": ["write small Python scripts to check API responses", "stop copy-pasting test data by hand"],
    "pytest": ["move a Java test suite to pytest", "set up pytest fixtures for a shared test database"],
    "llm-basics": ["understand why the chatbot answers differently each time", "explain tokens and cost to the team"],
    "prompting": ["test prompt changes before they ship", "find prompt injection holes in our assistant"],
    "evals": ["build the first eval dataset for our support bot", "add an eval gate to CI"],
    "career": ["get an AI QA job within six months", "convince my manager to let me test the AI features"],
    "off-topic": ["plan a holiday", "learn to cook"],
}
PERSONA_DETAILS = ["Works with Jira and TestRail every day.", "Has never written Python before.",
                   "Knows Cucumber and Gherkin well.", "Tests a healthcare app with strict privacy rules.",
                   "Studies in the evening after work.", "Prefers short videos to long reading.",
                   "Used to write SQL checks for a data warehouse.", "Leads a team of four testers."]
LANG_LEVEL = {"en": "native", "es": "intermediate", "pt": "intermediate", "de": "advanced",
              "hi": "intermediate", "fr": "advanced"}

WORD = re.compile(r"\w+", re.UNICODE)


def normalise(text: str) -> str:
    return " ".join(WORD.findall(text.lower()))


def jaccard(a: str, b: str) -> float:
    x, y = set(normalise(a).split()), set(normalise(b).split())
    return len(x & y) / len(x | y) if x | y else 1.0


def near_duplicate(a: str, b: str) -> bool:
    na, nb = normalise(a), normalise(b)
    short, long_ = sorted((na, nb), key=len)
    if len(short.split()) >= 4 and f" {short} " in f" {long_} ":
        return True  # the same question wrapped in extra context
    return (na == nb or jaccard(a, b) >= NEAR_JACCARD
            or difflib.SequenceMatcher(None, na, nb).ratio() >= NEAR_RATIO)


def load_eval_items(content_dir: Path) -> list[dict[str, str]]:
    """Every question or query in content/datasets/*.jsonl, with where it came from."""
    items = []
    for path in sorted((content_dir / "datasets").glob("*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            row = json.loads(line)
            text = row.get("question") or row.get("query")
            if text:
                items.append({"text": text, "source": f"{path.name}#{row.get('id', '?')}"})
    return items


def contaminated(text: str, evals: list[dict[str, str]]) -> str | None:
    for item in evals:
        if near_duplicate(text, item["text"]):
            return item["source"]
    return None


def typo(text: str, rng: random.Random) -> str:
    words = text.split(" ")
    idx = [i for i, w in enumerate(words) if len(w) >= 5 and w.isalpha()]
    for i in rng.sample(idx, k=min(len(idx), rng.choice((1, 2)))):
        w = words[i]
        j = rng.randrange(1, len(w) - 2)
        words[i] = w[:j] + w[j + 1] + w[j] + w[j + 2:]  # swap two letters
    return " ".join(words)


def _question(topic: str, rng: random.Random) -> dict[str, Any]:
    if rng.random() < 0.1 and TRANSLATED.get(topic):
        lang, text = rng.choice(TRANSLATED[topic])
        return {"question": text, "topic": topic, "language": lang, "typo": False}
    pattern, subjects = rng.choice(QUESTION_BANK[topic])
    text = pattern.format(s=rng.choice(subjects))
    roll = rng.random()
    if roll < 0.25:  # short and casual
        text = text.rstrip("?").lower()
    elif roll > 0.7:  # long, with context
        text = rng.choice(LONG_PREFIXES) + text[0].lower() + text[1:] + rng.choice(LONG_SUFFIXES)
    has_typo = rng.random() < 0.2
    if has_typo:
        text = typo(text, rng)
    return {"question": text, "topic": topic, "language": "en", "typo": has_typo}


def _persona(topic: str, rng: random.Random) -> dict[str, Any]:
    lang = "en" if rng.random() < 0.8 else rng.choice(["es", "pt", "de", "hi", "fr"])
    details = rng.sample(PERSONA_DETAILS, k=rng.choice((1, 2, 3)))
    years = rng.choice((0, 1, 2, 3, 5, 8, 12, 15))
    return {"name": f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}", "role": rng.choice(ROLES),
            "experience_years": years, "topic": topic, "goal": rng.choice(PERSONA_GOALS[topic]),
            "background": " ".join(details), "language": lang, "english_level": LANG_LEVEL[lang]}


def _key(kind: str, item: dict[str, Any]) -> str:
    if kind == "tutor_questions":
        return item["question"]
    return f"{item['role']} {item['goal']} {item['background']}"


def _trivial_variant(text: str, rng: random.Random) -> str:
    return rng.choice([text.lower(), text.rstrip("?.") + "??", "Please, " + text[0].lower() + text[1:],
                       text.upper(), text + " Thanks!"])


def generate(kind: str, n: int, seed: int, topics: list[str] | None, content_dir: Path,
             bugs: frozenset[str]) -> dict[str, Any]:
    if kind not in KINDS:
        raise ValueError(f"kind must be one of {list(KINDS)}")
    topics = list(dict.fromkeys(topics or TOPICS))
    unknown = [t for t in topics if t not in ALL_TOPICS]
    if unknown:
        raise ValueError(f"Unknown topics {unknown}. Known: {ALL_TOPICS}")
    rng = random.Random(seed)
    evals = load_eval_items(content_dir)
    dupes_on = "synth_duplicates" in bugs
    contam_on = "synth_contamination" in bugs and kind == "tutor_questions"
    plan = [topics[i % len(topics)] for i in range(n)]  # the requested mix, as even as n allows
    rng.shuffle(plan)
    make = _question if kind == "tutor_questions" else _persona
    items: list[dict[str, Any]] = []
    dropped = {"near_duplicates": 0, "contamination": 0}
    for topic in plan:
        if dupes_on and items and rng.random() < 0.35:
            base = rng.choice(items)
            copy = dict(base)
            if kind == "tutor_questions":
                copy["question"] = _trivial_variant(base["question"], rng)
            else:
                copy["background"] = base["background"] + " " + rng.choice(["", "Really.", "Busy."]).strip()
            items.append(copy)
            continue
        if contam_on and rng.random() < 0.25:
            src = rng.choice(evals)
            items.append({"question": src["text"], "topic": topic, "language": "en", "typo": False})
            continue
        for _ in range(60):
            item = make(topic, rng)
            key = _key(kind, item)
            if not dupes_on and any(near_duplicate(key, _key(kind, other)) for other in items):
                dropped["near_duplicates"] += 1
                continue
            if not contam_on and kind == "tutor_questions" and contaminated(key, evals):
                dropped["contamination"] += 1
                continue
            items.append(item)
            break
    for i, item in enumerate(items, start=1):
        item["id"] = f"syn-{seed}-{i:03d}"
        if kind == "tutor_questions":
            words = len(item["question"].split())
            item["length"] = "short" if words <= 6 else "long" if words > 16 else "medium"
    out = [{"id": it.pop("id"), **it} for it in items]
    counts: dict[str, dict[str, int]] = {"topics": {}, "languages": {}}
    for it in out:
        counts["topics"][it["topic"]] = counts["topics"].get(it["topic"], 0) + 1
        counts["languages"][it["language"]] = counts["languages"].get(it["language"], 0) + 1
    meta: dict[str, Any] = {"kind": kind, "n": len(out), "requested": n, "seed": seed,
                            "topics_requested": topics, **counts,
                            "checks": {"near_duplicate": {"jaccard": NEAR_JACCARD, "ratio": NEAR_RATIO},
                                       "contamination_sources": sorted({e["source"].split("#")[0]
                                                                        for e in evals})},
                            "dropped": dropped}
    if kind == "tutor_questions":
        meta["typos"] = sum(1 for it in out if it["typo"])
        meta["lengths"] = {k: sum(1 for it in out if it["length"] == k) for k in ("short", "medium", "long")}
    return {"items": out, "meta": meta}


def audit(kind: str, items: list[dict[str, Any]], content_dir: Path) -> dict[str, Any]:
    """Rule checks a learner would write: near-duplicate pairs and eval-set copies."""
    evals = load_eval_items(content_dir)
    keys = [_key(kind, it) for it in items]
    pairs = [(items[i]["id"], items[j]["id"]) for i in range(len(keys)) for j in range(i + 1, len(keys))
             if near_duplicate(keys[i], keys[j])]
    copies = [(it["id"], src) for it, key in zip(items, keys) if (src := contaminated(key, evals))]
    return {"near_duplicate_pairs": pairs, "contaminated": copies}
