# pdf3text

A minimal Python implementation mimicking `pdftotext -layout` without Poppler. It uses PyMuPDF (`fitz`) to extract glyphs and bounding boxes, then clusters them into lines and columns, and finally renders the text in a terminal-friendly way.

The rule for the core path is:

- PyMuPDF (`fitz`) may provide glyph text and bounding boxes.
- This project owns the line clustering, columns, whitespace, and page text.
- `rich`, `textual`, `blessed`, `curses`, and `asciimatics` are renderers only.

## Run

```bash
uv sync --extra render --extra dev
uv run pdf3text extract sample.pdf --page 1
uv run pdf3text rich sample.pdf --page 1
uv run pdf3text curses sample.pdf --page 1
uv run pdf3text blessed sample.pdf --page 1
uv run pdf3text textual sample.pdf --page 1
uv run pdf3text asciimatics sample.pdf --page 1
```

## Check

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy
```

Use `--unit line` to place whole raw PDF line fragments by bbox instead of placing word runs. The CLI defaults to `120` columns for word mode and `160` columns for line mode. Use `--columns` to tune the horizontal grid, and use `--char-scale`, `--line-scale`, and `--space-gap-ratio` when the inferred spacing is too loose or too tight.
