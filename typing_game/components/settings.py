import reflex as rx

from ..game import DIFFICULTIES, DURATIONS, MODES
from ..state import GameState
from .typing_surface import keys


def _choice(
    legend: str,
    name: str,
    options: list[tuple[str, str]],
    selected: rx.Var[str],
    on_select,
) -> rx.Component:
    return rx.el.fieldset(
        rx.el.legend(legend),
        rx.el.div(
            *[
                rx.el.label(
                    rx.el.input(
                        type="radio",
                        name=name,
                        value=value,
                        checked=selected == value,
                        on_change=on_select,
                    ),
                    rx.el.span(label),
                )
                for value, label in options
            ],
            class_name="segments",
        ),
    )


def settings_screen() -> rx.Component:
    return rx.el.section(
        rx.el.p(
            "Type what you see before the time runs out.",
            class_name="lead",
        ),
        rx.el.form(
            _choice(
                "Mode",
                "mode",
                list(MODES.items()),
                GameState.mode,
                GameState.set_mode,
            ),
            _choice(
                "Difficulty",
                "difficulty",
                [(value, value) for value in DIFFICULTIES],
                GameState.difficulty,
                GameState.set_difficulty,
            ),
            _choice(
                "Duration in seconds",
                "duration",
                [(value, value) for value in DURATIONS],
                GameState.duration,
                GameState.set_duration,
            ),
            rx.el.p(GameState.best_text, class_name="best", id="best"),
            rx.el.button("Start", type="submit", id="start", class_name="button"),
            on_submit=GameState.start_game,
        ),
        rx.el.p(
            "Keyboard: Tab and arrow keys choose, Enter starts, Esc restarts a game.",
            class_name="hint",
        ),
        keys(focus_id="start"),
        class_name="panel",
        aria_label="Settings",
    )
