from ..layout import BBox, TextBox


SPACING_TO_COMBINING = {
    "\u02da": "\u030a",  # ring above, as in Angstrom table headers
}


def normalize_diacritics(boxes: list[TextBox]) -> list[TextBox]:
    normalized: list[TextBox] = []
    ate_overlay = False

    for box in boxes:
        mark = SPACING_TO_COMBINING.get(box.text)
        if mark and normalized and _x_overlap(normalized[-1].bbox, box.bbox):
            previous = normalized[-1]
            normalized[-1] = TextBox(previous.text + mark, _union(previous.bbox, box.bbox))
            ate_overlay = True
            continue

        if (
            ate_overlay
            and box.text.isspace()
            and normalized
            and box.bbox.x1 <= normalized[-1].bbox.x1
        ):
            ate_overlay = False
            continue

        normalized.append(box)
        ate_overlay = False

    return normalized


def _x_overlap(a: BBox, b: BBox) -> bool:
    return min(a.x1, b.x1) > max(a.x0, b.x0)


def _union(a: BBox, b: BBox) -> BBox:
    return BBox(
        min(a.x0, b.x0),
        min(a.y0, b.y0),
        max(a.x1, b.x1),
        max(a.y1, b.y1),
    )
