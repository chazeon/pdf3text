"""Layout configuration: the knobs that steer glyph-to-grid placement."""

from dataclasses import dataclass
from typing import Literal

LayoutUnit = Literal["word", "line"]


@dataclass(frozen=True)
class LayoutConfig:
    """Knobs controlling how bboxes are mapped onto the character grid."""

    # Fixed grid width in characters; None derives width from the page instead.
    columns: int | None = 120
    # Multipliers to loosen/tighten inferred horizontal and vertical spacing.
    char_scale: float = 1.0
    line_scale: float = 1.0
    # Fraction of glyph height within which glyphs count as the same row.
    row_tolerance: float = 0.55
    # Bbox gap (as a fraction of char width) that reads as a space between runs.
    space_gap_ratio: float = 0.45
    # "word": place per-word runs; "line": place whole raw line fragments.
    unit: LayoutUnit = "word"
    # Floors that keep width/height estimates from collapsing to zero.
    min_char_width: float = 2.5
    min_line_height: float = 4.0
