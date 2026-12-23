"""Play a game in a real browser against a running app.

    uv run reflex run                     # in one terminal
    uv run --group e2e python tests/smoke.py

APP_URL, BROWSER_CHANNEL (chrome or msedge) and SCREENSHOTS (a folder) are
optional. pytest does not collect this file, because it needs the app running.
"""

import os
import re
from pathlib import Path

from playwright.sync_api import ConsoleMessage, Page, expect, sync_playwright

URL = os.environ.get("APP_URL", "http://localhost:3000")
CHANNEL = os.environ.get("BROWSER_CHANNEL", "chrome")
SCREENSHOTS = os.environ.get("SCREENSHOTS")
SIZES = {"desktop": (1280, 800), "phone": (390, 844)}


def shot(page: Page, name: str) -> None:
    if SCREENSHOTS:
        page.screenshot(path=Path(SCREENSHOTS) / f"{name}.png", full_page=True)


def prompt(page: Page) -> str:
    return page.locator(".prompt").get_attribute("data-prompt") or ""


def type_prompts(page: Page, count: int) -> None:
    for _ in range(count):
        text = prompt(page)
        page.keyboard.type(text, delay=40)
        expect(page.locator(".prompt")).not_to_have_attribute("data-prompt", text)


def check_fits(page: Page) -> None:
    width = page.evaluate("document.documentElement.scrollWidth")
    assert page.viewport_size is not None
    assert width <= page.viewport_size["width"], f"page is {width}px wide"


def watch_console(page: Page) -> list[str]:
    """Collect the errors and warnings of the page from now on."""
    errors: list[str] = []

    def on_console(message: ConsoleMessage) -> None:
        if message.type in ("error", "warning"):
            errors.append(message.text)

    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("console", on_console)
    return errors


def play(page: Page, size: str) -> None:
    page.goto(URL)
    expect(page.locator("#best")).to_contain_text("No personal best yet")
    expect(page.locator("#start")).to_be_focused()
    check_fits(page)
    shot(page, f"{size}-settings")

    page.get_by_role("radio", name="10", exact=True).click()
    expect(page.get_by_role("radio", name="10", exact=True)).to_be_checked()
    page.locator("#start").press("Enter")
    expect(page.locator("#answer")).to_be_focused()
    expect(page.locator("#time-left")).to_have_text("10s")
    type_prompts(page, 3)
    # One wrong letter, erased and typed again: coloured, and counted against.
    text = prompt(page)
    page.keyboard.type("#")
    expect(page.locator(".letter.wrong")).to_have_count(1)
    page.keyboard.press("Backspace")
    page.keyboard.type(text[0])
    expect(page.locator(".letter.right")).to_have_count(1)
    expect(page.locator("#live-words")).to_have_text("3")
    expect(page.locator("#live-wpm")).not_to_have_text("0")
    check_fits(page)
    shot(page, f"{size}-playing")

    expect(page.locator("#final-words")).to_have_text("3", timeout=15_000)
    expect(page.locator("#new-best")).to_be_visible()
    expect(page.locator("#final-accuracy")).not_to_have_text("100%")
    expect(page.locator(".chart path")).to_have_attribute("d", re.compile("^M0"))
    best = page.locator("#best").inner_text()
    check_fits(page)
    shot(page, f"{size}-results")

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
    page.get_by_role("radio", name="10", exact=True).click()
    expect(page.locator("#best")).to_have_text(best)


def main() -> None:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel=CHANNEL)
        for size, (width, height) in SIZES.items():
            for scheme in ("light", "dark"):
                context = browser.new_context(
                    viewport={"width": width, "height": height},
                    color_scheme=scheme,  # type: ignore[arg-type]
                    reduced_motion="reduce",
                )
                page = context.new_page()
                errors = watch_console(page)
                play(page, f"{size}-{scheme}")
                assert not errors, errors
                print(f"ok: {size}, {scheme}")
                context.close()
        browser.close()


if __name__ == "__main__":
    main()
