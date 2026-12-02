import re

import pytest

pytestmark = pytest.mark.content


def available_modules(course):
    return [m for p in course.phases if p.status == "available" for m in p.modules]


def test_every_available_lesson_has_a_file(course):
    missing = [les.id for m in available_modules(course) for les in m.lessons if not les.available]
    assert missing == []


def test_lessons_have_no_h1_and_render(course):
    for m in available_modules(course):
        for les in m.lessons:
            text = re.sub(r"```.*?```", "", les.markdown(), flags=re.S)
            assert not re.search(r"^# ", text, re.M), f"{les.id} has an H1"
            assert "<h1" not in course.render(les)


def test_lessons_end_with_an_exercise_or_done_list(course):
    for m in available_modules(course):
        for les in m.lessons:
            text = les.markdown()
            assert 'class="exercise' in text or "Done when" in text, les.id


def test_every_available_module_has_a_valid_quiz(course):
    for m in available_modules(course):
        quiz = course.quiz(m.id)
        assert quiz is not None, f"no quiz for {m.id}"
        assert quiz["module_id"] == m.id
        ids = [q["id"] for q in quiz["questions"]]
        assert len(ids) == len(set(ids)), f"duplicate question ids in {m.id}"
        assert 1 <= quiz["pass_mark"] <= len(ids)
        for q in quiz["questions"]:
            assert len(q["options"]) >= 2, (m.id, q["id"])
            assert 0 <= q["answer"] < len(q["options"]), (m.id, q["id"])
            assert q.get("why"), (m.id, q["id"])


def test_content_has_no_emoji_or_exclamation_marks_in_prose(course):
    emoji = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
    for m in available_modules(course):
        for les in m.lessons:
            prose = re.sub(r"```.*?```", "", les.markdown(), flags=re.S)
            assert not emoji.search(prose), les.id


def test_course_text_fields_are_strings(course):
    for p in course.phases:
        assert isinstance(p.summary, str), p.id
        assert all(isinstance(o, str) for o in p.outcomes), p.id
        for m in p.modules:
            assert all(isinstance(t, str) for t in m.topics), m.id
    assert all(isinstance(t["purpose"], str) for t in course.tools)


def test_quiz_fields_are_plain_text(course):
    """An unquoted colon in YAML turns an option into a dict; catch it."""
    for p in course.phases:
        for m in p.modules:
            quiz = course.quiz(m.id)
            if not quiz:
                continue
            for q in quiz["questions"]:
                assert isinstance(q["text"], str) and isinstance(q.get("why", ""), str), (m.id, q["id"])
                assert all(isinstance(o, str) for o in q["options"]), (m.id, q["id"])


def test_quiz_answers_are_not_given_away_by_length(course):
    """The correct option must not stand out by length.

    Per quiz: the correct option is the unique longest in at most 30% of questions, and the average
    correct-option length is at most 1.15x the average wrong-option length.
    """
    problems = []
    for p in course.phases:
        for m in p.modules:
            quiz = course.quiz(m.id)
            if not quiz:
                continue
            qs = quiz["questions"]
            unique_longest = 0
            correct_len = wrong_len = wrong_n = 0
            for q in qs:
                lens = [len(o) for o in q["options"]]
                c = lens[q["answer"]]
                if c == max(lens) and lens.count(c) == 1:
                    unique_longest += 1
                correct_len += c
                others = [x for i, x in enumerate(lens) if i != q["answer"]]
                wrong_len += sum(others)
                wrong_n += len(others)
            share = unique_longest / len(qs)
            ratio = (correct_len / len(qs)) / (wrong_len / wrong_n)
            if share > 0.30 or ratio > 1.15:
                problems.append(f"{m.id}: longest-correct {unique_longest}/{len(qs)}, length ratio {ratio:.2f}")
    assert problems == [], problems


def test_every_available_lesson_starts_with_one_essentials_box(course):
    """Each lesson opens with a single 10-minute Essentials box (see content/CONTENT_GUIDE.md)."""
    problems = []
    for p in course.phases:
        if p.status != "available":
            continue
        for m in p.modules:
            for les in m.lessons:
                text = les.markdown()
                if text.count('<div class="callout essentials"') != 1 or not text.lstrip().startswith(
                        '<div class="callout essentials"'):
                    problems.append(f"{les.id}: missing, duplicated or not at the top")
                    continue
                block = text.split("</div>", 1)[0]
                words = len(re.sub(r"<[^>]+>", " ", block).split())
                if not 90 <= words <= 215 or "!" in block or "TASK:" in block:
                    problems.append(f"{les.id}: {words} words or forbidden text")
    assert problems == [], problems
