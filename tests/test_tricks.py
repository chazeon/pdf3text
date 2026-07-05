from pdf3text.layout import BBox, TextBox
from pdf3text.tricks import apply_text_box_tricks


def box(text: str, x0: float, y0: float, x1: float, y1: float) -> TextBox:
    return TextBox(text, BBox(x0, y0, x1, y1))


def test_overlaid_ring_becomes_combining_mark() -> None:
    boxes = [
        box("(", 0, 10, 2, 20),
        box("A", 2, 10, 8, 20),
        box("\u02da", 4, 6, 6, 16),
        box(" ", 6, 6, 8, 16),
        box(")", 8, 10, 10, 20),
    ]

    normalized = apply_text_box_tricks(boxes)

    assert "".join(box.text for box in normalized) == "(A\u030a)"


def test_non_overlapping_ring_stays_literal() -> None:
    boxes = [
        box("A", 0, 10, 4, 20),
        box("\u02da", 10, 10, 12, 20),
    ]

    normalized = apply_text_box_tricks(boxes)

    assert [box.text for box in normalized] == ["A", "\u02da"]


def test_ligatures_become_plain_text() -> None:
    boxes = [
        box("o", 0, 10, 2, 20),
        box("\ufb03", 2, 10, 8, 20),
        box("ce", 8, 10, 12, 20),
        box(" \ufb02oor", 12, 10, 22, 20),
    ]

    normalized = apply_text_box_tricks(boxes)

    assert "".join(box.text for box in normalized) == "office floor"


def test_tricks_can_be_selected() -> None:
    boxes = [
        box("A", 0, 10, 4, 20),
        box("\u02da", 1, 6, 3, 16),
        box("\ufb01", 6, 10, 10, 20),
    ]

    assert (
        "".join(box.text for box in apply_text_box_tricks(boxes, ("diacritics",)))
        == "A\u030a\ufb01"
    )
    assert (
        "".join(box.text for box in apply_text_box_tricks(boxes, ("ligatures",)))
        == "A\u02dafi"
    )
    assert "".join(box.text for box in apply_text_box_tricks(boxes, ())) == "A\u02da\ufb01"
