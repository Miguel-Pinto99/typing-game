"""Game rules, kept free of Reflex so they can be tested on their own.

Scoring is defined here and nowhere else:

- correct characters: every character of the words or sentences finished, plus
  the correct start of the one being typed;
- WPM: correct characters / 5 / minutes since the first key (5 characters count
  as one word, the usual convention);
- accuracy: keys that matched the text / keys typed, as a percentage rounded
  down. A mistake still counts after it is erased. Backspace is not a key typed.
"""

import json
import math
import random

from .data.sentences import easy_sentences, hard_sentences, medium_sentences
from .data.words import easy_words, hard_words, medium_words

WORDS_BY_DIFFICULTY = {
    "Easy": easy_words,
    "Medium": medium_words,
    "Hard": hard_words,
}
SENTENCES_BY_DIFFICULTY = {
    "Easy": easy_sentences,
    "Medium": medium_sentences,
    "Hard": hard_sentences,
}
DIFFICULTIES = list(WORDS_BY_DIFFICULTY)
DURATIONS = ["10", "30", "60", "90", "120"]
MODES = {"words": "Single words", "sentences": "Short sentences"}

CHARS_PER_WORD = 5
# More than anyone can type in the longest game, so a game never runs out.
PROMPT_COUNTS = {"words": 500, "sentences": 80}
SLOWEST_COUNT = 5


def parse_duration(value: str) -> int | None:
    """Return the game length in seconds, or None if it is not one on offer."""
    # Skip values that are not on offer, because they come from the browser.
    return int(value) if value in DURATIONS else None


def pick_text(pool: list[str], previous: str = "") -> str:
    # Skip the previous text, so a finished one does not look ignored.
    return random.choice([text for text in pool if text != previous])


def make_prompts(mode: str, difficulty: str) -> list[str]:
    """Return the words or sentences of one game, in the order they are shown."""
    pools = WORDS_BY_DIFFICULTY if mode == "words" else SENTENCES_BY_DIFFICULTY
    pool = pools[difficulty]
    prompts: list[str] = []
    previous = ""
    for _ in range(PROMPT_COUNTS[mode]):
        previous = pick_text(pool, previous)
        prompts.append(previous)
    return prompts


def words_per_minute(correct_chars: int, seconds: float) -> int:
    # Count at least one second, so the first keys do not show absurd speeds.
    minutes = max(seconds, 1.0) / 60
    return round(correct_chars / CHARS_PER_WORD / minutes)


def accuracy(correct_keys: int, keys: int) -> int | None:
    """Return the accuracy in percent, or None when nothing was typed."""
    return 100 * correct_keys // keys if keys else None


def wpm_series(correct_chars_by_second: list[int]) -> list[int]:
    """Return the WPM reached at the end of each second of a game."""
    return [
        words_per_minute(chars, second)
        for second, chars in enumerate(correct_chars_by_second, start=1)
    ]


def slowest_words(
    timed_words: list[tuple[str, float]], count: int = SLOWEST_COUNT
) -> list[tuple[str, float]]:
    """Return the words that took the most time per letter, slowest first."""
    return sorted(timed_words, key=lambda item: item[1] / len(item[0]), reverse=True)[
        :count
    ]


def chart_path(values: list[int], width: int = 600, height: int = 160) -> str:
    """Return the SVG path of a line through the values, from zero at the bottom."""
    if not values:
        return ""
    top = max(*values, 1)
    # A single value is drawn as a flat line, because one point shows nothing.
    points = values * 2 if len(values) == 1 else values
    step = width / (len(points) - 1)
    return "M" + " L".join(
        f"{index * step:.1f} {height - value / top * height:.1f}"
        for index, value in enumerate(points)
    )


def format_time_taken(seconds: float) -> str:
    return f"{seconds:.2f}s"


def as_count(value: object, limit: int = 100_000) -> int:
    """Read a whole number sent by the browser, keeping it between 0 and limit."""
    if not isinstance(value, int | float) or not math.isfinite(value):
        return 0
    return int(min(max(value, 0), limit))


def best_key(mode: str, difficulty: str, duration: str) -> str:
    return f"{mode}|{difficulty}|{duration}"


def load_bests(stored: str) -> dict[str, dict[str, int]]:
    """Read the personal bests kept by the browser, dropping anything damaged."""
    try:
        data = json.loads(stored)
    except ValueError:
        return {}
    if not isinstance(data, dict):
        return {}
    return {
        key: {name: as_count(best[name]) for name in ("wpm", "accuracy")}
        for key, best in data.items()
        if isinstance(best, dict) and {"wpm", "accuracy"} <= best.keys()
    }


def record_best(stored: str, key: str, wpm: int, percent: int) -> str | None:
    """Return the new text to store if this game beat the best, else None."""
    bests = load_bests(stored)
    if wpm <= bests.get(key, {}).get("wpm", 0):
        return None
    bests[key] = {"wpm": wpm, "accuracy": percent}
    return json.dumps(bests)
