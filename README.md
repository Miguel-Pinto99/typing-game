# typing-game
A browser game, written in Python, that measures how fast you type.

[![CI](https://github.com/Miguel-Pinto99/typing-game/actions/workflows/ci.yml/badge.svg)](https://github.com/Miguel-Pinto99/typing-game/actions/workflows/ci.yml) [![CodeQL](https://github.com/Miguel-Pinto99/typing-game/actions/workflows/codeql.yml/badge.svg)](https://github.com/Miguel-Pinto99/typing-game/actions/workflows/codeql.yml) ![Python 3.13](https://img.shields.io/badge/python-3.13-blue?style=flat) ![Reflex 0.12](https://img.shields.io/badge/Reflex-0.12-6b63f6?style=flat) ![uv](https://img.shields.io/badge/uv-managed-de5fe9?style=flat) ![Ruff](https://img.shields.io/badge/lint-Ruff-d7ff64?style=flat)
## 📝 Description
Type single words or short sentences before the time runs out, then see your speed, accuracy and slowest words.


https://github.com/user-attachments/assets/f5adc3b6-4f86-4835-9fc8-51bdfaf0ffb0


![A sentence being typed, with the time left, words per minute, accuracy and words done above it](docs/screenshot.png)

The video above shows the earlier design.

## ✨ Features
- Single words or short sentences, three difficulty levels and five durations (10 to 120 seconds)
- Each letter is marked right or wrong as you type, next to live WPM, accuracy and a countdown
- End screen with WPM, accuracy, words done, a chart over time and the slowest words
- Personal best for each mode, difficulty and duration, kept in your browser
- Keyboard only if you like, light and dark theme, works on a phone

## 🎮 Usage
1. Choose the mode, difficulty and duration with Tab and the arrow keys, or click them.
2. Press Enter to start. The clock starts with your first key.
3. Type what you see. A word or sentence moves on once it is typed exactly.
4. Press Esc to restart during a game, and Enter to play again after it.

## 📏 Scoring
| Score | How it is counted |
|---|---|
| Correct characters | All finished words or sentences, plus the correct start of the current one |
| WPM | Correct characters / 5 / minutes since the first key |
| Accuracy | Keys that matched the text / keys typed, rounded down. Backspace is not counted, and an erased mistake still counts |
| Slowest words | The five with the most time per letter |

In the single words mode no spaces are typed, so they are not counted. A personal best is replaced only by a higher WPM. The rules are in [game.py](typing_game/game.py).

## 🧩 How it works
The browser runs the clock and colours the letters, so typing does not wait for the server. It reports counts, and the Python code works out the scores.

```mermaid
flowchart LR
    I[Typing box<br>typing_surface.jsx] <-->|counts and scores| S[Reflex state<br>state.py]
    P[Screens<br>components] <--> S
    S --> G[Game rules<br>game.py]
    G --> D[Words and sentences<br>data]
    S <--> L[Personal bests<br>browser storage]
```

## 🚀 Installation
You need Git and Python with `pip`. uv downloads Python 3.13 if you do not have it.

```bash
git clone https://github.com/Miguel-Pinto99/typing-game.git
cd typing-game
pip install uv
uv run reflex run
```

The first start downloads the packages and can take a few minutes. Then open http://localhost:3000. Press Ctrl+C to stop.

With Docker instead, then open http://localhost:8000:

```bash
docker build -t typing-game .
docker run --rm -p 8000:8000 typing-game
```

## 🛠️ Development
Built with [Reflex](https://reflex.dev/docs), [uv](https://docs.astral.sh/uv/) and [pre-commit](https://pre-commit.com).

```bash
uv sync --group e2e                  # install
uv run pytest                        # tests and coverage
uv run ruff check .                  # lint
uv run ruff format --check .         # formatting
uv run mypy                          # type check
uv run pre-commit install            # run the checks on each commit
```

The browser test needs the app running and Google Chrome. Set `BROWSER_CHANNEL=msedge` to use Edge.

```bash
uv run --group e2e python tests/smoke.py
```

## ⚙️ CI/CD
| Workflow | What it does |
|---|---|
| CI | Lint, types, tests with a coverage summary, frontend build, dependency audit, and a game played in the Docker image |
| CI, on `main` and `v*` tags | After all of the above, publishes the image to `ghcr.io/miguel-pinto99/typing-game`. A tag also creates a GitHub Release |
| CodeQL | Security analysis on pushes to `main`, pull requests and weekly |
