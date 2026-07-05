from ..layout import TextBox


LIGATURES = str.maketrans(
    {
        "\ufb00": "ff",
        "\ufb01": "fi",
        "\ufb02": "fl",
        "\ufb03": "ffi",
        "\ufb04": "ffl",
        "\ufb05": "st",
        "\ufb06": "st",
    }
)


def normalize_ligatures(boxes: list[TextBox]) -> list[TextBox]:
    return [TextBox(box.text.translate(LIGATURES), box.bbox) for box in boxes]
