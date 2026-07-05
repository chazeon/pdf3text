"""Small pure text helpers shared across the layout pipeline."""

from unicodedata import combining, east_asian_width


def is_printable(text: str) -> bool:
    """True if every character is printable (no control chars or DEL)."""
    return bool(text) and all(ch >= " " and ch not in "\x7f" for ch in text)


def display_width(text: str) -> int:
    """Terminal cell width of ``text``: 2 for wide/fullwidth glyphs, 0 for marks."""
    width = 0
    for ch in text:
        if combining(ch):
            continue
        if east_asian_width(ch) in "WF":
            width += 2
        else:
            width += 1
    return width


def trim_trailing_blank_lines(lines: list[str]) -> list[str]:
    """Drop blank lines from the end so pages don't end in a run of whitespace."""
    end = len(lines)
    while end > 0 and not lines[end - 1].strip():
        end -= 1
    return lines[:end]
