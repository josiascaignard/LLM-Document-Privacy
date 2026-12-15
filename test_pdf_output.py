import io
import unittest

from pypdf import PdfReader

from llm_document_privacy.pdf_output import render


class TestRender(unittest.TestCase):
    def test_text_special_characters_and_accents_survive(self):
        text = "Español: áéíóú, ü, ñ; paréntesis (sí) y barra \\ final"
        pdf = PdfReader(io.BytesIO(render(text)))
        self.assertIn("Español", pdf.pages[0].extract_text())
        self.assertIn("áéíóú", pdf.pages[0].extract_text())
        self.assertIn("(sí)", pdf.pages[0].extract_text())
        self.assertIn("barra \\ final", pdf.pages[0].extract_text())

    def test_long_text_is_paginated(self):
        text = "\n".join(f"Línea {n}" for n in range(120))
        pdf = PdfReader(io.BytesIO(render(text)))
        self.assertGreater(len(pdf.pages), 1)
        extracted = "\n".join(page.extract_text() for page in pdf.pages)
        for n in range(120):
            self.assertIn(f"Línea {n}", extracted)

    def test_unsupported_emoji_raises_value_error(self):
        with self.assertRaises(ValueError):
            render("Texto con emoji 😀")


if __name__ == "__main__":
    unittest.main()
