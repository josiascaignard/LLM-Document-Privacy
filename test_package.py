from pathlib import Path
import subprocess
import sys
import tomllib
import unittest

import llm_document_privacy as package


class PackageTests(unittest.TestCase):
    def test_versions(self):
        metadata = tomllib.loads(Path(__file__).with_name("pyproject.toml").read_text())
        version = metadata["project"]["version"]
        self.assertEqual(package.__version__, version)
        output = subprocess.check_output(
            [sys.executable, "-m", "llm_document_privacy", "--version"], text=True)
        self.assertEqual(output.strip(), version)

    def test_readme(self):
        self.assertEqual(package.mask("Contact ada@example.org"), "Contact [REDACTED]")
        self.assertEqual(package.mask("ID 12.345.678-5", detect=["rut"]), "ID [REDACTED]")

    def test_cli_preserves_caller_logging(self):
        import logging
        import warnings
        from unittest.mock import patch
        from llm_document_privacy.cli import main
        level = logging.root.manager.disable
        handler = warnings.showwarning
        with patch.object(sys, "argv", ["app", "missing.pdf", "--summary"]):
            with self.assertRaises(SystemExit):
                main()
        self.assertEqual(logging.root.manager.disable, level)
        self.assertIs(warnings.showwarning, handler)
