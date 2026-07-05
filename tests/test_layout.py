from unicodedata import combining, east_asian_width

from pdf3text.layout import BBox, LayoutConfig, TextBox, layout_page


def glyph(text: str, x: float, y: float, width: float = 5) -> TextBox:
    return TextBox(text, BBox(x, y, x + width, y + 10))


def test_preserves_columns_from_bboxes() -> None:
    glyphs = [
        glyph("A", 10, 10),
        glyph("B", 16, 10),
        glyph("C", 72, 10),
        glyph("D", 78, 10),
        glyph("E", 10, 24),
        glyph("F", 16, 24),
        glyph("G", 72, 24),
        glyph("H", 78, 24),
    ]

    text = layout_page(glyphs, 120, LayoutConfig(columns=24))

    assert text.splitlines() == ["AB          CD", "EF          GH"]


def test_keeps_vertical_blank_rows() -> None:
    glyphs = [
        glyph("A", 0, 0),
        glyph("B", 0, 10),
        glyph("C", 0, 40),
    ]

    text = layout_page(glyphs, 100, LayoutConfig(columns=20))

    assert text.splitlines() == ["A", "B", "", "", "C"]


def test_infers_missing_space_from_bbox_gap() -> None:
    glyphs = [
        glyph("L", 0, 0),
        glyph("e", 5, 0),
        glyph("f", 10, 0),
        glyph("t", 15, 0),
        glyph("c", 24, 0),
        glyph("o", 29, 0),
        glyph("l", 34, 0),
    ]

    text = layout_page(glyphs, 100, LayoutConfig(columns=20))

    assert text == "Left col"


def test_reserves_literal_space_glyph_cell() -> None:
    glyphs = [
        glyph("A", 0, 0),
        glyph(" ", 5, 0),
        glyph("B", 10, 0),
    ]

    text = layout_page(glyphs, 50, LayoutConfig(columns=10))

    assert text == "A B"


def test_line_unit_places_whole_fragments() -> None:
    glyphs = [
        glyph("left column", 0, 0, width=45),
        glyph("right column", 75, 0, width=50),
    ]

    text = layout_page(glyphs, 150, LayoutConfig(columns=30, unit="line"))

    assert text == "left column    right column"


def test_line_unit_does_not_collapse_close_table_rows() -> None:
    glyphs = [
        glyph("1", 0, 0),
        glyph("CaCl2", 30, 0, width=20),
        glyph("87", 60, 0, width=10),
        glyph("1", 0, 8),
        glyph("CaCl2", 30, 8, width=20),
        glyph("93", 60, 8, width=10),
    ]

    text = layout_page(glyphs, 100, LayoutConfig(columns=40, unit="line"))

    assert text.splitlines() == [
        "1           CaCl2       87",
        "1           CaCl2       93",
    ]


def test_combining_mark_does_not_consume_cell() -> None:
    glyphs = [
        glyph("(A\u030a)", 0, 0, width=10),
        glyph("next", 20, 0, width=20),
    ]

    text = layout_page(glyphs, 50, LayoutConfig(columns=10, unit="line"))

    assert text == "(A\u030a) next"


def test_cjk_text_does_not_shift_later_columns() -> None:
    glyphs = [
        glyph("abcdefghij", 0, 0, width=10),
        glyph("|", 40, 0),
        glyph("漢字かな交", 0, 12, width=10),
        glyph("|", 40, 12),
        glyph("ＡＢＣ１２３", 0, 24, width=12),
        glyph("|", 40, 24),
    ]

    text = layout_page(glyphs, 80, LayoutConfig(columns=80, unit="line"))

    assert [_display_col_before_pipe(line) for line in text.splitlines()] == [16, 16, 16]


def _display_col_before_pipe(line: str) -> int:
    return sum(_char_width(ch) for ch in line[: line.index("|")])


def _char_width(ch: str) -> int:
    if combining(ch):
        return 0
    if east_asian_width(ch) in "WF":
        return 2
    return 1
