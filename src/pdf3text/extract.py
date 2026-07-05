from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import fitz

from .layout import BBox, LayoutConfig, TextBox, layout_page
from .tricks import DEFAULT_TRICKS, apply_text_box_tricks


@dataclass(frozen=True)
class ExtractedPage:
    """One laid-out page: its 1-based number, point dimensions, and text."""

    number: int
    width: float
    height: float
    text: str


def extract_pages(
    pdf_path: str | Path,
    pages: Iterable[int] | None = None,
    config: LayoutConfig | None = None,
    tricks: Sequence[str] = DEFAULT_TRICKS,
) -> list[ExtractedPage]:
    """Lay out the requested pages of a PDF into fixed-width text.

    ``pages`` is a set of zero-based indexes (all pages when None). The layout
    ``unit`` selects whether glyphs are placed individually or as line fragments.
    """
    config = config or LayoutConfig()
    tricks = tuple(tricks)
    doc = fitz.open(pdf_path)
    wanted = set(pages) if pages is not None else set(range(len(doc)))

    extracted: list[ExtractedPage] = []
    try:
        for zero_based in range(len(doc)):
            if zero_based not in wanted:
                continue
            page = doc[zero_based]
            source = _page_line_fragments if config.unit == "line" else _page_glyphs
            glyphs = list(source(page, tricks))
            text = layout_page(glyphs, page.rect.width, config)
            extracted.append(
                ExtractedPage(
                    number=zero_based + 1,
                    width=page.rect.width,
                    height=page.rect.height,
                    text=text,
                )
            )
    finally:
        doc.close()
    return extracted


def _page_glyphs(
    page: Any,
    tricks: Sequence[str] = DEFAULT_TRICKS,
) -> Iterable[TextBox]:
    """Yield individual glyph boxes for every line on the page (word mode)."""
    for line in _page_lines(page):
        yield from _line_glyph_boxes(line, tricks)


def _page_line_fragments(
    page: Any,
    tricks: Sequence[str] = DEFAULT_TRICKS,
) -> Iterable[TextBox]:
    """Yield one merged TextBox per raw PDF line (line mode)."""
    for line in _page_lines(page):
        boxes = _line_glyph_boxes(line, tricks)
        text = "".join(box.text for box in boxes).strip()
        if not text:
            continue
        bbox = line.get("bbox") or _boxes_bbox(boxes)
        if not bbox:
            continue
        yield TextBox(text=text, bbox=BBox(*bbox))


def _page_lines(page: Any) -> Iterable[dict[str, Any]]:
    """Yield every line dict from PyMuPDF's rawdict, in reading order."""
    raw = page.get_text("rawdict", sort=False)
    for block in raw.get("blocks", []):
        yield from block.get("lines", [])


def _line_glyph_boxes(line: dict[str, Any], tricks: Sequence[str]) -> list[TextBox]:
    """Collect one line's glyph boxes across its spans, with text tricks applied."""
    boxes = [box for span in line.get("spans", []) for box in _char_boxes(span.get("chars", []))]
    return apply_text_box_tricks(boxes, tricks)


def _char_boxes(chars: list[dict[str, object]]) -> list[TextBox]:
    boxes: list[TextBox] = []
    for char in chars:
        text = char.get("c", "")
        bbox = char.get("bbox")
        if isinstance(text, str) and text and isinstance(bbox, (list, tuple)) and len(bbox) == 4:
            x0, y0, x1, y1 = (float(value) for value in bbox)
            boxes.append(TextBox(text=text, bbox=BBox(x0, y0, x1, y1)))
    return boxes


def _boxes_bbox(boxes: list[TextBox]) -> tuple[float, float, float, float] | None:
    if not boxes:
        return None
    return (
        min(box.bbox.x0 for box in boxes),
        min(box.bbox.y0 for box in boxes),
        max(box.bbox.x1 for box in boxes),
        max(box.bbox.y1 for box in boxes),
    )
