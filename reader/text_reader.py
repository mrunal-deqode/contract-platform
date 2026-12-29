"""Reader for plain text files.

Handbook Stage 1, issue #6: one common interface behind PDF, DOCX and text.
A text file has no pages, so the whole file is page 1. Inventing page
numbers would be dishonest (handbook Page 10: an empty answer is better
than a wrong one).
"""

from __future__ import annotations

from pathlib import Path

from reader.base import DocumentReader, DocumentText, PageText


class TextReader(DocumentReader):
    """Read a .txt file as a single-page DocumentText."""

    def read(self, path: str | Path) -> DocumentText:
        path = Path(path)
        text = path.read_text(encoding="utf-8", errors="replace")
        page = PageText(page_number=1, text=text, readable=True)
        return DocumentText(source=self._source_name(path), pages=[page])
