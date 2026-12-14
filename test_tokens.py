"""Integration coverage for reversible private token maps."""
import unittest

import test_cli
from test_cli import make_pdf

SECRET = "demo@example.org"


class TestTokens(unittest.TestCase):
    setUp = test_cli.TestCLI.setUp
    run_cli = test_cli.TestCLI.run_cli

    def test_token_roundtrip_and_safety(self):
        make_pdf(self.source, SECRET + " and " + SECRET)
        second = self.root / "second.txt"
        mapping = self.root / "private.json"
        result = self.run_cli(self.source, self.output, "--map", mapping)
        self.assertEqual(result.returncode, 0, result.stderr)
        draft = self.output.read_text()
        self.assertNotIn(SECRET, draft)
        self.assertEqual(draft.split(" and ")[0], draft.split(" and ")[1].strip())
        self.assertEqual(mapping.stat().st_mode & 0o777, 0o600)

        result = self.run_cli(self.source, second, "--map", self.root / "second.json")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotEqual(second.read_text(), draft)

        original = self.root / "original.txt"
        result = self.run_cli(self.output, original, "--restore", mapping)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(original.read_text(), SECRET + " and " + SECRET)

    def test_restore_refuses_changes_and_preserves_map(self):
        make_pdf(self.source, SECRET)
        mapping = self.root / "private.json"
        self.assertEqual(self.run_cli(self.source, self.output, "--map", mapping).returncode, 0)
        original_map = mapping.read_bytes()
        self.output.write_text(self.output.read_text() + " edited", encoding="utf-8")
        result = self.run_cli(self.output, self.root / "restored.txt", "--restore", mapping)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.root / "restored.txt").exists())
        result = self.run_cli(self.source, self.root / "new.txt", "--map", mapping)
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.root / "new.txt").exists())
        self.assertEqual(mapping.read_bytes(), original_map)


if __name__ == "__main__":
    unittest.main()
