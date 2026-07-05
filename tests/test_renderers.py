from types import SimpleNamespace

import pytest

from pdf3text import renderers


class FakeScreen:
    def __init__(self) -> None:
        self.background: tuple[str, int] | None = None

    def bkgd(self, char: str, attr: int) -> None:
        self.background = (char, attr)


def test_curses_cursor_hide_is_best_effort(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_curses = SimpleNamespace(
        error=RuntimeError,
        curs_set=lambda visibility: (_ for _ in ()).throw(RuntimeError()),
    )
    monkeypatch.setattr(renderers, "curses", fake_curses)

    renderers._hide_curses_cursor()


def test_curses_uses_terminal_default_colors(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[tuple[str, object]] = []

    def record(name: str, value: object = None) -> None:
        calls.append((name, value))

    fake_curses = SimpleNamespace(
        error=RuntimeError,
        start_color=lambda: record("start_color"),
        use_default_colors=lambda: record("use_default_colors"),
        init_pair=lambda pair, fg, bg: record("init_pair", (pair, fg, bg)),
        color_pair=lambda pair: 100 + pair,
    )
    screen = FakeScreen()
    monkeypatch.setattr(renderers, "curses", fake_curses)

    attr = renderers._configure_curses_colors(screen)

    assert attr == 101
    assert screen.background == (" ", 101)
    assert calls == [
        ("start_color", None),
        ("use_default_colors", None),
        ("init_pair", (1, -1, -1)),
    ]


def test_curses_color_setup_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    fake_curses = SimpleNamespace(
        error=RuntimeError,
        start_color=lambda: (_ for _ in ()).throw(RuntimeError()),
    )
    monkeypatch.setattr(renderers, "curses", fake_curses)

    assert renderers._configure_curses_colors(FakeScreen()) == 0
