"""Estimate the page's character width and line height from glyph bboxes."""

from statistics import median

from .config import LayoutConfig
from .geometry import TextBox, row_center
from .text import display_width


def estimate_char_width(glyphs: list[TextBox], page_width: float, config: LayoutConfig) -> float:
    """PDF points per grid column: derived from the column count, or the glyphs."""
    if config.columns:
        return max(config.min_char_width, page_width / config.columns * config.char_scale)

    return median_glyph_width(glyphs, config) * 1.35 * config.char_scale


def median_glyph_width(glyphs: list[TextBox], config: LayoutConfig) -> float:
    """Typical per-character bbox width, ignoring spaces and zero-width glyphs."""
    widths: list[float] = []
    for glyph in glyphs:
        if glyph.bbox.width <= 0 or glyph.text.isspace():
            continue
        visible_text = glyph.text.replace(" ", "")
        widths.append(glyph.bbox.width / max(1, display_width(visible_text)))

    if not widths:
        return config.min_char_width
    return max(config.min_char_width, median(widths))


def estimate_line_height(rows: list[list[TextBox]], config: LayoutConfig) -> float:
    """Typical vertical distance between rows, used to index rows onto the grid.

    Prefers the median of *local* gaps (small ones between body lines) so a few
    large section breaks don't inflate the estimate; falls back to glyph height.
    """
    centers = sorted(row_center(row) for row in rows)
    gaps: list[float] = []
    for current, next_center in zip(centers, centers[1:]):
        if next_center > current:
            gaps.append(next_center - current)

    widest_gap = max(gaps or [0])
    local_gaps: list[float] = []
    for gap in gaps:
        if gap <= widest_gap / 2 or gap < 30:
            local_gaps.append(gap)

    if local_gaps:
        return max(config.min_line_height, median(local_gaps) * config.line_scale)

    heights: list[float] = []
    for row in rows:
        for glyph in row:
            if glyph.bbox.height > 0:
                heights.append(glyph.bbox.height)

    if not heights:
        return config.min_line_height
    return max(config.min_line_height, median(heights) * 1.25 * config.line_scale)
