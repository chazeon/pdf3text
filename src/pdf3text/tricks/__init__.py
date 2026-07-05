from collections.abc import Callable, Sequence

from ..layout import TextBox
from .diacritics import normalize_diacritics
from .ligatures import normalize_ligatures


TextBoxTrick = Callable[[list[TextBox]], list[TextBox]]

AVAILABLE_TRICKS: dict[str, TextBoxTrick] = {
    "diacritics": normalize_diacritics,
    "ligatures": normalize_ligatures,
}
DEFAULT_TRICKS = tuple(AVAILABLE_TRICKS)


def apply_text_box_tricks(
    boxes: list[TextBox],
    tricks: Sequence[str] = DEFAULT_TRICKS,
) -> list[TextBox]:
    for trick in tricks:
        boxes = AVAILABLE_TRICKS[trick](boxes)
    return boxes


__all__ = [
    "AVAILABLE_TRICKS",
    "DEFAULT_TRICKS",
    "TextBoxTrick",
    "apply_text_box_tricks",
]
