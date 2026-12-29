# 0003 — Reader libraries and test PDF generation

## Question
Which libraries should read PDF and DOCX, and how should tests create PDFs?

## Options tried
- PDF reading: pypdf (small, simple) vs pdfplumber/Docling (better tables/layout, slower) — handbook Page 10
- PDF test fixture: fpdf2 dev dependency (generate in tmp_path) vs committing a binary PDF fixture
- DOCX reading: python-docx (standard)

## Result
pypdf reads text per page and reports blank pages as unreadable; 14 tests pass in 0.31s.
fpdf2 is dev-only (not runtime) and generates test PDFs in tmp_path, no binary committed.

## Choice
pypdf for PDF, python-docx for DOCX, fpdf2 (dev) for test PDF fixtures.
Revisit pdfplumber/Docling only if table or layout extraction fails a Stage 1 test.

## When to look again
If a Stage 1 contract has tables or two-column layout that pypdf cannot read correctly.
