"""Subprocess integration tests for the local export command."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from pypdf import PdfReader, PdfWriter
from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject


SCRIPT = Path(__file__).with_name("privacy.py")
SECRET = "Fictional Cedar 4729"


def make_pdf(path, text=SECRET + " ada@example.org OK"):
    writer = PdfWriter()
    page = writer.add_blank_page(400, 400)
    font = DictionaryObject({NameObject(k): NameObject(v) for k, v in
                             [("/Type", "/Font"), ("/Subtype", "/Type1"),
                              ("/BaseFont", "/Helvetica")]})
    page["/Resources"][NameObject("/Font")] = DictionaryObject({NameObject("/F"): font})
    stream = DecodedStreamObject()
    stream.set_data(("BT /F 10 Tf 20 300 Td (" + text + ") Tj ET").encode())
    page[NameObject("/Contents")] = writer._add_object(stream)
    with path.open("wb") as output:
        writer.write(output)


class TestCLI(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.source = self.root / "source.pdf"
        self.output = self.root / "review.txt"

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                              capture_output=True, text=True, timeout=15)

    def assert_no_disclosure(self, result):
        combined = result.stdout + result.stderr
        for sensitive in (SECRET, str(self.root), "Traceback", "pypdf"):
            self.assertNotIn(sensitive, combined)

    def test_success_redacts_and_creates_private_output(self):
        make_pdf(self.source)
        terms = self.root / "terms.txt"
        terms.write_text("Fictional Cedar\n", encoding="utf-8")
        result = self.run_cli(self.source, self.output, "--terms", terms)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.output.read_text().strip(), "[REDACTED] 4729 [REDACTED] OK")
        self.assertEqual(self.output.stat().st_mode & 0o777, 0o600)
        self.assert_no_disclosure(result)

    def test_malformed_pdf_fails_without_disclosure(self):
        self.source.write_text("not a PDF containing " + SECRET, encoding="utf-8")
        result = self.run_cli(self.source, self.output)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse(self.output.exists())
        self.assert_no_disclosure(result)

    def test_new_pdf_contains_only_filtered_text(self):
        make_pdf(self.source)
        original = self.source.read_bytes()
        terms = self.root / "terms.txt"
        terms.write_text(SECRET)
        output = self.root / "review.pdf"
        result = self.run_cli(self.source, output, "--terms", terms)
        self.assertEqual(result.returncode, 0, result.stderr)
        reader = PdfReader(output)
        self.assertEqual(reader.pages[0].extract_text().strip(), "[REDACTED] [REDACTED] OK")
        self.assertNotIn(SECRET.encode(), output.read_bytes())
        self.assertEqual(self.source.read_bytes(), original)

    def test_no_map_for_pdf_output(self):
        make_pdf(self.source)
        output = self.root / "review.pdf"
        mapping = self.root / "private.json"
        self.assertNotEqual(self.run_cli(self.source, output, "--map", mapping).returncode, 0)
        self.assertFalse(output.exists())
        self.assertFalse(mapping.exists())

    def test_optional_detectors(self):
        sample = "Demo 12.345.678-5 +56912345678 ref 4111111111111111"
        make_pdf(self.source, sample)
        result = self.run_cli(self.source, self.output)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(self.output.read_text().strip(), sample)
        masked = self.root / "masked.txt"
        result = self.run_cli(self.source, masked, "--detect", "rut",
                              "--detect", "phone", "--detect", "card")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(masked.read_text().strip(),
                         "Demo [REDACTED] [REDACTED] ref [REDACTED]")

    def test_invalid_arguments_do_not_echo_values(self):
        for extras in (["--detect", SECRET], [str(self.root / SECRET)]):
            result = self.run_cli(self.source, self.output, *extras)
            self.assertEqual(result.returncode, 2)
            self.assert_no_disclosure(result)

    def test_spreadsheet_warning_omits_cell_value(self):
        from openpyxl import Workbook
        sheet = Workbook()
        sheet.active["A1"] = 999999999
        sheet.active["A1"].number_format = "YYYY-MM-DD"
        source = self.root / "dates.xlsx"
        sheet.save(source)
        result = self.run_cli(source, "--summary")
        self.assertEqual(result.returncode, 0)
        self.assertIn("warning", result.stderr.lower())
        self.assertNotIn("999999999", result.stdout + result.stderr)
        self.assert_no_disclosure(result)

    def test_existing_output_is_preserved(self):
        make_pdf(self.source)
        self.output.write_text("keep this draft", encoding="utf-8")
        result = self.run_cli(self.source, self.output)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.output.read_text(), "keep this draft")
        self.assert_no_disclosure(result)


if __name__ == "__main__":
    unittest.main()
