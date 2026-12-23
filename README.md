# typing-game
A browser game, written in Python, that measures how fast you type.

[![CI](https://github.com/Miguel-Pinto99/typing-game/actions/workflows/ci.yml/badge.svg)](https://github.com/Miguel-Pinto99/typing-game/actions/workflows/ci.yml) [![CodeQL](https://github.com/Miguel-Pinto99/typing-game/actions/workflows/codeql.yml/badge.svg)](https://github.com/Miguel-Pinto99/typing-game/actions/workflows/codeql.yml) ![Python 3.13](https://img.shields.io/badge/python-3.13-blue?style=flat) ![Reflex 0.12](https://img.shields.io/badge/Reflex-0.12-6b63f6?style=flat) ![uv](https://img.shields.io/badge/uv-managed-de5fe9?style=flat) ![Ruff](https://img.shields.io/badge/lint-Ruff-d7ff64?style=flat)
## 📝 Description
Type each word shown before the time runs out, then see how long each one took.


https://github.com/user-attachments/assets/f5adc3b6-4f86-4835-9fc8-51bdfaf0ffb0


## ✨ Features
- Three difficulty levels and five game durations (10 to 120 seconds)
- A new word as soon as you type the current one correctly
- Results table with the time taken for each word

```mermaid
flowchart LR
    B[Browser] <--> S[Reflex state<br>state.py]
    S --> G[Game rules<br>game.py]
    G --> W[Word lists<br>data/words.py]
```

## 🧰 Tools and Libraries
This project utilizes the following tools and libraries:

- **Reflex**: A framework for building reactive web applications. [Reflex Documentation](https://reflex.dev/docs)
- **UV**: A Python package and project manager. [UV Documentation](https://docs.astral.sh/uv/getting-started/installation/)
- **pre-commit**: A framework for managing and maintaining multi-language pre-commit hooks. [pre-commit Documentation](https://pre-commit.com)

## 🚀 Installation
You need Git and Python with `pip`. uv downloads Python 3.13 if you do not have it.

1. Clone the repository:
    ```bash
    git clone https://github.com/Miguel-Pinto99/typing-game.git
    ```
1. Install UV:
    ```bash
    pip install uv
    ```

1. Navigate to the project directory:
    ```bash
    cd typing-game
    ```
1. To start the app, use:
    ```bash
    uv run reflex run
    ```
    The first start downloads the packages and can take a few minutes. Then open http://localhost:3000. Press Ctrl+C to stop.

## 🎮 Usage
1. Choose the difficulty.
2. Choose the duration (in seconds).
3. Click 'Start' to begin.
4. Type the displayed word as quickly and accurately as possible.
5. The game will end when the time is up.
6. The time taken for each word is shown at the end of the game.

## 🛠️ Development
```bash
uv sync                              # install
uv run pytest                        # tests and coverage
uv run ruff check .                  # lint
uv run ruff format --check .         # formatting
uv run mypy                          # type check
uv run pre-commit install            # run the checks on each commit
```

## ⚙️ CI/CD
| Workflow | What it does |
|---|---|
| CI | Lint, types, tests with a coverage summary, frontend build, dependency audit |
| CodeQL | Security analysis on pushes to `main`, pull requests and weekly |
| Release | On a `v*` tag, runs CI and then creates a GitHub Release |
