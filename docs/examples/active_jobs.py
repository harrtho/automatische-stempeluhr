#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: list the active jobs and their timers."""

from __future__ import annotations

# [start]
import sys

from stempeluhr import load_backup


def main(path: str) -> None:
    """Print every active job with its number of timers.

    Args:
        path: Path of the backup file.
    """
    backup = load_backup(path)

    for job in backup.jobs:
        if not job.is_active:
            continue
        timers = backup.timers_for_job(job.job_id)
        pauses = sum(1 for timer in timers if timer.is_pause)
        print(f"{job.name}: {len(timers)} timers, {pauses} of them pauses")
        if timers:
            latest = max(timers, key=lambda timer: timer.start)
            print(f"  latest start: {latest.start:%Y-%m-%d %H:%M} UTC")


if __name__ == "__main__":
    main(sys.argv[1])
