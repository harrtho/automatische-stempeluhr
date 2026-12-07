#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: sum the net working time per day and per week."""

from __future__ import annotations

# [start]
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from stempeluhr import Backup, Timer, TimerKind, load_backup

ZONE = ZoneInfo("Europe/Berlin")


def net_duration(timer: Timer, pauses: list[Timer]) -> timedelta:
    """Return the duration of a finished timer without its pauses.

    Args:
        timer: A finished work timer.
        pauses: The pauses of the same job.

    Returns:
        The duration minus the overlapping parts of the finished pauses.
    """
    assert timer.end is not None
    # The values are in UTC, so a change to or from summer time is correct
    total = timer.end - timer.start
    for pause in pauses:
        if pause.end is None:
            continue
        overlap = min(timer.end, pause.end) - max(timer.start, pause.start)
        total -= max(overlap, timedelta())
    return total


def net_time_per_day(
    backup: Backup, job_id: str, start: datetime, end: datetime
) -> dict[date, timedelta]:
    """Sum the net time of the finished work timers per local day.

    Args:
        backup: The backup.
        job_id: Identifier of the job.
        start: Inclusive lower bound, timezone-aware.
        end: Exclusive upper bound, timezone-aware.

    Returns:
        The net time of every day on which a counted timer starts.
    """
    pauses = [t for t in backup.timers_for_job(job_id) if t.is_pause]
    days: defaultdict[date, timedelta] = defaultdict(timedelta)
    for timer in backup.timers_between(start, end, job_id=job_id, kind=TimerKind.TIMER):
        if timer.end is not None:
            days[timer.start.astimezone(ZONE).date()] += net_duration(timer, pauses)
    return dict(sorted(days.items()))


def hours(duration: timedelta) -> str:
    """Format a duration as ``H:MM``."""
    count, minutes = divmod(int(duration.total_seconds()) // 60, 60)
    return f"{count}:{minutes:02d}"


def main(path: str) -> None:
    """Print the net time of March 2026 per day and per ISO week.

    Args:
        path: Path of the backup file.
    """
    backup = load_backup(path)
    start = datetime(2026, 3, 1, tzinfo=ZONE)
    end = datetime(2026, 4, 1, tzinfo=ZONE)

    for job in backup.jobs:
        days = net_time_per_day(backup, job.job_id, start, end)
        if not days:
            continue
        print(job.name)
        weeks: defaultdict[tuple[int, int], timedelta] = defaultdict(timedelta)
        for day, duration in days.items():
            print(f"  {day}: {hours(duration)} h")
            year, week, _ = day.isocalendar()
            weeks[year, week] += duration
        for (year, week), duration in weeks.items():
            print(f"  week {year}-W{week:02d}: {hours(duration)} h")


if __name__ == "__main__":
    main(sys.argv[1])
