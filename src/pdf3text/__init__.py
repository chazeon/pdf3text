"""BBox-only recreation of ``pdftotext -layout``.

Extract fixed-width, layout-preserving text from a PDF using only glyph
bounding boxes (via PyMuPDF):

    >>> from pdf3text import extract_pages, LayoutConfig
    >>> pages = extract_pages("sample.pdf", pages=[0], config=LayoutConfig(columns=120))
    >>> print(pages[0].text)

``extract_pages`` returns a list of :class:`ExtractedPage`; tune the placement
with :class:`LayoutConfig` (see its fields for the available knobs).
"""

from .extract import ExtractedPage, extract_pages
from .layout import BBox, LayoutConfig, TextBox, layout_page

__all__ = [
    "BBox",
    "ExtractedPage",
    "LayoutConfig",
    "TextBox",
    "__version__",
    "extract_pages",
    "layout_page",
]

__version__ = "0.1.0"
