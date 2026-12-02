import contextlib
import io

import httpx
import pytest

import rag_eval

# Fill these from your own baseline run of rag_eval.py, not from the lab text.
BASELINE = {"lessons": 148, "hit@5": 0.82, "fragment_rate": 0.10}


@pytest.fixture(scope="module")
def run() -> dict:
    with httpx.Client(base_url=rag_eval.BASE, timeout=60) as client:
        with contextlib.redirect_stdout(io.StringIO()):
            return rag_eval.main(client)


def test_index_is_complete(run):
    index = run["retrieval"]["index"]
    assert index["chunk_words"] == 120, f"chunking changed: {index}"
    assert index["lessons"] >= BASELINE["lessons"], f"lessons missing from index: {index}"


def test_every_area_is_findable(run):
    areas: dict[str, float] = {}
    for row in run["rows"]:
        area = row["slices"][0]
        areas[area] = areas.get(area, 0) + row["hit@5"]
    dead = sorted(a for a, hits in areas.items() if hits == 0)
    assert not dead, f"areas with no hits: {dead}"


def test_overall_hit_rate_holds(run):
    assert run["retrieval"]["hit@5"] >= BASELINE["hit@5"] - 0.06


def test_answers_are_faithful(run):
    gen = run["generation"]
    assert gen["faithfulness"] >= 0.9, f"faithfulness {gen['faithfulness']}: {gen['unfaithful']}"


def test_answerable_questions_are_not_refused(run):
    assert run["generation"]["refused"] <= 1


def test_answers_are_not_fragments(run):
    assert run["generation"]["fragment_rate"] <= BASELINE["fragment_rate"] + 0.15
