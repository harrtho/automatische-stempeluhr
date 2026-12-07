#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: write the timers as CSV."""

from __future__ import annotations

# [start]
import csv
import sys
from zoneinfo import ZoneInfo

from stempeluhr import load_backup

ZONE = ZoneInfo("Europe/Berlin")

# A spreadsheet may run a cell that starts with one of these as a formula
FORMULA_STARTS = (
    "=",
    "+",
    "-",
    "@",
    "\uff1d",  # full-width =
    "\uff0b",  # full-width +
    "\uff0d",  # full-width -
    "\uff20",  # full-width @
    "\t",
    "\r",
    "\n",
)


def safe_cell(text: str) -> str:
    """Escape free text for a CSV file that a spreadsheet may open.

    Args:
        text: Text from the backup.

    Returns:
        The text, with an apostrophe in front if it looks like a formula.
    """
    return f"'{text}" if text.startswith(FORMULA_STARTS) else text


def main(path: str) -> None:
    """Write all timers to standard output, sorted by start.

    Args:
        path: Path of the backup file.
    """
    backup = load_backup(path)
    # Do not depend on the encoding of the terminal or of a redirection
    sys.stdout.reconfigure(encoding="utf-8")

    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["job", "kind", "start", "end", "comment"])
    for timer in sorted(backup.timers, key=lambda timer: timer.start):
        job = backup.job(timer.job_id)
        end = "" if timer.end is None else timer.end.astimezone(ZONE).isoformat()
        writer.writerow(
            [
                safe_cell(job.name) if job else "",
                safe_cell(timer.kind_raw),
                timer.start.astimezone(ZONE).isoformat(),
                end,
                safe_cell(timer.comment or ""),
            ]
        )


if __name__ == "__main__":
    main(sys.argv[1])
