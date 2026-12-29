"""Common interface for document readers.

Handbook Stage 1: "Readers for PDF, DOCX and text behind one common
interface" (Page 10). Every reader returns a DocumentText made of
PageText items, so the rest of the product never depends on the file
format.

Handbook Page 4: the document reader must NOT hide that a page could
not be read. That is why each PageText carries its own readable flag.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class PageText:
    """Text from one page of a document.

    page_number is 1-based (a real contract says "page 11", not "page 10").
    readable is False when the page could not be read (for example a scan
    with no text layer); such a page is reported, never silently skipped.
    """

    page_number: int
    text: str
    readable: bool = True


@dataclass(frozen=True)
class DocumentText:
    """Result of reading a document: an ordered list of pages plus metadata.

    needs_hand_check is True when any page is unreadable, so callers can
    put a "check by hand" label on the document (handbook Page 4, step 2).
    """

    source: str
    pages: list[PageText] = field(default_factory=list)

    @property
    def needs_hand_check(self) -> bool:
        return any(not page.readable for page in self.pages)

    @property
    def page_count(self) -> int:
        return len(self.pages)


class DocumentReader(ABC):
    """One common interface for PDF, DOCX and text readers.

    Implementations must return a DocumentText; they must not drop a page
    they could not read (set readable=False instead).
    """

    @abstractmethod
    def read(self, path: str | Path) -> DocumentText:
        """Read the file at ``path`` and return its pages."""

    @staticmethod
    def _source_name(path: str | Path) -> str:
        return Path(path).name
