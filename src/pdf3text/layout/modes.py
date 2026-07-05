"""The word/line strategy: the per-unit steps of the layout pipeline."""

from collections.abc import Callable
from dataclasses import dataclass

from .config import LayoutConfig, LayoutUnit
from .geometry import Run, TextBox
from .rows import grid_row_map, line_row_map
from .runs import line_runs, row_runs


@dataclass(frozen=True)
class LayoutMode:
    """The per-unit steps of the layout pipeline, resolved once from ``unit``.

    Every ``word`` vs ``line`` decision lives here, so the rest of the pipeline
    (size estimation, row painting) stays mode-agnostic. See ``MODES`` for the
    concrete word and line strategies.
    """

    # Assign rows to grid indices: absolute grid vs. gap-preserving accumulation.
    row_map: Callable[[list[list[TextBox]], float], dict[int, list[TextBox]]]
    # Group a row's glyphs into placeable runs: word segmentation vs. whole line.
    make_runs: Callable[[list[TextBox], float, LayoutConfig], list[Run]]
    # Run-spacing char width: measure it per glyph (word) or reuse the grid cell (line).
    measure_glyph_width: bool


MODES: dict[LayoutUnit, LayoutMode] = {
    "word": LayoutMode(
        row_map=grid_row_map,
        make_runs=row_runs,
        measure_glyph_width=True,
    ),
    "line": LayoutMode(
        row_map=line_row_map,
        make_runs=line_runs,
        measure_glyph_width=False,
    ),
}
