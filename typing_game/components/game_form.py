import reflex as rx

from ..state import GameFormState
from .sections import (
    render_btns_card,
    render_instructions_card,
    render_options_card,
    render_results_card,
    render_time_text,
    render_warning_card,
    render_words_card,
)


def game_form() -> rx.Component:
    return rx.center(
        rx.vstack(
            rx.hstack(
                render_instructions_card(),
                render_words_card(GameFormState),
                rx.vstack(
                    render_options_card(GameFormState), render_btns_card(GameFormState)
                ),
                height="35em",
                spacing="1",
                align="center",
            ),
            rx.cond(
                GameFormState.game_doing,
                render_time_text(GameFormState),
            ),
            rx.cond(
                GameFormState.show_results,
                render_results_card(GameFormState.results),
            ),
            rx.cond(
                GameFormState.warning,
                render_warning_card(GameFormState),
            ),
            align="center",
        )
    )
