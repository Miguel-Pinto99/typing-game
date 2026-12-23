import reflex as rx

from .game import (
    DIFFICULTIES,
    MODES,
    accuracy,
    as_count,
    best_key,
    chart_path,
    format_time_taken,
    load_bests,
    make_prompts,
    parse_duration,
    record_best,
    slowest_words,
    words_per_minute,
    wpm_series,
)


class GameState(rx.State):
    """One game per browser tab.

    The browser runs the clock and colours the letters, so typing never waits for
    the server. It reports counts, and the scores are worked out here.
    """

    mode: rx.Field[str] = rx.field("words")
    difficulty: rx.Field[str] = rx.field("Easy")
    duration: rx.Field[str] = rx.field("30")

    # One of "settings", "playing" or "finished".
    phase: rx.Field[str] = rx.field("settings")
    game_id: rx.Field[int] = rx.field(0)
    prompts: rx.Field[list[str]] = rx.field(default_factory=list)
    seconds: rx.Field[int] = rx.field(0)

    wpm: rx.Field[int] = rx.field(0)
    accuracy_text: rx.Field[str] = rx.field("-")
    words_done: rx.Field[int] = rx.field(0)
    slowest: rx.Field[list[dict[str, str]]] = rx.field(default_factory=list)
    all_words: rx.Field[list[dict[str, str]]] = rx.field(default_factory=list)
    chart: rx.Field[str] = rx.field("")
    chart_top: rx.Field[int] = rx.field(0)
    new_best: rx.Field[bool] = rx.field(False)

    bests: str = rx.LocalStorage("{}", name="typing-game-bests", sync=True)

    @rx.var
    def best_text(self) -> str:
        key = best_key(self.mode, self.difficulty, self.duration)
        best = load_bests(self.bests).get(key)
        if best is None:
            return "No personal best yet for these settings"
        return f"Personal best: {best['wpm']} WPM, {best['accuracy']}% accuracy"

    # The setters skip values that are not on offer: they come from the browser.
    @rx.event
    def set_mode(self, value: str):
        if value in MODES:
            self.mode = value

    @rx.event
    def set_difficulty(self, value: str):
        if value in DIFFICULTIES:
            self.difficulty = value

    @rx.event
    def set_duration(self, value: str):
        if parse_duration(value) is not None:
            self.duration = value

    @rx.event
    def start_game(self):
        """Start a game with the current settings, replacing any game in play."""
        self.game_id += 1
        self.prompts = make_prompts(self.mode, self.difficulty)
        self.seconds = parse_duration(self.duration) or 0
        self.wpm = self.words_done = self.chart_top = 0
        self.accuracy_text = "-"
        self.slowest = []
        self.all_words = []
        self.chart = ""
        self.new_best = False
        self.phase = "playing"

    @rx.event
    def show_settings(self):
        self.phase = "settings"
        self.prompts = []

    @rx.event
    def leave_unfinished_game(self):
        # A reloaded page has lost the clock and the typed text of a game in play.
        if self.phase == "playing":
            self.phase = "settings"
            self.prompts = []

    def _is_current(self, report: dict) -> bool:
        # Skip reports from a game that was restarted or has already finished.
        return self.phase == "playing" and report.get("gameId") == self.game_id

    def _score(self, report: dict, seconds: float):
        self.wpm = words_per_minute(as_count(report.get("correctChars")), seconds)
        keys = as_count(report.get("keys"))
        percent = accuracy(min(as_count(report.get("correctKeys")), keys), keys)
        self.accuracy_text = "-" if percent is None else f"{percent}%"
        return percent

    @rx.event
    def report_progress(self, report: dict):
        if self._is_current(report):
            millis = as_count(report.get("millis"), self.seconds * 1000)
            self._score(report, millis / 1000)

    @rx.event
    def finish_game(self, report: dict):
        if not self._is_current(report):
            return
        percent = self._score(report, self.seconds)
        timed = [
            (str(word), float(as_count(millis, self.seconds * 1000)) / 1000)
            for word, millis in report.get("words", [])
            if word
        ]
        self.words_done = len(timed)
        self.all_words = [_row(item) for item in timed]
        self.slowest = [
            _row((word, seconds / len(word))) for word, seconds in slowest_words(timed)
        ]
        series = wpm_series(
            [as_count(n) for n in report.get("timeline", [])][: self.seconds]
        )
        self.chart = chart_path(series)
        self.chart_top = max(series, default=0)
        stored = record_best(
            self.bests,
            best_key(self.mode, self.difficulty, self.duration),
            self.wpm,
            percent or 0,
        )
        if stored is not None:
            self.bests = stored
            self.new_best = True
        self.prompts = []
        self.phase = "finished"


def _row(item: tuple[str, float]) -> dict[str, str]:
    return {"word": item[0], "time_taken": format_time_taken(item[1])}
