import curses
import sys
from collections.abc import Sequence
from typing import Any

from .extract import ExtractedPage


def pages_to_text(pages: Sequence[ExtractedPage]) -> str:
    return "\f\n".join(page.text for page in pages)


def render_plain(pages: Sequence[ExtractedPage]) -> None:
    sys.stdout.write(pages_to_text(pages))
    if pages:
        sys.stdout.write("\n")


def render_rich(pages: Sequence[ExtractedPage]) -> None:
    try:
        from rich.console import Console
        from rich.text import Text
    except ImportError as exc:
        raise SystemExit("Install rich with: uv sync --extra render") from exc

    console = Console()
    for page in pages:
        console.rule(f"page {page.number}")
        console.print(Text(page.text), soft_wrap=False)


def render_curses(pages: Sequence[ExtractedPage]) -> None:
    text = pages_to_text(pages).splitlines()

    def run(stdscr: curses.window) -> None:
        _hide_curses_cursor()
        attr = _configure_curses_colors(stdscr)
        offset_y = 0
        offset_x = 0
        while True:
            stdscr.erase()
            height, width = stdscr.getmaxyx()
            for screen_y, line in enumerate(text[offset_y : offset_y + height - 1]):
                stdscr.addnstr(screen_y, 0, line[offset_x:], max(0, width - 1), attr)
            stdscr.addnstr(height - 1, 0, "q quit | arrows scroll", max(0, width - 1), attr)
            key = stdscr.getch()
            if key in (ord("q"), 27):
                break
            if key == curses.KEY_DOWN:
                offset_y = min(max(0, len(text) - 1), offset_y + 1)
            elif key == curses.KEY_UP:
                offset_y = max(0, offset_y - 1)
            elif key == curses.KEY_RIGHT:
                offset_x += 4
            elif key == curses.KEY_LEFT:
                offset_x = max(0, offset_x - 4)

    curses.wrapper(run)


def _hide_curses_cursor() -> None:
    try:
        curses.curs_set(0)
    except curses.error:
        pass


def _configure_curses_colors(stdscr: Any) -> int:
    try:
        curses.start_color()
        curses.use_default_colors()
        curses.init_pair(1, -1, -1)
        attr = curses.color_pair(1)
        stdscr.bkgd(" ", attr)
        return attr
    except curses.error:
        return 0


def render_blessed(pages: Sequence[ExtractedPage]) -> None:
    try:
        from blessed import Terminal
    except ImportError as exc:
        raise SystemExit("Install blessed with: uv sync --extra render") from exc

    term = Terminal()
    lines = pages_to_text(pages).splitlines()
    offset_y = 0
    offset_x = 0
    with term.fullscreen(), term.cbreak(), term.hidden_cursor():
        while True:
            print(term.home + term.clear, end="")
            for row, line in enumerate(lines[offset_y : offset_y + term.height - 1]):
                print(term.move_yx(row, 0) + line[offset_x : offset_x + term.width], end="")
            print(term.move_yx(term.height - 1, 0) + "q quit | arrows scroll", end="", flush=True)
            key = term.inkey()
            if key in ("q", "\x1b"):
                break
            if key.name == "KEY_DOWN":
                offset_y = min(max(0, len(lines) - 1), offset_y + 1)
            elif key.name == "KEY_UP":
                offset_y = max(0, offset_y - 1)
            elif key.name == "KEY_RIGHT":
                offset_x += 4
            elif key.name == "KEY_LEFT":
                offset_x = max(0, offset_x - 4)


def render_asciimatics(pages: Sequence[ExtractedPage]) -> None:
    try:
        from asciimatics.screen import Screen
    except ImportError as exc:
        raise SystemExit("Install asciimatics with: uv sync --extra render") from exc

    lines = pages_to_text(pages).splitlines()

    def run(screen: Any) -> None:
        offset_y = 0
        offset_x = 0
        while True:
            screen.clear()
            for row, line in enumerate(lines[offset_y : offset_y + screen.height - 1]):
                screen.print_at(line[offset_x : offset_x + screen.width], 0, row)
            screen.print_at("q quit | arrows scroll", 0, screen.height - 1)
            event = screen.get_key()
            if event in (ord("q"), 27):
                break
            if event == Screen.KEY_DOWN:
                offset_y = min(max(0, len(lines) - 1), offset_y + 1)
            elif event == Screen.KEY_UP:
                offset_y = max(0, offset_y - 1)
            elif event == Screen.KEY_RIGHT:
                offset_x += 4
            elif event == Screen.KEY_LEFT:
                offset_x = max(0, offset_x - 4)
            screen.refresh()

    Screen.wrapper(run)


def render_textual(pages: Sequence[ExtractedPage]) -> None:
    try:
        from textual.app import App, ComposeResult
        from textual.containers import VerticalScroll
        from textual.widgets import Static
    except ImportError as exc:
        raise SystemExit("Install textual with: uv sync --extra render") from exc

    text = pages_to_text(pages)

    class PdfTextApp(App[None]):
        CSS = """
        Screen { background: $surface; }
        VerticalScroll { width: 100%; height: 100%; }
        Static { width: auto; padding: 0 1; }
        """
        BINDINGS = [("q", "quit", "Quit")]

        def compose(self) -> ComposeResult:
            with VerticalScroll():
                yield Static(text)

    PdfTextApp().run()
