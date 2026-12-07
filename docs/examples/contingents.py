#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: print contingents and their year entries."""

from __future__ import annotations

# [start]
import sys

from stempeluhr import load_backup


def main(path: str) -> None:
    """Print every contingent with the values stored per year.

    Args:
        path: Path of the backup file.
    """
    backup = load_backup(path)

    for contingent in backup.contingents:
        job = backup.job(contingent.job_id)
        print(f"{contingent.name} ({job.name if job else 'unknown job'})")
        print(f"  absence type: {contingent.absence_type_name}")
        ignored = ", ".join(contingent.ignored_absence_type_names) or "-"
        print(f"  ignored:      {ignored}")
        print(f"  amount:       {contingent.amount}")
        for entry in sorted(contingent.year_entries, key=lambda entry: entry.year):
            user_value = "-" if entry.user_value is None else entry.user_value
            print(
                f"  {entry.year}: contingent_value={entry.contingent_value}, "
                f"calculated={entry.calculated}, user_value={user_value}"
            )


if __name__ == "__main__":
    main(sys.argv[1])
