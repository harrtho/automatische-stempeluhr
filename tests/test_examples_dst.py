#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Tests that the examples calculate durations across a change of the clocks.

In Europe/Berlin summer time starts on 2026-03-29 at 02:00 local time. A timer
from 01:00 to 05:00 on the wall clock lasts three hours, not four.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests._factory import make_backup_dict, make_timer
from tests.test_examples import EXAMPLES, run_script


class SummerTimeTest(unittest.TestCase):
    """Run the examples that sum up working time on a timer over the change."""

    def output_of(self, name: str) -> str:
        """Run a script on a backup with one timer over the change.

        Args:
            name: File name of the script without suffix.

        Returns:
            What the script printed.
        """
        timer = make_timer(
            startDate="2026-03-29T00:00:00.000Z",
            endDate="2026-03-29T03:00:00.000Z",
        )
        data = make_backup_dict(timers=[timer])
        with tempfile.TemporaryDirectory() as directory:
            backup = Path(directory) / "backup.json"
            backup.write_text(json.dumps(data), encoding="ascii")
            result = run_script(EXAMPLES / f"{name}.py", backup)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_net_working_time(self) -> None:
        """The monthly sum counts the real duration."""
        self.assertIn("Job A: 3:00 h", self.output_of("net_working_time"))

    def test_net_time_per_period(self) -> None:
        """The daily and weekly sums count the real duration."""
        output = self.output_of("net_time_per_period")
        self.assertIn("2026-03-29: 3:00 h", output)
        self.assertIn("week 2026-W13: 3:00 h", output)


if __name__ == "__main__":
    unittest.main()
