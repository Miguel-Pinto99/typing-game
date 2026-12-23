import pytest

from typing_game.game import (
    DURATIONS,
    WORDS_BY_DIFFICULTY,
    format_time_taken,
    parse_duration,
    pick_word,
    remaining_seconds,
)


@pytest.mark.parametrize("value", DURATIONS)
def test_parse_duration_accepts_listed_values(value):
    assert parse_duration(value) == int(value)


@pytest.mark.parametrize("value", ["", "0", "-10", "15", "10.5", "abc", " 10"])
def test_parse_duration_rejects_anything_else(value):
    assert parse_duration(value) is None


@pytest.mark.parametrize("difficulty", WORDS_BY_DIFFICULTY)
def test_pick_word_does_not_repeat_the_previous_word(difficulty):
    previous = WORDS_BY_DIFFICULTY[difficulty][0]
    for _ in range(500):
        word = pick_word(difficulty, previous)
        assert word in WORDS_BY_DIFFICULTY[difficulty]
        assert word != previous


def test_pick_word_rejects_unknown_difficulty():
    with pytest.raises(KeyError):
        pick_word("Impossible")


@pytest.mark.parametrize(("now", "left"), [(100, 10), (105.5, 4.5), (110, 0), (999, 0)])
def test_remaining_seconds(now, left):
    assert remaining_seconds(100, 10, now) == left


def test_format_time_taken_keeps_whole_minutes():
    assert format_time_taken(75.5) == "75.50s"
