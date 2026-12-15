from pathlib import Path
import tempfile
import unittest

from llm_document_privacy import export, restore


class TextInput(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.source = root / "source.txt"
        self.output = root / "draft.txt"
        self.mapping = root / "private.json"

    def test_utf8_and_crlf(self):
        original = "Ejemplo\r\nCafé demo@example.org\r\n".encode()
        self.source.write_bytes(b"\xef\xbb\xbf" + original)
        export(str(self.source), str(self.output), mapping=str(self.mapping))
        self.assertNotIn(b"demo@", self.output.read_bytes())
        result = self.source.with_name("restored.txt")
        restore(str(self.output), str(result), str(self.mapping))
        self.assertEqual(result.read_bytes(), original)

    def test_input_validation(self):
        for raw in (b"\x00X", b"\xff", b"", b"   "):
            self.source.write_bytes(raw)
            with self.assertRaises(ValueError):
                export(self.source, self.output, mapping=self.mapping)
            self.assertFalse(self.output.exists())
            self.assertFalse(self.mapping.exists())

    def test_same_path(self):
        self.source.write_text("Hello")
        with self.assertRaises(FileExistsError):
            export(self.source, self.source)
        self.assertEqual(self.source.read_text(), "Hello")

    def test_invalid_terms_abort_before_any_output(self):
        self.source.write_text("Fictional example")
        terms = self.source.with_name("terms.txt")
        for raw in (b"", b" \n ", b"\xff", b"a\x00b", "\u200b".encode()):
            terms.write_bytes(raw)
            with self.assertRaises(ValueError):
                export(self.source, self.output, terms=terms, mapping=self.mapping)
            self.assertFalse(self.output.exists())
            self.assertFalse(self.mapping.exists())

    def test_bom_and_blank_lines(self):
        self.source.write_text("Fictional example")
        terms = self.source.with_name("terms.txt")
        terms.write_text("\n fictional \n\n", encoding="utf-8-sig")
        export(self.source, self.output, terms=str(terms))
        self.assertEqual(self.output.read_text(), "[REDACTED] example")
