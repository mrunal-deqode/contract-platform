"""Reader for DOCX files, using python-docx.

Each DOCX becomes one PageText (page 1). python-docx does not expose
reliable page numbers because pagination depends on the renderer; the
handbook Page 10 rule "keep the page of every line" is honoured for
PDFs, and for DOCX we treat the whole file as page 1 (honest rather
than inventing page numbers).

Paragraphs come first, then table cell text. Table-layout fidelity
is a later concern (handbook Page 10 Options: pdfplumber/Docling).

A DOCX that yields no text at all is marked readable=False, the same
rule as a scanned PDF page (handbook Page 4: never hide that content
could not be read).
"""

from __future__ import annotations

from pathlib import Path

import docx

from reader.base import DocumentReader, DocumentText, PageText


class DocxDocumentReader(DocumentReader):
    """Read a DOCX file as a single-page DocumentText."""

    def read(self, path: str | Path) -> DocumentText:
        path = Path(path)
        document = docx.Document(str(path))
        parts: list[str] = [p.text for p in document.paragraphs]
        for table in document.tables:
            for row in table.rows:
                for cell in row.cells:
                    parts.append(cell.text)
        text = "\n".join(parts)
        readable = text.strip() != ""
        page = PageText(page_number=1, text=text, readable=readable)
        return DocumentText(source=self._source_name(path), pages=[page])
