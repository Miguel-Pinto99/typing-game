import reflex as rx

from ..state import GameState
from .typing_surface import keys


def _stat(label: str, value: rx.Var, element_id: str) -> rx.Component:
    return rx.el.div(rx.el.dt(label), rx.el.dd(value, id=element_id), class_name="stat")


def _word_list(rows: rx.Var, class_name: str) -> rx.Component:
    return rx.el.ol(
        rx.foreach(
            rows,
            lambda row: rx.el.li(
                rx.el.span(row["word"]), rx.el.span(row["time_taken"])
            ),
        ),
        class_name=class_name,
    )


def _chart() -> rx.Component:
    return rx.el.figure(
        rx.el.figcaption("Average WPM so far, second by second"),
        rx.el.div(
            rx.el.span(GameState.chart_top, " WPM"),
            rx.el.span("0"),
            class_name="axis-y",
        ),
        rx.el.svg(
            rx.el.svg.path(d=GameState.chart),
            view_box="0 0 600 160",
            preserve_aspect_ratio="none",
            role="img",
            aria_label="Line chart of words per minute during the game",
        ),
        rx.el.div(
            rx.el.span("start"),
            rx.el.span(GameState.seconds, "s"),
            class_name="axis-x",
        ),
        class_name="chart",
    )


def results_screen() -> rx.Component:
    return rx.el.section(
        rx.el.h2("Time is up"),
        rx.cond(
            GameState.new_best,
            rx.el.p("New personal best!", class_name="badge", id="new-best"),
        ),
        rx.el.dl(
            _stat("WPM", GameState.wpm, "final-wpm"),
            _stat("Accuracy", GameState.accuracy_text, "final-accuracy"),
            _stat("Words done", GameState.words_done, "final-words"),
            class_name="stats",
        ),
        rx.el.p(GameState.best_text, class_name="best", id="best"),
        rx.el.div(
            rx.el.button(
                "Play again (Enter)",
                type="button",
                on_click=GameState.start_game,
                class_name="button",
                id="again",
            ),
            rx.el.button(
                "Change settings",
                type="button",
                on_click=GameState.show_settings,
                class_name="button ghost",
            ),
            class_name="actions",
        ),
        _chart(),
        rx.cond(
            GameState.words_done > 0,
            rx.fragment(
                rx.el.h3("Slowest words, by time per letter"),
                _word_list(GameState.slowest, "words-list"),
                rx.el.details(
                    rx.el.summary("Every word and its time"),
                    _word_list(GameState.all_words, "words-list all"),
                ),
            ),
            rx.el.p("No word was finished this time.", class_name="hint"),
        ),
        keys(
            focus_id="results",
            focus_key=GameState.game_id,
            on_enter=GameState.start_game,
            on_escape=GameState.start_game,
        ),
        class_name="panel results",
        id="results",
        tab_index=-1,
        aria_label="Results",
    )
