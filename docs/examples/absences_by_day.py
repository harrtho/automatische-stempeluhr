#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: find the absences of a date and of a month."""

from __future__ import annotations

# [start]
import sys
from datetime import UTC, date, timedelta
from zoneinfo import ZoneInfo

from stempeluhr import Absence, Backup, load_backup

ZONE = ZoneInfo("Europe/Berlin")


def calendar_days(absence: Absence) -> list[date]:
    """Return the calendar days an absence covers.

    Assumptions: if ``is_utc`` is true, the dates are read in UTC, otherwise in
    the local time zone. The day of the start and the day of the end are both
    covered.

    Args:
        absence: The absence.

    Returns:
        The days in ascending order, empty if the end is on an earlier day.
    """
    zone = UTC if absence.is_utc else ZONE
    first = absence.start.astimezone(zone).date()
    last = absence.end.astimezone(zone).date()
    return [first + timedelta(days=n) for n in range((last - first).days + 1)]


def absent_days(
    backup: Backup, job_id: str, first: date, last: date
) -> dict[date, list[str]]:
    """Collect the absences of a job for every day of a period.

    Args:
        backup: The backup.
        job_id: Identifier of the job.
        first: First day of the period.
        last: Last day of the period, inclusive.

    Returns:
        The type names per day with at least one absence, in ascending order.
    """
    days: dict[date, list[str]] = {}
    for absence in backup.absences_for_job(job_id):
        for day in calendar_days(absence):
            if first <= day <= last:
                days.setdefault(day, []).append(absence.type_name)
    return dict(sorted(days.items()))


def main(path: str) -> None:
    """Print the absences of one date and of two months.

    Args:
        path: Path of the backup file.
    """
    backup = load_backup(path)
    day = date(2026, 3, 10)
    months = (
        (date(2026, 3, 1), date(2026, 3, 31)),
        (date(2026, 4, 1), date(2026, 4, 30)),
    )

    for job in backup.jobs:
        names = absent_days(backup, job.job_id, day, day).get(day, [])
        print(f"{job.name} on {day}: {', '.join(names) or 'no absence'}")
        for first, last in months:
            days = absent_days(backup, job.job_id, first, last)
            print(f"  {first:%Y-%m}, days absent: {len(days)}")
            for covered, types in days.items():
                print(f"    {covered}  {', '.join(types)}")


if __name__ == "__main__":
    main(sys.argv[1])
