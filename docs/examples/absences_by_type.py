#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: join absences to their types and count them."""

from __future__ import annotations

# [start]
import sys
from collections import Counter

from stempeluhr import load_backup


def main(path: str) -> None:
    """Print the absences of every job and count them by type.

    Args:
        path: Path of the backup file.
    """
    backup = load_backup(path)

    for job in backup.jobs:
        absences = backup.absences_for_job(job.job_id)
        if not absences:
            continue
        print(job.name)
        for absence in sorted(absences, key=lambda absence: absence.start):
            # A type is identified by its label together with the job
            kind = backup.absence_type(absence.type_name, absence.job_id)
            if kind is None:
                flags = "unknown type"
            else:
                flags = "sick day" if kind.is_sick_day else "not a sick day"
            note = "" if absence.is_utc else " (isUTC false)"
            print(
                f"  {absence.start:%Y-%m-%d %H:%M:%S} to "
                f"{absence.end:%Y-%m-%d %H:%M:%S} UTC  "
                f"{absence.type_name}, {flags}{note}"
            )
        counts = Counter(absence.type_name for absence in absences)
        print("  entries per type:")
        for name, count in sorted(counts.items()):
            print(f"    {name}: {count}")


if __name__ == "__main__":
    main(sys.argv[1])
