# pdf3text

Recreate `pdftotext -layout` from PDF glyph bounding boxes — no Poppler required.

pdf3text uses [PyMuPDF](https://pymupdf.readthedocs.io/) (`fitz`) to read glyph text and bounding boxes, then does its own line clustering, column detection, and whitespace reconstruction to emit fixed-width, layout-preserving text. It ships both a CLI and a small library API.

## Install

```bash
uv sync                          # core (CLI extract + library)
uv sync --extra render           # + rich / textual / blessed / asciimatics viewers
uv sync --extra render --extra dev   # + pytest for development
```

## CLI

```bash
uv run pdf3text extract sample.pdf            # print layout text to stdout
uv run pdf3text extract sample.pdf --page 1   # a single 1-based page
uv run pdf3text rich sample.pdf               # scrollable terminal viewers ↓
uv run pdf3text textual sample.pdf
uv run pdf3text curses sample.pdf
uv run pdf3text blessed sample.pdf
uv run pdf3text asciimatics sample.pdf
```

The first argument is the command (renderer); `extract` writes plain text, the rest open an interactive viewer (`q` or `Esc` to quit, arrows to scroll). `rich`, `textual`, `blessed`, and `asciimatics` need the `render` extra; `curses` uses the standard library.

### Options

| Option | Default | Purpose |
| --- | --- | --- |
| `--page N` | all pages | Render a single 1-based page. |
| `--unit line\|word` | `line` | `line` places whole raw line fragments by bbox; `word` places individual word runs. |
| `--columns N` | 160 (line) / 120 (word) | Width of the fixed-width character grid. |
| `--char-scale F` | 1.0 | Scale inferred character width — raise to spread columns out, lower to pack them. |
| `--line-scale F` | 1.0 | Scale inferred line height — tune vertical spacing between rows. |
| `--space-gap-ratio F` | 0.45 | Bbox gap (as a fraction of char width) that reads as a space between runs. |
| `--row-tolerance F` | 0.55 | Fraction of glyph height within which glyphs count as the same row. |
| `--tricks LIST` | `all` | Text cleanup passes: `all`, `none`, or a comma list of `diacritics`,`ligatures`. |

Reach for `--char-scale` / `--line-scale` / `--space-gap-ratio` when the inferred spacing comes out too loose or too tight.

## Library

```python
from pdf3text import extract_pages, LayoutConfig

# pages defaults to the whole document; pass zero-based indexes to limit it.
pages = extract_pages(
    "sample.pdf",
    pages=[0],
    config=LayoutConfig(columns=160, unit="line"),
)

for page in pages:
    print(f"--- page {page.number} ({page.width:.0f}x{page.height:.0f}pt) ---")
    print(page.text)
```

`extract_pages` returns a list of `ExtractedPage` objects (`number`, `width`, `height`, `text`). `LayoutConfig` holds the placement knobs mirrored by the CLI flags — see its field comments for `columns`, `char_scale`, `line_scale`, `row_tolerance`, `space_gap_ratio`, and `unit`. `layout_page` is also exported if you already have glyph bboxes as `TextBox` values and want to skip the PDF-reading step.

## Text cleanup tricks

Before layout, glyph boxes pass through optional cleanup tricks (all on by default, selectable via `--tricks`):

- **ligatures** — expand typographic ligatures (`ﬁ` → `fi`, `ﬄ` → `ffl`, …) back to plain letters.
- **diacritics** — fold an overlaid spacing mark into a combining accent on the glyph beneath it (e.g. a ring-above stacked on `A` becomes `Å`).

## Design

- PyMuPDF (`fitz`) is the only source of glyph text and bounding boxes.
- pdf3text owns everything downstream: line clustering, columns, whitespace, and page text.
- `rich`, `textual`, `blessed`, `curses`, and `asciimatics` are renderers only — they never touch layout.

## Development

```bash
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run mypy
```
