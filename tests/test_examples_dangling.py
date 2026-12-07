#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Tests the validation example on a file that has a dangling reference."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests._factory import make_backup_dict, make_timer
from tests.test_examples import EXAMPLES, run_script


class DanglingReferenceTest(unittest.TestCase):
    """Run ``validate_references`` on a backup that does not validate."""

    def test_the_path_is_reported_without_a_traceback(self) -> None:
        """The script names the reference and ends successfully."""
        data = make_backup_dict(timers=[make_timer(jobId="no-such-job")])
        with tempfile.TemporaryDirectory() as directory:
            backup = Path(directory) / "backup.json"
            backup.write_text(json.dumps(data), encoding="ascii")
            result = run_script(EXAMPLES / "validate_references.py", backup)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr, "")
        self.assertEqual(
            result.stdout,
            "backup file: unresolved reference at timers[0].jobId\n",
        )


if __name__ == "__main__":
    unittest.main()
