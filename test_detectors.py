import unittest

from llm_document_privacy.detectors import card_spans, phone_spans, rut_spans


class DetectorTests(unittest.TestCase):
    def test_rut_checksum_and_boundaries(self):
        text = "RUT 12.345.678-5; invalid 12.345.678-6; x912345678-5x"
        spans = list(rut_spans(text))
        self.assertEqual([text[a:b] for a, b in spans], ["12.345.678-5"])

    def test_card_next_to_numbers(self):
        text = "12 4111 1111 1111 1111 43"
        self.assertIn("4111 1111 1111 1111", [text[a:b] for a, b in card_spans(text)])

    def test_international(self):
        text = "+1 (202) 555-0100"
        self.assertEqual(list(phone_spans(text)), [(0, len(text))])

    def test_phones(self):
        text = "Call +56 9 1234 5678 or 912345678, landline 2 2345 6789."
        spans = list(phone_spans(text))
        self.assertEqual([text[a:b] for a, b in spans], ["+56 9 1234 5678", "912345678", "2 2345 6789"])

    def test_luhn_and_boundaries(self):
        text = "4111 1111 1111 1111; bad 4111 1111 1111 1112; x4111111111111111x"
        spans = list(card_spans(text))
        self.assertEqual([text[a:b] for a, b in spans], ["4111 1111 1111 1111"])


if __name__ == "__main__":
    unittest.main()
