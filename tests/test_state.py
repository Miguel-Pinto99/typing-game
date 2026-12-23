import pytest

from typing_game.state import GameState


def make_state():
    # Keep the flag, because Reflex refuses to build a state by hand without it.
    return GameState(_reflex_internal_init=True)  # type: ignore[call-arg]


@pytest.fixture
def state():
    return make_state()


def start(state, duration="10"):
    GameState.set_duration.fn(state, duration)
    GameState.start_game.fn(state)


def report(state, **values):
    """What the browser sends at the end of a game."""
    return {
        "gameId": state.game_id,
        "correctChars": 25,
        "keys": 30,
        "correctKeys": 27,
        "words": [["cat", 600], ["ox", 800]],
        "timeline": [5] * 5 + [25] * 5,
        **values,
    }


def test_start_uses_the_settings(state):
    GameState.set_mode.fn(state, "sentences")
    GameState.set_difficulty.fn(state, "Hard")
    start(state, "60")
    assert state.phase == "playing"
    assert state.seconds == 60
    assert " " in state.prompts[0]


def test_settings_that_are_not_on_offer_are_ignored(state):
    GameState.set_mode.fn(state, "other")
    GameState.set_difficulty.fn(state, "Other")
    GameState.set_duration.fn(state, "-5")
    assert (state.mode, state.difficulty, state.duration) == ("words", "Easy", "30")


def test_progress_updates_the_live_scores(state):
    start(state)
    GameState.report_progress.fn(state, report(state, millis=5000))
    assert (state.wpm, state.accuracy_text) == (60, "90%")


def test_finish_shows_the_results_and_saves_the_best(state):
    start(state)
    assert "No personal best" in state.best_text
    GameState.finish_game.fn(state, report(state))
    assert state.phase == "finished"
    assert (state.wpm, state.accuracy_text, state.words_done) == (30, "90%", 2)
    assert state.slowest[0] == {"word": "ox", "time_taken": "0.40s"}
    assert [row["word"] for row in state.all_words] == ["cat", "ox"]
    assert state.chart.startswith("M0.0 ")
    assert state.chart_top == 60
    assert state.new_best
    assert state.best_text == "Personal best: 30 WPM, 90% accuracy"


def test_a_slower_game_keeps_the_best(state):
    start(state)
    GameState.finish_game.fn(state, report(state))
    start(state)
    GameState.finish_game.fn(state, report(state, correctChars=5))
    assert not state.new_best
    assert "30 WPM" in state.best_text


def test_a_game_with_nothing_typed(state):
    start(state)
    GameState.finish_game.fn(
        state,
        report(
            state, correctChars=0, keys=0, correctKeys=0, words=[], timeline=[0] * 10
        ),
    )
    assert (state.wpm, state.accuracy_text, state.words_done) == (0, "-", 0)
    assert not state.new_best


def test_reports_of_a_restarted_or_left_game_are_ignored(state):
    start(state)
    old = report(state, millis=5000)
    start(state)
    GameState.report_progress.fn(state, old)
    GameState.finish_game.fn(state, old)
    assert (state.phase, state.wpm) == ("playing", 0)
    late = report(state)
    GameState.show_settings.fn(state)
    GameState.finish_game.fn(state, late)
    assert state.phase == "settings"


def test_a_game_finishes_only_once(state):
    start(state)
    GameState.finish_game.fn(state, report(state))
    GameState.finish_game.fn(state, report(state, correctChars=500))
    assert state.wpm == 30


def test_two_tabs_do_not_share_a_game(state):
    other = make_state()
    start(state)
    start(other)
    GameState.finish_game.fn(state, report(state))
    assert other.phase == "playing"


def test_reload_drops_a_game_in_play_but_keeps_results(state):
    start(state)
    GameState.leave_unfinished_game.fn(state)
    assert state.phase == "settings"
    start(state)
    GameState.finish_game.fn(state, report(state))
    GameState.leave_unfinished_game.fn(state)
    assert state.phase == "finished"
