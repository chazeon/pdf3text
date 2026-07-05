"""Group glyphs into rows (vertical clustering) and index rows onto the grid."""

from statistics import median

from .config import LayoutConfig
from .geometry import TextBox, row_center


def cluster_rows(glyphs: list[TextBox], config: LayoutConfig) -> list[list[TextBox]]:
    """Greedily group vertically-sorted glyphs into rows by shared center-y."""
    heights: list[float] = []
    for glyph in glyphs:
        if glyph.bbox.height > 0:
            heights.append(glyph.bbox.height)

    tolerance = max(
        config.min_line_height / 2,
        median(heights or [config.min_line_height]) * config.row_tolerance,
    )

    rows: list[list[TextBox]] = []
    for glyph in sorted(glyphs, key=lambda g: g.bbox.cy):
        if rows and abs(glyph.bbox.cy - row_center(rows[-1])) <= tolerance:
            rows[-1].append(glyph)
        else:
            rows.append([glyph])
    return rows


def grid_row_map(rows: list[list[TextBox]], line_height: float) -> dict[int, list[TextBox]]:
    """Word mode: place each row at its absolute grid index from the top row.

    Rows that round to the same index merge, which keeps a fixed vertical grid.
    """
    row_map: dict[int, list[TextBox]] = {}
    first_y = min(row_center(row) for row in rows)
    for row in rows:
        row_index = max(0, round((row_center(row) - first_y) / line_height))
        row_map.setdefault(row_index, []).extend(row)
    return row_map


def line_row_map(rows: list[list[TextBox]], line_height: float) -> dict[int, list[TextBox]]:
    """Line mode: advance at least one index per row, preserving larger gaps.

    Unlike the grid map, adjacent rows never merge, so tightly-spaced table
    rows stay on distinct output lines.
    """
    row_map: dict[int, list[TextBox]] = {}
    row_index = -1
    previous_y: float | None = None
    for row in sorted(rows, key=row_center):
        center = row_center(row)
        if previous_y is None:
            row_index = 0
        else:
            row_index += max(1, round((center - previous_y) / line_height))
        row_map[row_index] = row
        previous_y = center
    return row_map
