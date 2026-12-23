import reflex as rx


def header() -> rx.Component:
    return rx.el.header(
        rx.el.h1(
            rx.el.span("T", class_name="keycap", aria_hidden="true"),
            "Typing Game",
            class_name="brand",
        ),
        rx.el.button(
            rx.color_mode_cond("Dark theme", "Light theme"),
            type="button",
            on_click=rx.toggle_color_mode,
            class_name="button ghost",
        ),
        class_name="header",
    )
