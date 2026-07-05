from dataclasses import dataclass
from statistics import median
from typing import Literal
from unicodedata import combining, east_asian_width


LayoutUnit = Literal["word", "line"]


@dataclass(frozen=True)
class BBox:
    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def width(self) -> float:
        return max(0.0, self.x1 - self.x0)

    @property
    def height(self) -> float:
        return max(0.0, self.y1 - self.y0)

    @property
    def cy(self) -> float:
        return (self.y0 + self.y1) / 2.0


@dataclass(frozen=True)
class TextBox:
    text: str
    bbox: BBox


@dataclass(frozen=True)
class Run:
    text: str
    bbox: BBox
    space_before: int = 0
    preserve_space_position: bool = False


@dataclass(frozen=True)
class LayoutConfig:
    columns: int | None = 120
    char_scale: float = 1.0
    line_scale: float = 1.0
    row_tolerance: float = 0.55
    space_gap_ratio: float = 0.45
    unit: LayoutUnit = "word"
    min_char_width: float = 2.5
    min_line_height: float = 4.0


def layout_page(
    glyphs: list[TextBox],
    page_width: float,
    config: LayoutConfig | None = None,
) -> str:
    """Return fixed-width text from glyph bboxes.

    The PDF library has already done parsing. Everything below is our layout:
    row clustering, column selection, conflict handling, and whitespace.
    """

    config = config or LayoutConfig()
    visible = [g for g in glyphs if _is_printable(g.text)]
    if not visible:
        return ""

    origin_x = min(g.bbox.x0 for g in visible)
    char_width = _estimate_char_width(visible, page_width, config)
    natural_char_width = _median_glyph_width(visible, config) if config.unit == "word" else char_width
    rows = _cluster_rows(visible, config)
    if not rows:
        return ""

    line_height = _estimate_line_height(rows, config)
    row_map = _line_row_map(rows, line_height) if config.unit == "line" else _grid_row_map(rows, line_height)

    width = config.columns or max(1, round(page_width / char_width))
    lines: list[str] = []
    for index in range(max(row_map) + 1):
        row_glyphs = sorted(row_map.get(index, []), key=lambda g: (g.bbox.x0, g.bbox.y0))
        cells = [" "] * width
        last_x1: float | None = None
        last_col = -1
        runs = (
            _line_runs(row_glyphs)
            if config.unit == "line"
            else _row_runs(row_glyphs, natural_char_width, config)
        )
        for run in runs:
            col = max(0, min(width - 1, int((run.bbox.x0 - origin_x) / char_width)))
            if run.space_before:
                collapsed_col = min(width - 1, last_col + run.space_before + 1)
                if not run.preserve_space_position and col - last_col - 1 <= 8:
                    col = collapsed_col
                else:
                    col = max(col, collapsed_col)
            if last_x1 is not None:
                gap = run.bbox.x0 - last_x1
                if gap >= natural_char_width * config.space_gap_ratio and col <= last_col + 1:
                    col = min(width - 1, last_col + 2)
            col = max(col, min(width - 1, last_col + 1))
            for ch in run.text:
                if not _is_printable(ch):
                    continue
                if combining(ch):
                    if col > 0:
                        cells[col - 1] += ch
                    continue
                ch_width = _display_width(ch)
                col = _next_free_cells(cells, col, ch_width)
                if col + ch_width > width:
                    break
                cells[col] = ch
                for offset in range(1, ch_width):
                    cells[col + offset] = ""
                col += ch_width
            last_x1 = max(last_x1 or run.bbox.x1, run.bbox.x1)
            last_col = max(last_col, col - 1)
        lines.append("".join(cells).rstrip())

    return "\n".join(_trim_trailing_blank_lines(lines))


def row_center(row: list[TextBox]) -> float:
    return median(g.bbox.cy for g in row)


def _grid_row_map(rows: list[list[TextBox]], line_height: float) -> dict[int, list[TextBox]]:
    row_map: dict[int, list[TextBox]] = {}
    first_y = min(row_center(row) for row in rows)
    for row in rows:
        row_index = max(0, round((row_center(row) - first_y) / line_height))
        row_map.setdefault(row_index, []).extend(row)
    return row_map


def _line_row_map(rows: list[list[TextBox]], line_height: float) -> dict[int, list[TextBox]]:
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


def _estimate_char_width(glyphs: list[TextBox], page_width: float, config: LayoutConfig) -> float:
    if config.columns:
        return max(config.min_char_width, page_width / config.columns * config.char_scale)

    return _median_glyph_width(glyphs, config) * 1.35 * config.char_scale


def _median_glyph_width(glyphs: list[TextBox], config: LayoutConfig) -> float:
    widths: list[float] = []
    for glyph in glyphs:
        if glyph.bbox.width <= 0 or glyph.text.isspace():
            continue
        visible_text = glyph.text.replace(" ", "")
        widths.append(glyph.bbox.width / max(1, _display_width(visible_text)))

    if not widths:
        return config.min_char_width
    return max(config.min_char_width, median(widths))


def _estimate_line_height(rows: list[list[TextBox]], config: LayoutConfig) -> float:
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


def _cluster_rows(glyphs: list[TextBox], config: LayoutConfig) -> list[list[TextBox]]:
    heights: list[float] = []
    for glyph in glyphs:
        if glyph.bbox.height > 0:
            heights.append(glyph.bbox.height)

    tolerance = max(config.min_line_height / 2, median(heights or [config.min_line_height]) * config.row_tolerance)

    rows: list[list[TextBox]] = []
    for glyph in sorted(glyphs, key=lambda g: g.bbox.cy):
        if rows and abs(glyph.bbox.cy - row_center(rows[-1])) <= tolerance:
            rows[-1].append(glyph)
        else:
            rows.append([glyph])
    return rows


def _row_runs(glyphs: list[TextBox], natural_char_width: float, config: LayoutConfig) -> list[Run]:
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


def _line_runs(glyphs: list[TextBox]) -> list[Run]:
    return [Run(text=g.text, bbox=g.bbox, preserve_space_position=True) for g in glyphs if g.text.strip()]


def _make_run(glyphs: list[TextBox], space_before: int, preserve_space_position: bool) -> Run:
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


def _next_free_cells(cells: list[str], col: int, width: int) -> int:
    while col + width <= len(cells) and any(
        cell != " " for cell in cells[col : col + width]
    ):
        col += 1
    return col


def _is_printable(text: str) -> bool:
    return bool(text) and all(ch >= " " and ch not in "\x7f" for ch in text)


def _display_width(text: str) -> int:
    width = 0
    for ch in text:
        if combining(ch):
            continue
        if east_asian_width(ch) in "WF":
            width += 2
        else:
            width += 1
    return width


def _trim_trailing_blank_lines(lines: list[str]) -> list[str]:
    end = len(lines)
    while end > 0 and not lines[end - 1].strip():
        end -= 1
    return lines[:end]
