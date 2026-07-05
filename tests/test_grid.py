from pdf3text.layout.config import LayoutConfig
from pdf3text.layout.geometry import BBox, PageMetrics, Run
from pdf3text.layout.grid import RowBuffer


def metrics(width: int = 20, char_width: float = 10.0, origin_x: float = 0.0) -> PageMetrics:
    return PageMetrics(
        origin_x=origin_x,
        char_width=char_width,
        natural_char_width=char_width,
        width=width,
    )


def run(
    text: str,
    x0: float,
    x1: float | None = None,
    space_before: int = 0,
    preserve: bool = False,
) -> Run:
    return Run(
        text=text,
        bbox=BBox(x0, 0, x0 + 10 if x1 is None else x1, 10),
        space_before=space_before,
        preserve_space_position=preserve,
    )


def render(runs: list[Run], m: PageMetrics | None = None) -> str:
    buffer = RowBuffer(m or metrics(), LayoutConfig())
    for r in runs:
        buffer.place(r)
    return buffer.render()


# --- PageMetrics ---------------------------------------------------------------


def test_column_of_maps_points_to_columns() -> None:
    m = metrics(width=20, char_width=10.0, origin_x=10.0)
    assert m.column_of(10.0) == 0
    assert m.column_of(25.0) == 1


def test_column_of_clamps_to_grid() -> None:
    m = metrics(width=20, char_width=10.0, origin_x=10.0)
    assert m.column_of(5.0) == 0  # left of origin
    assert m.column_of(1000.0) == 19  # past the right edge -> width - 1


# --- RowBuffer -----------------------------------------------------------------


def test_run_lands_at_its_bbox_column() -> None:
    assert render([run("AB", 30)]) == "   AB"


def test_render_strips_trailing_blanks() -> None:
    assert render([run("A", 0)]) == "A"


def test_overlapping_runs_never_overwrite() -> None:
    # The second run's bbox maps back over the first; the cursor pushes it right.
    assert render([run("AB", 0, 20), run("CD", 5)]) == "ABCD"


def test_wide_bbox_gap_forces_a_space() -> None:
    # Columns would be adjacent, but the point gap reads as a space.
    assert render([run("A", 0, 5), run("B", 12, 17)]) == "A B"


def test_space_before_collapses_a_modest_gap() -> None:
    assert render([run("A", 0), run("B", 50, space_before=2)]) == "A  B"


def test_preserve_space_position_keeps_the_bbox_column() -> None:
    out = render([run("A", 0), run("B", 50, space_before=2, preserve=True)])
    assert out == "A" + " " * 4 + "B"  # B stays at column 5 from its bbox


def test_wide_glyph_consumes_two_columns() -> None:
    assert render([run("漢字", 0)]) == "漢字"
    # A following glyph cannot occupy the wide glyph's reserved trailing cell.
    assert render([run("漢", 0), run("X", 10)]) == "漢X"


def test_combining_mark_attaches_without_consuming_a_cell() -> None:
    # The strings below are decomposed: "A" + U+030A ring above (not precomposed
    # U+00C5), so the combining-mark branch actually runs.
    assert render([run("Å", 0)]) == "Å"
    # The next run still starts one column over, proving the mark took no cell.
    assert render([run("Å", 0), run("B", 10)]) == "ÅB"


def test_run_is_truncated_at_the_grid_edge() -> None:
    assert render([run("ABCDE", 0)], metrics(width=3)) == "ABC"
