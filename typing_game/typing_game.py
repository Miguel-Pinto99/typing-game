import reflex as rx

from .components.game_form import game_form
from .components.header import header


def index() -> rx.Component:
    return rx.vstack(
        header(),
        game_form(),
        align="center",
    )


app = rx.App()
app.add_page(index, title="Typing Game")
