#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: calculate the net working time of a job."""

from __future__ import annotations

# [start]
import sys
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from stempeluhr import Backup, TimerKind, load_backup


def net_working_time(
    backup: Backup, job_id: str, start: datetime, end: datetime
) -> timedelta:
    """Sum the net time of the finished work timers that start in a range.

    Args:
        backup: The backup.
        job_id: Identifier of the job.
        start: Inclusive lower bound, timezone-aware.
        end: Exclusive upper bound, timezone-aware.

    Returns:
        Duration of the timers minus the pauses that overlap them.
    """
    pauses = [
        (t.start, t.end)
        for t in backup.timers_for_job(job_id)
        if t.is_pause and t.end is not None
    ]
    total = timedelta()
    for timer in backup.timers_between(start, end, job_id=job_id, kind=TimerKind.TIMER):
        if timer.end is None:  # still running
            continue
        total += timer.end - timer.start
        for pause_start, pause_end in pauses:
            overlap = min(timer.end, pause_end) - max(timer.start, pause_start)
            total -= max(overlap, timedelta())
    return total


def main(path: str) -> None:
    """Print the net working time of every job in March 2026.

    Args:
        path: Path of the backup file.
    """
    backup = load_backup(path)
    berlin = ZoneInfo("Europe/Berlin")
    start = datetime(2026, 3, 1, tzinfo=berlin)
    end = datetime(2026, 4, 1, tzinfo=berlin)

    for job in backup.jobs:
        total = net_working_time(backup, job.job_id, start, end)
        hours, minutes = divmod(int(total.total_seconds()) // 60, 60)
        print(f"{job.name}: {hours}:{minutes:02d} h")


if __name__ == "__main__":
    main(sys.argv[1])
