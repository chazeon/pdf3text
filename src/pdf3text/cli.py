import argparse
import sys
from pathlib import Path

from .extract import extract_pages
from .layout import LayoutConfig
from .renderers import (
    render_asciimatics,
    render_blessed,
    render_curses,
    render_plain,
    render_rich,
    render_textual,
)
from .tricks import AVAILABLE_TRICKS, DEFAULT_TRICKS


RENDERERS = {
    "extract": render_plain,
    "rich": render_rich,
    "curses": render_curses,
    "blessed": render_blessed,
    "asciimatics": render_asciimatics,
    "textual": render_textual,
}
DEFAULT_COLUMNS = {"word": 120, "line": 160}


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    columns = args.columns if args.columns is not None else DEFAULT_COLUMNS[args.unit]
    config = LayoutConfig(
        columns=columns,
        char_scale=args.char_scale,
        line_scale=args.line_scale,
        row_tolerance=args.row_tolerance,
        space_gap_ratio=args.space_gap_ratio,
        unit=args.unit,
    )
    page_indexes = [args.page - 1] if args.page else None
    pages = extract_pages(args.pdf, page_indexes, config, parse_tricks(args.tricks))

    RENDERERS[args.command](pages)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pdf3text",
        description="BBox-only pdftotext -layout experiments.",
    )
    parser.add_argument("command", choices=sorted(RENDERERS))
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--page", type=int, help="1-based page number")
    parser.add_argument("--columns", type=int)
    parser.add_argument("--char-scale", type=float, default=1.0)
    parser.add_argument("--line-scale", type=float, default=1.0)
    parser.add_argument("--row-tolerance", type=float, default=0.55)
    parser.add_argument("--space-gap-ratio", type=float, default=0.45)
    parser.add_argument("--unit", choices=["word", "line"], default="line")
    parser.add_argument(
        "--tricks",
        default="all",
        help=(
            "comma-separated text cleanup tricks: "
            f"{','.join(AVAILABLE_TRICKS)}, all, or none"
        ),
    )
    return parser


def parse_tricks(value: str) -> tuple[str, ...]:
    value = value.strip()
    if value == "all":
        return DEFAULT_TRICKS
    if value == "none":
        return ()

    tricks = tuple(part.strip() for part in value.split(",") if part.strip())
    unknown = sorted(set(tricks) - set(AVAILABLE_TRICKS))
    if unknown:
        names = ", ".join(unknown)
        raise SystemExit(f"Unknown trick(s): {names}")
    return tricks


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
