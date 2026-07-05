"""The character grid: place runs into a fixed-width line, left to right."""

from unicodedata import combining

from .config import LayoutConfig
from .geometry import PageMetrics, Run
from .text import display_width, is_printable


class RowBuffer:
    """One output line under construction: fixed-width cells plus a cursor.

    Runs are placed left to right via :meth:`place`. The cursor (last written
    column and last run's right edge) enforces the invariant that a run never
    overwrites or steps behind the previous one, so callers do no bookkeeping.
    """

    def __init__(self, metrics: PageMetrics, config: LayoutConfig) -> None:
        self._metrics = metrics
        self._config = config
        self._cells = [" "] * metrics.width
        self._last_x1: float | None = None  # right edge of the last run, in points
        self._last_col = -1  # last cell written into

    def place(self, run: Run) -> None:
        """Position ``run`` on the line and advance the cursor past it."""
        col = self._start_col(run)
        col = self._paint(run, col)
        self._last_x1 = max(self._last_x1 or run.bbox.x1, run.bbox.x1)
        self._last_col = max(self._last_col, col - 1)

    def render(self) -> str:
        """The finished line, with trailing blank cells stripped."""
        return "".join(self._cells).rstrip()

    def _start_col(self, run: Run) -> int:
        """Choose ``run``'s start column, reconciling bbox position vs. spacing."""
        metrics, last_col = self._metrics, self._last_col
        # Ideal column straight from the bbox, clamped to the grid.
        col = metrics.column_of(run.bbox.x0)

        # A run carrying a requested space count wants that many blanks after the
        # previous run. Collapse a modest bbox gap to that count, but let a run
        # that insists on its position (or sits far right) keep the wider of the two.
        if run.space_before:
            collapsed_col = min(metrics.width - 1, last_col + run.space_before + 1)
            if not run.preserve_space_position and col - last_col - 1 <= 8:
                col = collapsed_col
            else:
                col = max(col, collapsed_col)

        # Force at least one blank cell when the bbox gap reads as a space.
        if self._last_x1 is not None:
            gap = run.bbox.x0 - self._last_x1
            if (
                gap >= metrics.natural_char_width * self._config.space_gap_ratio
                and col <= last_col + 1
            ):
                col = min(metrics.width - 1, last_col + 2)

        # Never step onto or behind the previous run.
        return max(col, min(metrics.width - 1, last_col + 1))

    def _paint(self, run: Run, col: int) -> int:
        """Write ``run``'s glyphs from ``col``; return the column past the run."""
        cells, width = self._cells, self._metrics.width
        for ch in run.text:
            if not is_printable(ch):
                continue
            if combining(ch):
                # Combining marks attach to the previous cell rather than take one.
                if col > 0:
                    cells[col - 1] += ch
                continue
            ch_width = display_width(ch)
            col = _next_free_cell(cells, col, ch_width)
            if col + ch_width > width:
                break
            cells[col] = ch
            for offset in range(1, ch_width):
                cells[col + offset] = ""  # wide glyph: keep its trailing cell(s) empty
            col += ch_width
        return col


def _next_free_cell(cells: list[str], col: int, width: int) -> int:
    """First column at or after ``col`` with ``width`` empty cells available."""
    while col + width <= len(cells) and any(cell != " " for cell in cells[col : col + width]):
        col += 1
    return col
