import asyncio

import pytest

from typing_game import state as state_module
from typing_game.state import GameFormState


class Clock:
    now = 1000.0

    def __call__(self):
        return self.now


class LockedState:
    """Stand in for the locking proxy that a background handler receives."""

    def __init__(self, state):
        object.__setattr__(self, "_state", state)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *error):
        return None

    def __getattr__(self, name):
        return getattr(self._state, name)

    def __setattr__(self, name, value):
        setattr(self._state, name, value)


@pytest.fixture
def clock(monkeypatch):
    clock = Clock()
    monkeypatch.setattr(state_module, "time", clock)
    return clock


@pytest.fixture
def state():
    # Keep the flag, because Reflex refuses to build a state by hand without it.
    return GameFormState(_reflex_internal_init=True)  # type: ignore[call-arg]


def type_word(state, value):
    """Run the handler and return the input box content at each update sent."""
    updates = [state.wrote_word for _ in GameFormState.check_answer.fn(state, value)]
    return [*updates, state.wrote_word]


def start(state, difficulty="Easy", duration="10"):
    GameFormState.set_difficulty.fn(state, difficulty)
    GameFormState.set_duration.fn(state, duration)
    GameFormState.start_game.fn(state)


def run_timer(state):
    asyncio.run(GameFormState.update_time.fn(LockedState(state)))


@pytest.mark.parametrize(
    ("difficulty", "duration"),
    [("", "10"), ("Easy", ""), ("Easy", "abc"), ("Easy", "-5"), ("Other", "10")],
)
def test_invalid_input_shows_a_warning(state, clock, difficulty, duration):
    start(state, difficulty, duration)
    assert not state.game_doing
    assert state.warning


def test_right_word_is_scored_and_replaced(state, clock):
    start(state)
    first_word = state.word_to_write
    clock.now += 1.5
    assert type_word(state, first_word) == [first_word, ""]
    assert state.results == [{"word": first_word, "time_taken": "1.50s"}]
    assert state.word_to_write != first_word


def test_typing_after_the_time_is_up_ends_the_game(state, clock):
    start(state)
    clock.now += 11
    type_word(state, state.word_to_write)
    assert not state.game_doing
    assert state.show_results
    assert state.results == []


def test_late_keystroke_after_reset_is_ignored(state, clock):
    start(state)
    GameFormState.reset_game.fn(state)
    type_word(state, "car")
    assert not state.show_results
    assert state.wrote_word == ""


def test_timer_ends_the_game_when_the_time_is_up(state, clock):
    start(state)
    clock.now += 10
    run_timer(state)
    assert state.show_results
    assert not state.game_doing


def test_timer_of_a_previous_game_stops(state, clock, monkeypatch):
    async def start_another_game(_seconds):
        GameFormState.reset_game.fn(state)
        clock.now += 1
        start(state)

    start(state)
    monkeypatch.setattr(state_module.asyncio, "sleep", start_another_game)
    run_timer(state)
    assert state.game_doing
