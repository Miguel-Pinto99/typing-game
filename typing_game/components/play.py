import reflex as rx

from ..state import GameState
from .typing_surface import keys, typing_surface


def play_screen() -> rx.Component:
    return rx.fragment(
        typing_surface(
            game_id=GameState.game_id,
            prompts=GameState.prompts,
            seconds=GameState.seconds,
            wpm=GameState.wpm,
            accuracy=GameState.accuracy_text,
            on_progress=GameState.report_progress,
            on_finish=GameState.finish_game,
        ),
        rx.el.div(
            rx.el.button(
                "Restart (Esc)",
                type="button",
                on_click=GameState.start_game,
                class_name="button ghost",
            ),
            rx.el.button(
                "Change settings",
                type="button",
                on_click=GameState.show_settings,
                class_name="button ghost",
            ),
            class_name="actions",
        ),
        keys(on_escape=GameState.start_game),
    )
