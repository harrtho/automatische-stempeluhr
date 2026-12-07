#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: select the timers that overlap a time range."""

from __future__ import annotations

# [start]
import sys
from collections.abc import Iterable
from datetime import datetime
from zoneinfo import ZoneInfo

from stempeluhr import Timer, TimerKind, load_backup

ZONE = ZoneInfo("Europe/Berlin")


def overlapping(timers: Iterable[Timer], start: datetime, end: datetime) -> list[Timer]:
    """Select the timers that overlap the range from start to end.

    A running timer is treated as lasting forever. A timer that ends exactly at
    ``start`` does not overlap.

    Args:
        timers: The candidates.
        start: Start of the range, timezone-aware.
        end: End of the range, exclusive, timezone-aware.

    Returns:
        The overlapping timers in the order given.
    """
    return [t for t in timers if t.start < end and (t.end is None or t.end > start)]


def show(title: str, timers: Iterable[Timer]) -> None:
    """Print timers with their local start.

    Args:
        title: Heading of the list.
        timers: The timers.
    """
    print(title)
    for timer in timers:
        print(f"  starts {timer.start.astimezone(ZONE):%Y-%m-%d %H:%M}")


def main(path: str) -> None:
    """Compare both ways to select the work timers of April 2026.

    Args:
        path: Path of the backup file.
    """
    backup = load_backup(path)
    start = datetime(2026, 4, 1, tzinfo=ZONE)
    end = datetime(2026, 5, 1, tzinfo=ZONE)

    show("Start in April:", backup.timers_between(start, end, kind=TimerKind.TIMER))
    show("Overlap April:", overlapping(backup.work_timers, start, end))


if __name__ == "__main__":
    main(sys.argv[1])
