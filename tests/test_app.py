from typing_game.typing_game import index


def test_page_builds():
    assert "Typing Game" in str(index())
