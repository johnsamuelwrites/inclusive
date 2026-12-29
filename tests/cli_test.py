#
# SPDX-FileCopyrightText: 2026 John Samuel <johnsamuelwrites@gmail.com>
#
# SPDX-License-Identifier: GPL-3.0-or-later
#

"""
Test suite for CLI behavior
"""

import json
import os
import tempfile
import unittest

from typer.testing import CliRunner

from inclusivewriting.__main__ import app


class CliTestSuite(unittest.TestCase):
    """
    Test cases for CLI behavior
    """

    def setUp(self):
        """
        Set up TestSuite
        """
        self.runner = CliRunner()

    def _write_temp_file(self, content: str) -> str:
        """
        Create a temporary file with the provided content and return its path.
        """
        fd, path = tempfile.mkstemp(text=True)
        with os.fdopen(fd, "w", encoding="utf-8") as temp_file:
            temp_file.write(content)
        return path

    def _invoke_detect(self, arguments):
        """
        Invoke detect command in a Typer-version-compatible way.
        """
        result = self.runner.invoke(app, ["detect"] + arguments)
        if result.exit_code == 2:
            result = self.runner.invoke(app, arguments)
        return result

    def test_detect_exit_code_when_issues_found(self):
        """
        Detect command should return exit code 1 when issues are found.
        """
        file_path = self._write_temp_file("The user said he will do it.")
        try:
            result = self._invoke_detect(
                ["en", "--filepath", file_path, "--quiet", "--no-color"]
            )
            self.assertEqual(result.exit_code, 1)
            self.assertTrue("<change>he</change>" not in result.stdout)
            self.assertTrue("he" in result.stdout)
        finally:
            os.unlink(file_path)

    def test_detect_json_output(self):
        """
        Detect command should provide machine-readable JSON output.
        """
        file_path = self._write_temp_file("Estimated man hours.")
        try:
            result = self._invoke_detect(
                ["en", "--filepath", file_path, "--format", "json"]
            )
            self.assertEqual(result.exit_code, 1)
            output = json.loads(result.stdout)
            self.assertEqual(output["issues_found"], 1)
            self.assertEqual(output["matches"][0]["match"].lower(), "man hours")
            self.assertTrue("person hours" in output["matches"][0]["replacements"])
            self.assertTrue(output["matches"][0]["rule_id"].startswith("en:"))
            self.assertEqual(output["matches"][0]["start"], 10)
            self.assertEqual(output["matches"][0]["end"], 19)
            self.assertTrue("severity" in output["matches"][0])
            self.assertTrue("confidence" in output["matches"][0])
            self.assertTrue("rationale" in output["matches"][0])
            self.assertTrue("auto_fix_safe" in output["matches"][0])
        finally:
            os.unlink(file_path)

    def test_detect_exit_code_when_no_issues(self):
        """
        Detect command should return exit code 0 when no issues are found.
        """
        file_path = self._write_temp_file("This sentence is inclusive.")
        try:
            result = self._invoke_detect(["en", "--filepath", file_path, "--quiet"])
            self.assertEqual(result.exit_code, 0)
        finally:
            os.unlink(file_path)

    def test_docstrings_preserve_source_offsets(self):
        """Check only Python docstrings and report positions in the original file."""
        source = (
            '"""Man hours."""\n'
            '# he\n'
            'label = "he"\n'
            'class Team:\n'
            '    """He works."""\n'
            '    async def run(self):\n'
            '        """Estimated\n        man hours."""\n'
            '        return "he"\n'
            'def café(): "he"\n'
            'raise RuntimeError("do not execute")\n'
        )
        path = self._write_temp_file(source)
        self.addCleanup(os.unlink, path)
        result = self._invoke_detect(
            ["en", "--filepath", path, "--docstrings", "--format", "json"]
        )
        self.assertEqual(result.exit_code, 1, result.stdout)
        output = json.loads(result.stdout)
        matches = output["matches"]
        self.assertEqual(
            [item["match"] for item in matches], ["Man hours", "He", "man hours", "he"]
        )
        self.assertEqual(matches[-1]["start"], source.rindex('"he"') + 1)
        for item in matches:
            self.assertEqual(source[item["start"] : item["end"]], item["match"])
        self.assertIn("person hours", matches[0]["replacements"])

    def test_docstrings_skip_non_documentation(self):
        """Comments and ordinary literals should never trigger a finding."""
        path = self._write_temp_file(
            '("This "  # he\n "is inclusive."); message = "he"\n'
        )
        self.addCleanup(os.unlink, path)
        result = self._invoke_detect(["en", "--filepath", path, "--docstrings"])
        self.assertEqual(result.exit_code, 0, result.stdout)

    def test_docstrings_stdin(self):
        """Read multiline input and keep code containing brackets intact."""
        source = 'values = ["he"]\ndef run():\n    r"""[red]he[/red]"""\n'
        result = self.runner.invoke(app, ["en", "--docstrings", "--quiet"], input=source)
        self.assertEqual(result.exit_code, 1)
        self.assertEqual(result.stdout.strip(), source.strip())

    def test_docstrings_invalid_python(self):
        """Invalid source is an input error."""
        path = self._write_temp_file("def broken(")
        self.addCleanup(os.unlink, path)
        result = self._invoke_detect(["en", "--filepath", path, "--docstrings"])
        self.assertEqual(result.exit_code, 2)
        self.assertIn("Error", result.stdout)

    def test_detect_invalid_format(self):
        """
        Detect command should return exit code 2 for invalid formats.
        """
        file_path = self._write_temp_file("This sentence is inclusive.")
        try:
            result = self._invoke_detect(
                ["en", "--filepath", file_path, "--format", "yaml"]
            )
            self.assertEqual(result.exit_code, 2)
        finally:
            os.unlink(file_path)


if __name__ == "__main__":
    unittest.main()
