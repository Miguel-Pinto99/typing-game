"""Reflex wrappers of the browser code in assets/typing_surface.jsx."""

import reflex as rx

LIBRARY = "$/public/typing_surface.jsx"


# The event handlers skip the mypy check: it cannot read the event specs Reflex
# takes between the brackets.
class TypingSurface(rx.Component):
    library = LIBRARY
    tag = "TypingSurface"

    game_id: rx.Var[int]
    prompts: rx.Var[list[str]]
    seconds: rx.Var[int]
    wpm: rx.Var[int]
    accuracy: rx.Var[str]

    on_progress: rx.EventHandler[rx.event.passthrough_event_spec(dict)]  # type: ignore[type-arg, valid-type]
    on_finish: rx.EventHandler[rx.event.passthrough_event_spec(dict)]  # type: ignore[type-arg, valid-type]


class Keys(rx.Component):
    """Keyboard shortcuts, and the element to focus when a screen appears."""

    library = LIBRARY
    tag = "Keys"

    focus_id: rx.Var[str]
    focus_key: rx.Var[int]

    on_escape: rx.EventHandler[rx.event.no_args_event_spec]  # type: ignore[type-arg, valid-type]
    on_enter: rx.EventHandler[rx.event.no_args_event_spec]  # type: ignore[type-arg, valid-type]


typing_surface = TypingSurface.create
keys = Keys.create
