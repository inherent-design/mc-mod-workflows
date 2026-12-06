"""Offline regression cases for documentation paths and heading checks."""

from pathlib import Path
import tempfile
import unittest

from tools.check_docs import anchors, check


class DocumentationChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "project"
        self.root.mkdir()

    def write(self, name, text):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def test_valid_relative_heading_and_encoded_name(self):
        self.write("README.md", "[Guide](docs/a%20guide.md#ordinary-use)\n")
        self.write("docs/a guide.md", "# Ordinary use\n")
        self.assertEqual(check(self.root), ([], 2, 1))

    def test_missing_file_reports_the_affected_source(self):
        self.write("README.md", "[Missing](docs/missing.md)\n")
        errors, _, _ = check(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("README.md: missing destination", errors[0])

    def test_missing_heading_fails_even_when_file_exists(self):
        self.write("README.md", "[Missing](guide.md#absent)\n")
        self.write("guide.md", "# Present\n")
        self.assertIn("missing heading", check(self.root)[0][0])

    def test_duplicate_headings_and_fenced_examples(self):
        self.assertEqual(anchors("# Use\n```md\n# Not a heading\n```\n# Use\n"), {"use", "use-1"})
        self.write("README.md", "# Use\n# Use\n[Second](#use-1)\n")
        self.assertEqual(check(self.root)[0], [])

    def test_generated_trees_are_excluded(self):
        self.write("README.md", "# Project\n")
        self.write("build/generated.md", "[Not maintained](missing.md)\n")
        self.write(".cache/generated.md", "[Not maintained](missing.md)\n")
        self.assertEqual(check(self.root), ([], 1, 0))

    def test_parent_escape_is_refused_before_external_content(self):
        self.write("README.md", "[Outside](../outside.md#secret)\n")
        outside = self.root.parent / "outside.md"
        outside.write_bytes(b"\xff")
        self.assertIn("destination leaves project", check(self.root)[0][0])

    def test_external_links_are_not_fetched_or_counted(self):
        self.write("README.md", "[Site](https://example.invalid/path)\n[Mail](mailto:example@example.invalid)\n")
        self.assertEqual(check(self.root), ([], 1, 0))

    def test_symlink_destination_cannot_escape(self):
        self.write("README.md", "[Outside](outside.md#secret)\n")
        outside = self.root.parent / "outside.md"
        outside.write_bytes(b"\xff")
        try:
            (self.root / "outside.md").symlink_to(outside)
        except OSError:
            self.skipTest("Symlink creation unavailable on this host")
        errors, _, _ = check(self.root)
        self.assertTrue(any("destination leaves project" in error for error in errors))
        self.assertTrue(any("ordinary repository file" in error for error in errors))

    def test_directory_cannot_supply_a_markdown_heading(self):
        self.write("README.md", "[Directory](folder.md#heading)\n")
        (self.root / "folder.md").mkdir()
        self.assertIn("heading target is not a file", check(self.root)[0][0])


if __name__ == "__main__":
    unittest.main()
