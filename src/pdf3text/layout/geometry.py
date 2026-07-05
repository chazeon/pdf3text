"""The layout vocabulary: bounding boxes, text boxes, runs, and page metrics."""

from dataclasses import dataclass
from statistics import median


@dataclass(frozen=True)
class BBox:
    """An axis-aligned bounding box in PDF points (y grows downward)."""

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
        """Vertical center, used to group glyphs into rows."""
        return (self.y0 + self.y1) / 2.0


@dataclass(frozen=True)
class TextBox:
    """A piece of text (one glyph or one line fragment) with its bbox."""

    text: str
    bbox: BBox


@dataclass(frozen=True)
class Run:
    """A contiguous chunk of text placed as a unit onto the character grid.

    ``space_before`` is the number of blank cells requested ahead of the run;
    ``preserve_space_position`` keeps the run anchored to its bbox column
    instead of collapsing that leading gap.
    """

    text: str
    bbox: BBox
    space_before: int = 0
    preserve_space_position: bool = False


@dataclass(frozen=True)
class PageMetrics:
    """The page's coordinate system: how a bbox x-point maps to a grid column.

    Computed once per page and shared by every row, so the mapping from PDF
    points to fixed-width columns lives in one place instead of being inlined.
    """

    origin_x: float  # x of the left-most glyph; column 0
    char_width: float  # PDF points per grid column
    natural_char_width: float  # per-glyph width used for run-spacing inference
    width: int  # grid width in columns

    def column_of(self, x: float) -> int:
        """Column that bbox x-coordinate ``x`` falls into, clamped to the grid."""
        return max(0, min(self.width - 1, int((x - self.origin_x) / self.char_width)))


def row_center(row: list[TextBox]) -> float:
    """Median vertical center of a row's glyphs, robust to outlier bboxes."""
    return median(g.bbox.cy for g in row)
