"""Tests for the common reader interface and all three readers."""

from pathlib import Path

import docx
from fpdf import FPDF
from pypdf import PdfWriter

from reader.base import DocumentReader
from reader.docx_reader import DocxDocumentReader
from reader.pdf_reader import PdfDocumentReader
from reader.text_reader import TextReader

NDA_PATH = Path(__file__).parent.parent / "data" / "nda_sample.txt"


def test_text_reader_reads_nda():
    d = TextReader().read(NDA_PATH)
    assert d.source == "nda_sample.txt"
    assert d.page_count == 1
    assert d.needs_hand_check is False
    assert d.pages[0].readable is True
    assert d.pages[0].text.startswith("MUTUAL NON-DISCLOSURE AGREEMENT")


def test_text_reader_empty_file_is_readable_but_empty(tmp_path):
    p = tmp_path / "empty.txt"
    p.write_text("", encoding="utf-8")
    d = TextReader().read(p)
    assert d.page_count == 1
    assert d.needs_hand_check is False
    assert d.pages[0].text == ""


def test_pdf_reader_blank_pages_flagged(tmp_path):
    p = tmp_path / "blank.pdf"
    w = PdfWriter()
    w.add_blank_page(width=200, height=200)
    w.add_blank_page(width=200, height=200)
    w.write(str(p))
    d = PdfDocumentReader().read(p)
    assert d.page_count == 2
    assert d.needs_hand_check is True
    assert [pg.readable for pg in d.pages] == [False, False]


def test_pdf_reader_readable_page(tmp_path):
    p = tmp_path / "hello.pdf"
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    pdf.cell(0, 10, "HELLO")
    pdf.output(str(p))
    d = PdfDocumentReader().read(p)
    assert d.page_count == 1
    assert d.needs_hand_check is False
    assert d.pages[0].readable is True
    assert "HELLO" in d.pages[0].text


def test_docx_reader_paragraphs_and_table(tmp_path):
    p = tmp_path / "sample.docx"
    doc = docx.Document()
    doc.add_paragraph("SUPPLY AGREEMENT")
    doc.add_paragraph("1. The Supplier shall supply the goods.")
    table = doc.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Item"
    table.cell(0, 1).text = "Price"
    doc.save(str(p))
    d = DocxDocumentReader().read(p)
    assert d.page_count == 1
    assert d.needs_hand_check is False
    assert "SUPPLY AGREEMENT" in d.pages[0].text
    assert "Item" in d.pages[0].text
    assert "Price" in d.pages[0].text


def test_docx_reader_empty_is_flagged(tmp_path):
    p = tmp_path / "empty.docx"
    docx.Document().save(str(p))
    d = DocxDocumentReader().read(p)
    assert d.page_count == 1
    assert d.needs_hand_check is True
    assert d.pages[0].readable is False


def test_all_readers_share_interface():
    assert issubclass(TextReader, DocumentReader)
    assert issubclass(PdfDocumentReader, DocumentReader)
    assert issubclass(DocxDocumentReader, DocumentReader)
