"""Game rules, kept free of Reflex so they can be tested on their own."""

import random

from .data.words import easy_words, hard_words, medium_words

WORDS_BY_DIFFICULTY = {
    "Easy": easy_words,
    "Medium": medium_words,
    "Hard": hard_words,
}
DURATIONS = ["10", "30", "60", "90", "120"]


def parse_duration(value: str) -> int | None:
    """Return the game length in seconds, or None if it is not one on offer."""
    # Skip values that are not on offer, because they come from the browser.
    return int(value) if value in DURATIONS else None


def pick_word(difficulty: str, previous: str = "") -> str:
    # Skip the previous word, so an accepted answer does not look ignored.
    return random.choice(
        [word for word in WORDS_BY_DIFFICULTY[difficulty] if word != previous]
    )


def remaining_seconds(start: float, duration: int, now: float) -> float:
    return round(max(0.0, start + duration - now), 1)


def format_time_taken(seconds: float) -> str:
    return f"{seconds:.2f}s"
