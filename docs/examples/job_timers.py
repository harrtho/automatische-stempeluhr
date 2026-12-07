#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: go from every job to its timers."""

from __future__ import annotations

# [start]
import sys

from stempeluhr import load_backup


def main(path: str) -> None:
    """Print every job with its timers and pauses.

    Args:
        path: Path of the backup file.
    """
    backup = load_backup(path)

    for job in backup.jobs:
        print(job.name)
        # Timers refer to their job by its id. They come in file order.
        for timer in backup.timers_for_job(job.job_id):
            if timer.end is None:
                end = "still running"
            else:
                end = f"until {timer.end:%Y-%m-%d %H:%M} UTC"
            print(f"  {timer.kind_raw}: {timer.start:%Y-%m-%d %H:%M} UTC, {end}")


if __name__ == "__main__":
    main(sys.argv[1])
