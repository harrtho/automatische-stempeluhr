#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Tests that run the examples of the documentation.

Every script in ``docs/examples`` runs on the synthetic sample backup and has
to print exactly what the file of the same name in ``output`` holds. Every
script and its output also have to be shown by a page of the documentation,
the script without its file header. And every script has to cope with a backup
that holds only the required keys.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from stempeluhr import load_backup
from tests._factory import make_backup_info

DOCS = Path(__file__).resolve().parents[1] / "docs"
EXAMPLES = DOCS / "examples"
OUTPUT = EXAMPLES / "output"
SAMPLE = EXAMPLES / "sample-backup.json"
# A literalinclude directive with its target and the lines of its options
INCLUDE = re.compile(
    r"^ *\.\. literalinclude:: (\S+)\n((?: +:[\w-]+:.*\n)*)", re.MULTILINE
)
# Hides the file header of a script on the pages
START = "# [start]"


def scripts() -> list[Path]:
    """Return the example scripts, sorted by name."""
    return sorted(EXAMPLES.glob("*.py"))


def includes() -> list[tuple[Path, str]]:
    """Return what the pages show with ``literalinclude``.

    Returns:
        The included file and the option lines of every directive.
    """
    return [
        ((page.parent / target).resolve(), options)
        for page in DOCS.rglob("*.rst")
        for target, options in INCLUDE.findall(page.read_text(encoding="utf-8"))
    ]


def run_script(script: Path, backup: Path) -> subprocess.CompletedProcess[str]:
    """Run an example script on a backup file.

    Args:
        script: The script.
        backup: Path of the backup file.

    Returns:
        The finished process with its captured output.
    """
    return subprocess.run(
        [sys.executable, "-W", "error", str(script), str(backup)],
        capture_output=True,
        check=False,
        encoding="utf-8",
        timeout=60,
    )


class ExamplesTest(unittest.TestCase):
    """Run the example scripts and compare their output."""

    def test_sample_backup_is_consistent(self) -> None:
        """The sample loads and has no dangling reference."""
        load_backup(SAMPLE).validate()

    def test_every_script_prints_its_expected_output(self) -> None:
        """Each script succeeds and prints exactly the stored output."""
        self.assertTrue(scripts())
        for script in scripts():
            with self.subTest(script=script.name):
                result = run_script(script, SAMPLE)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
                expected = OUTPUT / f"{script.stem}.txt"
                self.assertEqual(result.stdout, expected.read_text(encoding="ascii"))

    def test_every_script_is_shown_by_a_page(self) -> None:
        """No script or output is left out of the documentation."""
        included = {path for path, _ in includes()}
        for script in scripts():
            with self.subTest(script=script.name):
                self.assertIn(script, included)
                self.assertIn(OUTPUT / f"{script.stem}.txt", included)

    def test_pages_hide_the_file_header(self) -> None:
        """Every script has one start marker, and every include uses it."""
        for script in scripts():
            with self.subTest(script=script.name):
                lines = script.read_text(encoding="utf-8").splitlines()
                self.assertEqual(lines.count(START), 1)
                for path, options in includes():
                    if path == script:
                        self.assertIn(f":start-after: {START}\n", options)

    def test_every_output_belongs_to_a_script(self) -> None:
        """No stored output is left over."""
        self.assertEqual(
            sorted(path.stem for path in OUTPUT.glob("*.txt")),
            [script.stem for script in scripts()],
        )

    def test_every_script_copes_with_a_minimal_backup(self) -> None:
        """No script fails on a valid backup without any entry."""
        with tempfile.TemporaryDirectory() as directory:
            minimal = Path(directory) / "minimal.json"
            minimal.write_text(json.dumps(make_backup_info()), encoding="ascii")
            for script in scripts():
                with self.subTest(script=script.name):
                    result = run_script(script, minimal)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
