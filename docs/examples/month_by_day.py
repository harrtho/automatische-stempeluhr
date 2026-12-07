#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: show the timers of one local month, grouped by day."""

from __future__ import annotations

# [start]
import sys
from collections import defaultdict
from datetime import date, datetime
from zoneinfo import ZoneInfo

from stempeluhr import Timer, load_backup

ZONE = ZoneInfo("Europe/Berlin")


def clock(moment: datetime | None) -> str:
    """Format a moment as local wall-clock time.

    Args:
        moment: An aware datetime, or ``None`` for a running timer.

    Returns:
        The time as ``HH:MM``, or ``...`` for ``None``.
    """
    return "..." if moment is None else f"{moment.astimezone(ZONE):%H:%M}"


def days_later(start: datetime, end: datetime | None) -> str:
    """Mark an end that falls on a later local day than the start.

    Args:
        start: Start of the timer.
        end: End of the timer, ``None`` for a running one.

    Returns:
        For example ``" (+1 day)"``, or an empty string.
    """
    if end is None:
        return ""
    count = (end.astimezone(ZONE).date() - start.astimezone(ZONE).date()).days
    if count == 0:
        return ""
    return f" (+{count} {'day' if count == 1 else 'days'})"


def main(path: str) -> None:
    """Print the timers of the first job that start in March 2026.

    Args:
        path: Path of the backup file.
    """
    backup = load_backup(path)
    if not backup.jobs:
        print("no jobs in the backup")
        return
    job = backup.jobs[0]

    # Local midnight: the bounds carry the time zone
    start = datetime(2026, 3, 1, tzinfo=ZONE)
    end = datetime(2026, 4, 1, tzinfo=ZONE)

    days: defaultdict[date, list[Timer]] = defaultdict(list)
    for timer in backup.timers_between(start, end, job_id=job.job_id):
        days[timer.start.astimezone(ZONE).date()].append(timer)

    print(f"{job.name}, March 2026")
    for day, timers in sorted(days.items()):
        print(day.isoformat())
        for timer in sorted(timers, key=lambda timer: timer.start):
            print(
                f"  {clock(timer.start)} - {clock(timer.end)}  {timer.kind_raw}"
                f"{days_later(timer.start, timer.end)}"
            )


if __name__ == "__main__":
    main(sys.argv[1])
