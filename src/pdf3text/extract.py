from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

import fitz

from .layout import BBox, TextBox, LayoutConfig, layout_page
from .tricks import DEFAULT_TRICKS, apply_text_box_tricks


@dataclass(frozen=True)
class ExtractedPage:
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
    page: object,
    tricks: Sequence[str] = DEFAULT_TRICKS,
) -> Iterable[TextBox]:
    raw = page.get_text("rawdict", sort=False)
    for block in raw.get("blocks", []):
        for line in block.get("lines", []):
            boxes = [
                box
                for span in line.get("spans", [])
                for box in _char_boxes(span.get("chars", []))
            ]
            yield from apply_text_box_tricks(boxes, tricks)


def _page_line_fragments(
    page: object,
    tricks: Sequence[str] = DEFAULT_TRICKS,
) -> Iterable[TextBox]:
    raw = page.get_text("rawdict", sort=False)
    for block in raw.get("blocks", []):
        for line in block.get("lines", []):
            boxes = [
                box
                for span in line.get("spans", [])
                for box in _char_boxes(span.get("chars", []))
            ]
            boxes = apply_text_box_tricks(boxes, tricks)
            text = "".join(box.text for box in boxes).strip()
            if not text:
                continue
            bbox = line.get("bbox") or _boxes_bbox(boxes)
            if not bbox:
                continue
            yield TextBox(text=text, bbox=BBox(*bbox))


def _char_boxes(chars: list[dict[str, object]]) -> list[TextBox]:
    boxes: list[TextBox] = []
    for char in chars:
        text = char.get("c", "")
        bbox = char.get("bbox")
        if text and bbox:
            boxes.append(TextBox(text=text, bbox=BBox(*bbox)))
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
