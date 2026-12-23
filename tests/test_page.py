"""Play the game in a real browser, served under the sub-path it has online.

uv run pytest

BROWSER_CHANNEL chooses the installed browser (chrome, or msedge) and
SCREENSHOTS, a folder, keeps pictures of each screen.
"""

import os
import re
import threading
from collections.abc import Iterator
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from playwright.sync_api import (
    Browser,
    ConsoleMessage,
    Page,
    expect,
    sync_playwright,
)

GAME = Path(__file__).parent.parent / "game"
PREFIX = "/typing-game/"
CHANNEL = os.environ.get("BROWSER_CHANNEL", "chrome")
SCREENSHOTS = os.environ.get("SCREENSHOTS")
SIZES = {"desktop": (1280, 800), "phone": (390, 844)}
BLOCK_STORAGE = """
Object.defineProperty(window, "localStorage", {
    get() { throw new DOMException("blocked", "SecurityError"); },
});
"""


class SubPathHandler(SimpleHTTPRequestHandler):
    """Serve the game under the sub-path only, so a root address fails."""

    def send_head(self):
        if not self.path.startswith(PREFIX):
            self.send_error(404)
            return None
        self.path = self.path[len(PREFIX) - 1 :]
        return super().send_head()

    def log_message(self, format: str, *args: object) -> None:  # noqa: A002
        pass


# Windows can have the wrong type for .js in its registry.
SubPathHandler.extensions_map[".js"] = "text/javascript"


@pytest.fixture(scope="session")
def url() -> Iterator[str]:
    handler = partial(SubPathHandler, directory=str(GAME))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}{PREFIX}"
    server.shutdown()
    server.server_close()


@pytest.fixture(scope="session")
def browser() -> Iterator[Browser]:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=CHANNEL)
        yield browser
        browser.close()


@pytest.fixture(params=SIZES)
def size(request: pytest.FixtureRequest) -> str:
    return request.param


@pytest.fixture
def open_page(browser: Browser, url: str, size: str):
    """Open the game, and fail on console errors or requests to other places."""
    contexts = []
    problems: list[str] = []

    def on_console(message: ConsoleMessage) -> None:
        if message.type in ("error", "warning"):
            problems.append(message.text)

    def open_page(scheme: str = "light", script: str = "") -> Page:
        width, height = SIZES[size]
        context = browser.new_context(
            viewport={"width": width, "height": height},
            color_scheme=scheme,  # type: ignore[arg-type]
            reduced_motion="reduce",
        )
        contexts.append(context)
        if script:
            context.add_init_script(script)
        page = context.new_page()
        page.on("pageerror", lambda error: problems.append(str(error)))
        page.on("console", on_console)
        page.on(
            "request",
            lambda request: (
                None
                if request.url.startswith(url)
                else problems.append(f"request to {request.url}")
            ),
        )
        page.goto(url)
        expect(page.locator("#start")).to_be_focused()
        return page

    yield open_page
    for context in contexts:
        context.close()
    assert not problems


def shot(page: Page, name: str) -> None:
    if SCREENSHOTS:
        page.screenshot(path=Path(SCREENSHOTS) / f"{name}.png", full_page=True)


def check_fits(page: Page) -> None:
    width = page.evaluate("document.documentElement.scrollWidth")
    assert page.viewport_size is not None
    assert width <= page.viewport_size["width"], f"page is {width}px wide"


def choose(page: Page, name: str) -> None:
    page.get_by_role("radio", name=name, exact=True).check()


def prompt(page: Page) -> str:
    return page.locator("#prompt").get_attribute("data-prompt") or ""


def type_prompts(page: Page, count: int) -> None:
    for _ in range(count):
        text = prompt(page)
        page.keyboard.type(text, delay=40)
        expect(page.locator("#prompt")).not_to_have_attribute("data-prompt", text)


