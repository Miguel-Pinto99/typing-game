from typing_game.components.play import play_screen
from typing_game.components.results import results_screen
from typing_game.typing_game import index


def test_pages_build():
    assert "Typing Game" in str(index())
    assert "TypingSurface" in str(play_screen())
    assert "Play again" in str(results_screen())
