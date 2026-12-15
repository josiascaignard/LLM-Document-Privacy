import unittest
from io import BytesIO

from docx import Document
from llm_document_privacy.word import extract_docx


class WordTests(unittest.TestCase):
    def test_body_order_and_hidden_text(self):
        doc = Document()
        doc.sections[0].header.paragraphs[0].text = "header"
        p = doc.add_paragraph("demo@")
        p.add_run("example.org").bold = True
        p.add_run("secret").font.hidden = True
        t = doc.add_table(rows=1, cols=2)
        t.cell(0, 0).merge(t.cell(0, 1)).text = "table"
        doc.add_paragraph("end")
        stream = BytesIO()
        doc.save(stream)
        self.assertEqual(extract_docx(stream), "demo@example.org\ntable\nend")

    def test_empty_document(self):
        stream = BytesIO()
        Document().save(stream)
        with self.assertRaises(ValueError):
            extract_docx(stream)
