# typing-game
A browser game, written in JavaScript, that measures how fast you type.

**Play it: https://dr-pintas.github.io/typing-game/**

[![CI](https://github.com/dr-pintas/typing-game/actions/workflows/ci.yml/badge.svg)](https://github.com/dr-pintas/typing-game/actions/workflows/ci.yml) [![CodeQL](https://github.com/dr-pintas/typing-game/actions/workflows/codeql.yml/badge.svg)](https://github.com/dr-pintas/typing-game/actions/workflows/codeql.yml) ![JavaScript](https://img.shields.io/badge/JavaScript-ES_modules-f7df1e?style=flat) ![Python 3.13](https://img.shields.io/badge/tests-Python_3.13-blue?style=flat) ![uv](https://img.shields.io/badge/uv-managed-de5fe9?style=flat) ![Ruff](https://img.shields.io/badge/lint-Ruff-d7ff64?style=flat) ![Biome](https://img.shields.io/badge/lint-Biome-60a5fa?style=flat)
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
- Runs entirely in the browser: no server, no account, no requests to other sites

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

In the single words mode no spaces are typed, so they are not counted. A personal best is replaced only by a higher WPM. If the browser blocks storage, bests last until the page is closed. The rules are in [rules.js](game/js/rules.js).

## 🧩 How it works
The game is plain HTML, CSS and JavaScript in [game](game), with no build step. GitHub Pages serves those files as they are.

```mermaid
flowchart LR
    P[Page<br>index.html] --> S[Screens<br>main.js]
    S --> R[Game rules<br>rules.js]
    S --> D[Words and sentences<br>data]
    S <--> L[Personal bests<br>browser storage]
```

## 🚀 Run it locally
You need Git and Python.

```bash
git clone https://github.com/dr-pintas/typing-game.git
cd typing-game
python -m http.server -d game 8000
```

Then open http://localhost:8000. Press Ctrl+C to stop.

## 🛠️ Development
[uv](https://docs.astral.sh/uv/) installs the tools, and [pre-commit](https://pre-commit.com) runs Biome, Ruff and mypy. The browser tests need Google Chrome, or set `BROWSER_CHANNEL=msedge` to use Edge. The rule tests need Node 24.

```bash
uv sync                                # install
uv run pre-commit run --all-files      # lint, format and types
node --test "tests/rules/*.test.js"    # game rules
uv run pytest                          # play the game in a browser
uv run pre-commit install              # run the checks on each commit
```

## ⚙️ CI/CD
| Workflow | What it does |
|---|---|
| CI | Lint and format, rule tests with full coverage, dependency audit, and the game played in Chrome |
| Pages | On `main`, runs CI and then publishes the `game` folder to GitHub Pages |
| Release | On a `v*` tag, runs CI and then creates a GitHub Release |
| CodeQL | Security analysis of JavaScript, Python and the workflows |
