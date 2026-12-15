from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from pypdf import PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject

from llm_document_privacy import export, mask


class TestPrivacy(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.pdf = Path(tmp.name) / "source.pdf"
        self.out = self.pdf.with_suffix(".txt")

    def test_unicode_and_combined_terms(self):
        self.assertEqual(mask("ＡＤＡ@example.org Ana María", ["ada", "ANA", "Ana María"]),
                         "[REDACTED] [REDACTED]")

    def test_publish_failure_leaves_no_draft(self):
        with patch("llm_document_privacy.core.extract_pdf", return_value="draft"), \
                patch("llm_document_privacy.core.os.link", side_effect=OSError):
            with self.assertRaises(OSError):
                export(self.pdf, self.out)
        self.assertEqual(list(self.out.parent.iterdir()), [])

    def test_overlap(self):
        self.assertEqual(mask("ababa", ["aba"]), "[REDACTED]")

    def test_literal(self):
        self.assertEqual(mask("A.B axb", ["a.b"]), "[REDACTED] axb")

    def test_export(self):
        writer = PdfWriter()
        page = writer.add_blank_page(400, 400)
        font = DictionaryObject({NameObject(k): NameObject(v) for k, v in
                                 [("/Type", "/Font"), ("/Subtype", "/Type1"),
                                  ("/BaseFont", "/Helvetica")]})
        page["/Resources"][NameObject("/Font")] = DictionaryObject({NameObject("/F"): font})
        stream = DecodedStreamObject()
        stream.set_data(b"BT /F 10 Tf 20 300 Td (Ada ada+demo@example.org OK) Tj ET")
        page[NameObject("/Contents")] = writer._add_object(stream)
        writer.write(self.pdf)
        before = self.pdf.read_bytes()
        terms = self.pdf.with_suffix(".terms")
        terms.write_text("ada")
        export(self.pdf, self.out, terms)
        self.assertEqual(self.out.read_text().strip(), "[REDACTED] [REDACTED] OK")
        self.assertEqual(before, self.pdf.read_bytes())
        self.assertEqual(self.out.stat().st_mode & 0o077, 0)
        with self.assertRaises(FileExistsError):
            export(self.pdf, self.out)

    def test_unsupported(self):
        for encrypted in (False, True):
            writer = PdfWriter()
            writer.add_blank_page(100, 100)
            if encrypted:
                writer.encrypt("test")
            writer.write(self.pdf)
            with self.assertRaises(ValueError):
                export(self.pdf, self.out)
            self.assertFalse(self.out.exists())
