from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from openpyxl import Workbook
from llm_document_privacy import export, mask


class ChileanNumbers(unittest.TestCase):
    def test_numeric_column(self):
        with TemporaryDirectory() as tmp:
            book = Workbook()
            book.active.append(["RUT", 123456785])
            source = Path(tmp) / "sample.xlsx"
            output = Path(tmp) / "review.txt"
            book.save(source)
            export(source, output, detect=["rut-compact"])
            self.assertEqual(output.read_text(), "RUT\t[REDACTED]")

    def test_compact_requires_opt_in(self):
        for raw in ("123456785", "1000005K", "1000005k"):
            self.assertEqual(mask(raw, detect="rut"), raw)
            self.assertEqual(mask(raw, detect="rut-compact"), "[REDACTED]")

    def test_invalid_and_embedded(self):
        for raw in ("123456786", "01234567850", "prefix123456785", "1000005j"):
            self.assertEqual(mask(raw, detect="rut-compact"), raw)

    def test_country_prefix_and_adjacent_reference(self):
        for raw in ("(+56) 9 1234 5678", "56912345678", "+56 (2) 2345-6789",
                    "+56 32 123 4567", "56 9 1234 5678"):
            self.assertEqual(mask(raw + " 42", detect="phone"), "[REDACTED] 42")
