#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: look up the planned hours of a date."""

from __future__ import annotations

# [start]
import sys
from datetime import date
from zoneinfo import ZoneInfo

from stempeluhr import Backup, Weekday, WorkPlan, WorkPlanType, load_backup

ZONE = ZoneInfo("Europe/Berlin")

# Indexed by date.weekday(), where Monday is 0
WEEKDAYS = (
    Weekday.MONDAY,
    Weekday.TUESDAY,
    Weekday.WEDNESDAY,
    Weekday.THURSDAY,
    Weekday.FRIDAY,
    Weekday.SATURDAY,
    Weekday.SUNDAY,
)


def plan_for(backup: Backup, job_id: str, day: date) -> WorkPlan | None:
    """Find the fixed-week work plan of a job that covers a date.

    Assumptions: start and end of a plan are read as local dates, both are
    inclusive, and the first matching plan in file order counts.

    Args:
        backup: The backup.
        job_id: Identifier of the job.
        day: The local date.

    Returns:
        The plan, or ``None`` if no fixed-week plan covers the date.
    """
    for plan in backup.work_plans_for_job(job_id):
        if plan.work_plan_type is not WorkPlanType.FIXED_WEEK:
            continue
        first = plan.start.astimezone(ZONE).date()
        last = None if plan.end is None else plan.end.astimezone(ZONE).date()
        if first <= day and (last is None or day <= last):
            return plan
    return None


def main(path: str) -> None:
    """Print the planned hours of some dates for the first two jobs.

    Args:
        path: Path of the backup file.
    """
    backup = load_backup(path)
    days = (date(2025, 12, 1), date(2026, 3, 2), date(2026, 4, 3), date(2026, 4, 4))

    for job in backup.jobs[:2]:
        print(job.name)
        for day in days:
            plan = plan_for(backup, job.job_id, day)
            if plan is None:
                print(f"  {day}: no fixed-week plan")
                continue
            hours = plan.options.hours_for(WEEKDAYS[day.weekday()])
            planned = "day not listed" if hours is None else f"{hours} h"
            print(f"  {day}: {planned} ({plan.name or 'unnamed plan'})")


if __name__ == "__main__":
    main(sys.argv[1])
