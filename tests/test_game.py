import json
from itertools import pairwise

import pytest

from typing_game.game import (
    DIFFICULTIES,
    DURATIONS,
    MODES,
    PROMPT_COUNTS,
    SENTENCES_BY_DIFFICULTY,
    WORDS_BY_DIFFICULTY,
    accuracy,
    as_count,
    chart_path,
    format_time_taken,
    load_bests,
    make_prompts,
    parse_duration,
    record_best,
    slowest_words,
    words_per_minute,
    wpm_series,
)


@pytest.mark.parametrize("value", DURATIONS)
def test_parse_duration_accepts_listed_values(value):
    assert parse_duration(value) == int(value)


@pytest.mark.parametrize("value", ["", "0", "-10", "15", "10.5", "abc", " 10"])
def test_parse_duration_rejects_anything_else(value):
    assert parse_duration(value) is None


@pytest.mark.parametrize("difficulty", DIFFICULTIES)
@pytest.mark.parametrize("mode", MODES)
def test_prompts_come_from_the_pool_without_repeating_in_a_row(mode, difficulty):
    pools = WORDS_BY_DIFFICULTY if mode == "words" else SENTENCES_BY_DIFFICULTY
    prompts = make_prompts(mode, difficulty)
    assert len(prompts) == PROMPT_COUNTS[mode]
    assert set(prompts) <= set(pools[difficulty])
    assert all(first != second for first, second in pairwise(prompts))


def test_make_prompts_rejects_unknown_difficulty():
    with pytest.raises(KeyError):
        make_prompts("words", "Impossible")


@pytest.mark.parametrize("difficulty", DIFFICULTIES)
def test_sentences_use_only_keys_on_every_keyboard(difficulty):
    for sentence in SENTENCES_BY_DIFFICULTY[difficulty]:
        assert sentence.isascii()
        assert not {"'", '"'} & set(sentence)
        assert sentence == " ".join(sentence.split())


@pytest.mark.parametrize(
    ("chars", "seconds", "wpm"),
    # 5 correct characters are one word; under a second counts as one second.
    [(0, 30, 0), (250, 60, 50), (100, 30, 40), (13, 10, 16), (5, 0.1, 60)],
)
def test_words_per_minute(chars, seconds, wpm):
    assert words_per_minute(chars, seconds) == wpm


@pytest.mark.parametrize(
    ("correct", "keys", "percent"),
    [(0, 0, None), (0, 4, 0), (10, 10, 100), (199, 200, 99)],
)
def test_accuracy_only_shows_100_without_mistakes(correct, keys, percent):
    assert accuracy(correct, keys) == percent


def test_wpm_series_is_the_average_at_the_end_of_each_second():
    assert wpm_series([5, 10, 10]) == [60, 60, 40]
    assert wpm_series([]) == []


def test_slowest_words_are_ordered_by_time_per_letter():
    words = [("cat", 0.6), ("umbrella", 1.2), ("ox", 0.8)]
    assert slowest_words(words, count=2) == [("ox", 0.8), ("cat", 0.6)]


@pytest.mark.parametrize(
    ("values", "path"),
    [
        ([], ""),
        ([0, 0], "M0.0 160.0 L600.0 160.0"),
        ([10], "M0.0 0.0 L600.0 0.0"),
        ([0, 5, 10], "M0.0 160.0 L300.0 80.0 L600.0 0.0"),
    ],
)
def test_chart_path(values, path):
    assert chart_path(values) == path


def test_format_time_taken_keeps_whole_minutes():
    assert format_time_taken(75.5) == "75.50s"


@pytest.mark.parametrize(
    ("value", "count"),
    [(3, 3), (2.9, 2), (-1, 0), (10**9, 100), ("7", 0), (None, 0), (float("nan"), 0)],
)
def test_as_count_does_not_trust_the_browser(value, count):
    assert as_count(value, 100) == count


@pytest.mark.parametrize("stored", ["", "{}", "{broken", "[1]", '{"k": 3}'])
def test_missing_or_damaged_bests_read_as_none(stored):
    assert load_bests(stored) == {}


def test_record_best_keeps_one_best_per_setting():
    first = record_best("{}", "words|Easy|10", 30, 90)
    assert first is not None
    assert record_best(first, "words|Easy|10", 30, 100) is None
    assert record_best(first, "words|Easy|10", 29, 100) is None
    second = record_best(first, "words|Hard|10", 12, 80)
    assert second is not None
    assert json.loads(second) == {
        "words|Easy|10": {"wpm": 30, "accuracy": 90},
        "words|Hard|10": {"wpm": 12, "accuracy": 80},
    }


def test_a_game_without_a_correct_key_is_not_a_best():
    assert record_best("{}", "words|Easy|10", 0, 0) is None
