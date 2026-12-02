"""Word error rate helpers (lesson 17.8). Pure Python, always run."""

import pytest

from tool_labs.multimodal.wer import align, cer, corpus_wer, normalise, percentile, wer


def test_identical_text_has_zero_wer():
    assert wer("Open lesson four", "open lesson four") == 0


def test_one_substitution_in_five_words():
    assert wer("schedule a review for tomorrow", "schedule a review for tomorrow".replace("tomorrow", "borrow")) == 0.2


def test_counts_each_error_type():
    a = align(normalise("turn on the light"), normalise("turn the bright light now"))
    assert (a.substitutions, a.deletions, a.insertions) == (0, 1, 2)
    assert a.reference_length == 4


def test_wer_can_exceed_one():
    assert wer("yes", "yes yes yes") == 2.0


def test_empty_reference_is_not_a_divide_by_zero():
    assert wer("", "") == 0.0 and wer("", "noise") == 1.0


def test_normalisation_changes_the_score():
    assert wer("Dr. Rao's café", "dr raos cafe") > 0
    assert normalise("Café, Dr. Rao's!") == ["cafe", "dr", "rao's"]


def test_pooled_wer_weights_long_sentences_more_than_the_mean():
    pairs = [("a b", "a x"), ("a b c d e f g h i j", "a b c d e f g h i j")]
    assert corpus_wer(pairs) == pytest.approx(1 / 12)
    assert (wer(*pairs[0]) + wer(*pairs[1])) / 2 == pytest.approx(0.25)


def test_cer_is_finer_than_wer():
    assert cer("receive", "recieve") < 1 and wer("receive", "recieve") == 1.0


def test_percentile_nearest_rank():
    data = [10, 20, 30, 40, 50, 60, 70, 80, 90, 100]
    assert percentile(data, 50) == 50 and percentile(data, 95) == 100
