import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

from docx import Document
from openpyxl import Workbook
from pypdf import PdfReader

from llm_document_privacy import export


class OfficeIntegration(unittest.TestCase):
    def test_export_both_formats(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            doc = Document()
            doc.add_paragraph("Contact demo@example.org")
            doc.save(root / "input.docx")
            book = Workbook()
            book.active["A1"] = "Contact demo@example.org"
            book.save(root / "input.xlsx")
            for kind in ("docx", "xlsx"):
                with self.subTest(kind=kind):
                    source = root / f"input.{kind}"
                    before = source.read_bytes()
                    output = root / f"{kind}.pdf"
                    export(source, output)
                    text = PdfReader(output).pages[0].extract_text().strip()
                    self.assertEqual(text, "Contact [REDACTED]")
                    self.assertEqual(source.read_bytes(), before)
