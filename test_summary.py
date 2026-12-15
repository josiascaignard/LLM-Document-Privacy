import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from llm_document_privacy import mask, summary
from test_cli import make_pdf


class SummaryTests(unittest.TestCase):
    def test_overlap_counts(self):
        self.assertEqual(summary("ada@example.org 12.345.678-5", "Ada", "rut"),
                         {"terms": 1, "regions": 2, "email": 1, "rut": 1})

    def test_reserved_tokens(self):
        with patch("llm_document_privacy.core.secrets.token_hex", return_value="0" * 32):
            with self.assertRaises(ValueError):
                mask("[PRIVATE-" + "0" * 32 + "] a@example.org", replacements={})

    def test_counts_only(self):
        with TemporaryDirectory() as tmp:
            source = Path(tmp) / "input.pdf"
            make_pdf(source)
            result = subprocess.run([sys.executable, "-m", "llm_document_privacy",
                                     str(source), "--summary"], capture_output=True, check=True)
            self.assertEqual(json.loads(result.stdout), {"email": 1, "terms": 0, "regions": 1})
            self.assertFalse(result.stderr)
            self.assertEqual(list(Path(tmp).iterdir()), [source])
