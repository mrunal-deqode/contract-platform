"""Reader for PDF files, using pypdf (handbook Page 10, Option A).

Each PDF page becomes one PageText with its 1-based page number. A page
that yields no text (for example a scan) or raises while reading is
marked readable=False, never silently dropped (handbook Page 4: the
document reader must not hide that a page could not be read).
"""

from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader as _PdfReader

from reader.base import DocumentReader, DocumentText, PageText


class PdfDocumentReader(DocumentReader):
    """Read a PDF file into a DocumentText, one PageText per page."""

    def read(self, path: str | Path) -> DocumentText:
        path = Path(path)
        reader = _PdfReader(str(path))
        pages: list[PageText] = []
        for index, page in enumerate(reader.pages, start=1):
            try:
                text = page.extract_text() or ""
            except Exception:
                pages.append(PageText(page_number=index, text="", readable=False))
                continue
            readable = text.strip() != ""
            pages.append(
                PageText(page_number=index, text=text, readable=readable)
            )
        return DocumentText(source=self._source_name(path), pages=pages)
