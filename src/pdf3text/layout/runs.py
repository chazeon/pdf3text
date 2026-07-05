"""Group a row's glyphs horizontally into runs — the units the grid places."""

from .config import LayoutConfig
from .geometry import BBox, Run, TextBox


def row_runs(glyphs: list[TextBox], natural_char_width: float, config: LayoutConfig) -> list[Run]:
    """Word mode: split a row into runs at literal spaces and wide bbox gaps.

    Each run records the blank count it wants ahead of it (``space_before``),
    inferred from the space glyphs or the gap that separated it from the last.
    """
    runs: list[Run] = []
    pending: list[TextBox] = []
    pending_spaces = 0
    space_width = 0.0
    previous: TextBox | None = None

    for glyph in glyphs:
        if glyph.text.isspace():
            if pending:
                runs.append(_make_run(pending, pending_spaces, preserve_space_position=False))
                pending = []
                pending_spaces = 0
                space_width = 0.0
            space_width += glyph.bbox.width
            pending_spaces = max(1, round(space_width / natural_char_width))
            previous = glyph
            continue
        if previous is not None and pending:
            gap = glyph.bbox.x0 - previous.bbox.x1
            if gap >= natural_char_width * config.space_gap_ratio:
                runs.append(_make_run(pending, pending_spaces, preserve_space_position=True))
                pending = []
                pending_spaces = max(1, round(gap / natural_char_width))
        pending.append(glyph)
        previous = glyph

    if pending:
        runs.append(_make_run(pending, pending_spaces, preserve_space_position=False))

    return runs


def line_runs(
    glyphs: list[TextBox],
    natural_char_width: float,
    config: LayoutConfig,
) -> list[Run]:
    """Line mode: each fragment is already a whole "word"; place it verbatim.

    ``natural_char_width``/``config`` are unused here, but the signature matches
    :func:`row_runs` so both satisfy ``_LayoutMode.make_runs``.
    """
    return [
        Run(text=g.text, bbox=g.bbox, preserve_space_position=True)
        for g in glyphs
        if g.text.strip()
    ]


def _make_run(glyphs: list[TextBox], space_before: int, preserve_space_position: bool) -> Run:
    """Merge adjacent glyphs into one run spanning their combined bbox."""
    text = "".join(g.text for g in glyphs)
    return Run(
        text=text,
        bbox=BBox(
            min(g.bbox.x0 for g in glyphs),
            min(g.bbox.y0 for g in glyphs),
            max(g.bbox.x1 for g in glyphs),
            max(g.bbox.y1 for g in glyphs),
        ),
        space_before=space_before,
        preserve_space_position=preserve_space_position,
    )
