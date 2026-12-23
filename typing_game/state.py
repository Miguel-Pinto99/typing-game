import asyncio
from time import time

import reflex as rx

from .game import (
    WORDS_BY_DIFFICULTY,
    format_time_taken,
    parse_duration,
    pick_word,
    remaining_seconds,
)


class GameFormState(rx.State):
    difficulty: rx.Field[str] = rx.field("")
    duration: rx.Field[str] = rx.field("")
    remaining_time: rx.Field[float] = rx.field(0)

    game_doing: rx.Field[bool] = rx.field(False)
    warning: rx.Field[str] = rx.field("")
    word_to_write: rx.Field[str] = rx.field("")
    wrote_word: rx.Field[str] = rx.field("")
    results: rx.Field[list[dict[str, str]]] = rx.field(default_factory=list)
    show_results: rx.Field[bool] = rx.field(False)

    _duration_seconds: int = 0
    _start_time: float = 0
    _word_start_time: float = 0

    @rx.event
    def set_difficulty(self, value: str):
        self.difficulty = value

    @rx.event
    def set_duration(self, value: str):
        self.duration = value

    @rx.event
    def dismiss_warning(self):
        self.warning = ""

    @rx.event
    def reset_game(self):
        self.reset()

    @rx.event
    def start_game(self):
        if self.game_doing:
            return
        duration = parse_duration(self.duration)
        if duration is None or self.difficulty not in WORDS_BY_DIFFICULTY:
            self.warning = "Fill all the inputs"
            return
        self.warning = ""
        self.results = []
        self.show_results = False
        self.wrote_word = ""
        self.word_to_write = pick_word(self.difficulty)
        self.game_doing = True
        self._duration_seconds = duration
        self._start_time = self._word_start_time = time()
        self.remaining_time = duration
        return type(self).update_time

    @rx.event
    def check_answer(self, value: str):
        # Skip keystrokes that arrive after the game ended or was reset.
        if not self.game_doing:
            return
        now = time()
        if not remaining_seconds(self._start_time, self._duration_seconds, now):
            self.end_game()
            return
        self.wrote_word = value
        if value != self.word_to_write:
            return
        # Send the typed word before clearing it, or the input box keeps it: the
        # browser ignores a value that goes from "" back to "" in one update.
        yield
        self.results.append(
            {
                "word": value,
                "time_taken": format_time_taken(now - self._word_start_time),
            }
        )
        self.wrote_word = ""
        self.word_to_write = pick_word(self.difficulty, previous=value)
        self._word_start_time = now

    @rx.event
    def end_game(self):
        self.wrote_word = ""
        self.remaining_time = 0
        self.game_doing = False
        self.show_results = True

    @rx.event(background=True)
    async def update_time(self):
        async with self:
            start_time = self._start_time
        while True:
            async with self:
                # Stop a timer left behind by Reset or by a new game.
                if not self.game_doing or self._start_time != start_time:
                    return
                self.remaining_time = remaining_seconds(
                    start_time, self._duration_seconds, time()
                )
                if not self.remaining_time:
                    self.end_game()
                    return
            await asyncio.sleep(0.1)
