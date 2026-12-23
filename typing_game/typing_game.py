import reflex as rx

from .components.header import header
from .components.play import play_screen
from .components.results import results_screen
from .components.settings import settings_screen
from .state import GameState


def index() -> rx.Component:
    return rx.el.div(
        header(),
        rx.el.main(
            rx.match(
                GameState.phase,
                ("playing", play_screen()),
                ("finished", results_screen()),
                settings_screen(),
            ),
        ),
        class_name="page",
    )


app = rx.App(stylesheets=["/styles.css"])
app.add_page(index, title="Typing Game", on_load=GameState.leave_unfinished_game)