@pytest.mark.parametrize("scheme", ["light", "dark"])
def test_full_game(open_page, size, scheme):
    page = open_page(scheme)
    name = f"{size}-{scheme}"
    expect(page.locator("#best")).to_contain_text("No personal best yet")
    check_fits(page)
    shot(page, f"{name}-settings")

    choose(page, "10")
    page.locator("#start").press("Enter")
    expect(page.locator("#answer")).to_be_focused()
    expect(page.locator("#hint")).to_have_text("The clock starts with your first key")
    expect(page.locator("#time-left")).to_have_text("10s")
    type_prompts(page, 3)
    # One wrong letter, erased and typed again: marked, and counted against.
    text = prompt(page)
    page.keyboard.type("#")
    expect(page.locator(".letter.wrong")).to_have_count(1)
    page.keyboard.press("Backspace")
    page.keyboard.type(text[0])
    expect(page.locator(".letter.right")).to_have_count(1)
    expect(page.locator("#live-words")).to_have_text("3")
    expect(page.locator("#live-wpm")).not_to_have_text("0")
    expect(page.locator("#live-accuracy")).to_have_text(re.compile(r"^\d\d%$"))
    check_fits(page)
    shot(page, f"{name}-playing")

    expect(page.locator("#final-words")).to_have_text("3", timeout=15_000)
    expect(page.locator("#new-best")).to_be_visible()
    expect(page.locator("#final-accuracy")).to_have_text(re.compile(r"^\d\d%$"))
    expect(page.locator("#chart-line")).to_have_attribute("d", re.compile("^M0"))
    expect(page.locator("#slowest li")).to_have_count(3)
    expect(page.locator("#slowest li").first).to_contain_text("s per letter")
    best = page.locator("#result-best").inner_text()
    check_fits(page)
    shot(page, f"{name}-results")

    # Play again with Enter, then restart with Escape, without reloading.
    expect(page.locator("#results")).to_be_focused()
    page.wait_for_timeout(900)
    page.keyboard.press("Enter")
    expect(page.locator("#answer")).to_be_focused()
    type_prompts(page, 1)
    page.keyboard.press("Escape")
    expect(page.locator("#live-words")).to_have_text("0")
    expect(page.locator("#time-left")).to_have_text("10s")
    expect(page.locator("#answer")).to_be_focused()

    page.reload()
    choose(page, "10")
    expect(page.locator("#best")).to_have_text(best)


def test_keyboard_only_sentences(open_page, size):
    page = open_page()
    page.get_by_role("radio", name="Single words").focus()
    page.keyboard.press("ArrowRight")
    page.keyboard.press("Tab")
    page.keyboard.press("ArrowRight")
    page.keyboard.press("ArrowRight")
    expect(page.get_by_role("radio", name="Short sentences")).to_be_checked()
    expect(page.get_by_role("radio", name="Hard")).to_be_checked()
    page.keyboard.press("Enter")
    expect(page.locator("#answer")).to_be_focused()
    text = prompt(page)
    assert " " in text
    check_fits(page)
    type_prompts(page, 1)
    expect(page.locator("#live-words")).to_have_text(str(len(text.split())))


def test_game_without_a_finished_word(open_page, size):
    page = open_page()
    choose(page, "10")
    page.locator("#start").click()
    page.keyboard.type("#")
    expect(page.locator("#no-words")).to_be_visible(timeout=15_000)
    expect(page.locator("#final-accuracy")).to_have_text("0%")
    expect(page.locator("#new-best")).to_be_hidden()


def test_left_game_does_not_finish(open_page, size):
    page = open_page()
    choose(page, "10")
    page.locator("#start").click()
    page.keyboard.type("a")
    page.get_by_role("button", name="Change settings").click()
    expect(page.locator("#start")).to_be_focused()
    page.wait_for_timeout(11_000)
    expect(page.locator("#results")).to_be_hidden()
    expect(page.locator("#best")).to_contain_text("No personal best yet")


def test_theme_follows_the_system_until_chosen(open_page, size):
    page = open_page("dark")
    root = page.locator("html")
    expect(root).to_have_class("dark")
    page.get_by_role("button", name="Light theme").click()
    expect(root).not_to_have_class("dark")
    page.reload()
    expect(root).not_to_have_class("dark")
    expect(page.get_by_role("button", name="Dark theme")).to_be_visible()


def test_damaged_storage(open_page, size):
    page = open_page()
    page.evaluate("localStorage.setItem('typing-game-bests', '{broken')")
    page.reload()
    expect(page.locator("#best")).to_contain_text("No personal best yet")


def test_blocked_storage(open_page, size):
    page = open_page(script=BLOCK_STORAGE)
    page.get_by_role("button", name="Dark theme").click()
    expect(page.locator("html")).to_have_class("dark")
    choose(page, "10")
    page.locator("#start").click()
    type_prompts(page, 1)
    expect(page.locator("#new-best")).to_be_visible(timeout=15_000)
    # Kept while the page stays open.
    page.locator("#results").get_by_role("button", name="Change settings").click()
    expect(page.locator("#best")).to_contain_text("Personal best:")


def test_link_preview(open_page, size):
    page = open_page()
    expect(page).to_have_title("Typing Game")
    image = page.locator('meta[property="og:image"]').get_attribute("content")
    assert image == "https://dr-pintas.github.io/typing-game/preview.png"
    assert (GAME / "preview.png").stat().st_size < 1_000_000
