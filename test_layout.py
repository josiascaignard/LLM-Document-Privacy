import unittest

from llm_document_privacy import mask, summary


class LayoutTests(unittest.TestCase):
    def test_hidden_breaks(self):
        for char in ("\u200b", "\ufeff", "\u00ad", "\u2060"):
            raw = f"ada@exam{char}ple.org"
            values = {}
            self.assertEqual(mask(f"({raw})"), "([REDACTED])")
            draft = mask(raw, replacements=values)
            self.assertEqual(values, {raw: draft})

    def test_email_wrapping(self):
        for raw in ("demo@\nexample.org", "demo@exam.\norg", "demo\n@example.org"):
            self.assertEqual(mask(raw), "[REDACTED]")
        self.assertEqual(mask("demo@example.org. Next"), "[REDACTED]. Next")

    def test_names_and_positions(self):
        self.assertEqual(mask("Hi Ana\n  María!", ["Ana María"]), "Hi [REDACTED]!")
        self.assertEqual(mask("a\u200bb cd", ["ab", "cd"]), "[REDACTED] [REDACTED]")
        self.assertEqual(mask("\u200b"), "\u200b")
        self.assertEqual(summary("a\u200bb@example.org", ["ab"])["regions"], 1)

    def test_number_layout(self):
        self.assertEqual(mask("ID 12.345.678 - 5", detect="rut"), "ID [REDACTED]")
        self.assertEqual(mask("Tel (2) 2345 6789", detect="phone"), "Tel [REDACTED]")
        self.assertEqual(mask("4\u200b111111111111111", detect="card"), "[REDACTED]")


class LayoutRoundTrip(unittest.TestCase):
    def test_restore_preserves_spacing_and_hidden_breaks(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from docx import Document
        from llm_document_privacy import export, restore

        with TemporaryDirectory() as directory:
            root = Path(directory)
            doc = Document()
            original = "Ana\n  María demo@exam\u200bple.org 12.345.678 - 5"
            doc.add_paragraph(original)
            doc.save(root / "demo.docx")
            terms = root / "terms.txt"
            terms.write_text("Ana María", encoding="utf-8")
            draft, mapping = root / "draft.txt", root / "map.json"
            export(root / "demo.docx", draft, terms, ["rut"], mapping)
            self.assertEqual(draft.read_text().count("[PRIVATE-"), 3)
            restore(draft, root / "result.txt", mapping)
            self.assertEqual((root / "result.txt").read_text(), original)
