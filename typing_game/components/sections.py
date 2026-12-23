import reflex as rx

from ..game import DURATIONS, WORDS_BY_DIFFICULTY
from ..state import GameFormState

TITLE_STYLE = {
    "color": "white",
    "font_family": "Comic Sans MS",
    "border_radius": "10px",
    "background_color": "rgb(107,99,246)",
    "padding": "10px",
    "align": "center",
}


def render_warning_card(state: type[GameFormState]) -> rx.Component:
    return rx.card(
        rx.hstack(
            # Skip the mypy check: it takes the lazily loaded rx.icon for a module.
            rx.icon("triangle-alert", color="orange"),  # type: ignore[operator]
            rx.text(
                state.warning,
                color="orange",
                align="left",
                text_wrap="wrap",
            ),
            rx.icon(  # type: ignore[operator]
                tag="circle-x",
                color="orange",
                cursor="pointer",
                on_click=state.dismiss_warning,
            ),
            align="center",
            justify="between",
        ),
        border_width="1px",
        border_color="orange",
    )


def render_instructions_card() -> rx.Component:
    return rx.card(
        rx.text("Instructions", style=TITLE_STYLE),
        rx.divider(),
        rx.spacer(height="10px"),
        rx.list.ordered(
            rx.list.item("Enter the game difficulty."),
            rx.spacer(height="10px"),
            rx.list.item("Enter the duration for the game (in seconds)."),
            rx.spacer(height="10px"),
            rx.list.item("Click 'Start' to begin."),
            rx.spacer(height="10px"),
            rx.list.item(
                "Type the displayed word as quickly and accurately as possible."
            ),
            rx.spacer(height="10px"),
            rx.list.item("The game will end when the time is up."),
            rx.spacer(height="10px"),
            rx.list.item("Your performance will be displayed at the end of the game."),
            align="left",
            spacing="1",
            height="100%",
        ),
    )


def render_btns_card(state: type[GameFormState]) -> rx.Component:
    return rx.card(
        rx.hstack(
            rx.button(
                "Start",
                variant="solid",
                on_click=state.start_game,
                loading=state.game_doing,
            ),
            rx.button(
                "Reset",
                variant="solid",
                on_click=state.reset_game,
            ),
            align="center",
            justify="center",
        ),
        align="center",
        justify="between",
        width="15em",
    )


def render_time_text(state: type[GameFormState]) -> rx.Component:
    return rx.text(
        f"Time remaining: {state.remaining_time}",
        font_size="1.5em",
        color="gray",
    )


def render_words_card(state: type[GameFormState]) -> rx.Component:
    return rx.card(
        rx.grid(
            rx.text(
                state.word_to_write,
                spacing="1",
                font_size="3em",
                font_weight="bold",
                align="center",
                justify="center",
            ),
            rx.input(
                value=state.wrote_word,
                on_change=state.check_answer,
                disabled=~state.game_doing,
                placeholder="write here",
                text_align="center",
                font_size="2em",
                align="center",
            ),
            class_name="grid-rows-[repeat(2,50%)]",
            width="100%",
            justify="center",
            align="center",
            height="30em",
        ),
        height="27.5em",
        width="100%",
        justify="center",
        align="center",
    )


def render_options_card(state: type[GameFormState]) -> rx.Component:
    return rx.vstack(
        rx.card(
            rx.grid(
                rx.text("Difficulty"),
                rx.select(
                    list(WORDS_BY_DIFFICULTY),
                    value=state.difficulty,
                    on_change=state.set_difficulty,
                    disabled=state.game_doing,
                    width="10em",
                ),
                rx.text("Duration"),
                rx.select(
                    DURATIONS,
                    value=state.duration,
                    on_change=state.set_duration,
                    disabled=state.game_doing,
                    width="10em",
                ),
                class_name="grid-cols-[repeat(2,max-content)]",
                align="center",
                spacing="1",
            ),
            height="100%",
            width="15em",
        ),
    )


def render_results_card(results: rx.Var) -> rx.Component:
    return rx.card(
        rx.vstack(
            rx.text("Results"),
            rx.divider(),
            rx.data_list.root(
                rx.foreach(
                    results,
                    lambda item: rx.data_list.item(
                        rx.data_list.label(item["word"]),
                        rx.data_list.value(item["time_taken"]),
                    ),
                ),
                align="center",
                spacing="1",
            ),
        ),
        height="100%",
    )
