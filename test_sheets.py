import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook
from openpyxl.comments import Comment

from llm_document_privacy.sheets import extract_xlsx


class ExtractXlsxTests(unittest.TestCase):
    def test_visible_values_and_exclusions(self):
        wb = Workbook()
        ws = wb.active
        ws.title = "Visible"
        ws["A1"] = "alpha"
        ws["C1"] = "gamma"
        ws["A2"] = "hidden row"
        ws.row_dimensions[2].hidden = True
        ws["B3"] = "hidden column"
        ws.column_dimensions["B"].hidden = True
        ws["D4"] = "hidden grouped column"
        ws.column_dimensions.group("D", "F", hidden=True)
        ws["A5"] = "=1+1"
        ws["A6"] = "commented"
        ws["A6"].comment = Comment("secret", "author")
        hidden = wb.create_sheet("Hidden")
        hidden["A1"] = "nope"
        hidden.sheet_state = "hidden"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "book.xlsx"
            wb.save(path)
            self.assertEqual(extract_xlsx(path), "alpha\tgamma\ncommented")

    def test_rejects_empty_visible_results(self):
        wb = Workbook()
        wb.active["A1"] = "=1+1"
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "empty.xlsx"
            wb.save(path)
            with self.assertRaises(ValueError):
                extract_xlsx(path)


if __name__ == "__main__":
    unittest.main()
