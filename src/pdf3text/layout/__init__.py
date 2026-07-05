"""Turn glyph bounding boxes into fixed-width, `pdftotext -layout`-style text.

The PDF library extracts glyph text and bboxes; everything here is our own
layout logic, split into a short pipeline that ``layout_page`` drives:

    metrics   estimate char width / line height        (metrics.py)
    cluster   group glyphs into rows                    (rows.py)
    map       index rows onto the character grid        (rows.py)
    segment   group each row's glyphs into runs         (runs.py)
    paint     place runs into fixed-width cells         (grid.py)

The word vs. line differences are isolated in ``modes.py``; ``config.py`` holds
the tunable knobs and ``geometry.py`` the shared vocabulary (BBox/TextBox/Run).
"""

from .config import LayoutConfig, LayoutUnit
from .geometry import BBox, PageMetrics, Run, TextBox, row_center
from .grid import RowBuffer
from .metrics import estimate_char_width, estimate_line_height, median_glyph_width
from .modes import MODES, LayoutMode
from .rows import cluster_rows
from .text import is_printable, trim_trailing_blank_lines

__all__ = [
    "BBox",
    "LayoutConfig",
    "LayoutUnit",
    "Run",
    "TextBox",
    "layout_page",
    "row_center",
]


def layout_page(
    glyphs: list[TextBox],
    page_width: float,
    config: LayoutConfig | None = None,
) -> str:
    """Return fixed-width text laid out from glyph bboxes.

    Filters to printable glyphs, estimates character/line size, clusters glyphs
    into rows mapped onto a grid, then paints each row into fixed-width cells.
    """
    config = config or LayoutConfig()
    mode = MODES[config.unit]
    visible = [g for g in glyphs if is_printable(g.text)]
    if not visible:
        return ""

    origin_x = min(g.bbox.x0 for g in visible)
    char_width = estimate_char_width(visible, page_width, config)
    natural_char_width = (
        median_glyph_width(visible, config) if mode.measure_glyph_width else char_width
    )
    rows = cluster_rows(visible, config)
    if not rows:
        return ""

    line_height = estimate_line_height(rows, config)
    row_map = mode.row_map(rows, line_height)

    width = config.columns or max(1, round(page_width / char_width))
    metrics = PageMetrics(
        origin_x=origin_x,
        char_width=char_width,
        natural_char_width=natural_char_width,
        width=width,
    )
    lines = [
        _render_row(row_map.get(index, []), metrics, mode, config)
        for index in range(max(row_map) + 1)
    ]
    return "\n".join(trim_trailing_blank_lines(lines))


def _render_row(
    row_glyphs: list[TextBox],
    metrics: PageMetrics,
    mode: LayoutMode,
    config: LayoutConfig,
) -> str:
    """Segment one row into runs and paint them onto a fresh grid line."""
    glyphs = sorted(row_glyphs, key=lambda g: (g.bbox.x0, g.bbox.y0))
    buffer = RowBuffer(metrics, config)
    for run in mode.make_runs(glyphs, metrics.natural_char_width, config):
        buffer.place(run)
    return buffer.render()
