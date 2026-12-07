#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: test your own code with a synthetic backup."""

from __future__ import annotations

# [start]
from typing import Any

from stempeluhr import Backup


def running_jobs(backup: Backup) -> list[str]:
    """The code under test: names of the jobs with a running timer.

    Args:
        backup: The backup.

    Returns:
        The names in the order of the jobs.
    """
    running = {timer.job_id for timer in backup.running_timers()}
    return [job.name for job in backup.jobs if job.job_id in running]


def make_backup(end: str | None) -> Backup:
    """Build a backup with one job and one timer.

    Args:
        end: End of the timer, ``None`` for a running one.

    Returns:
        The backup.
    """
    job: dict[str, Any] = {
        "exportId": "job-1",
        "name": "Test job",
        "isActive": True,
        "colorHex": "#000000",
        "createdAt": "2026-01-01T00:00:00Z",
    }
    timer: dict[str, Any] = {
        "type": "timer",
        "startDate": "2026-01-05T08:00:00Z",
        "endDate": end,
        "isAutoStart": False,
        "isAutoEnd": False,
        "createdAt": "2026-01-05T08:00:00Z",
        "tagIds": [],
        "strainLevel": 0,
        "jobId": "job-1",
    }
    return Backup.from_dict(
        {
            "os": "test",
            "device": "test",
            "bundleVersion": "1",
            "version": "1",
            "marketingVersion": "1",
            "jobs": [job],
            "timers": [timer],
        }
    )


def test_running_timer() -> None:
    """A job with a running timer is listed."""
    assert running_jobs(make_backup(end=None)) == ["Test job"]


def test_finished_timer() -> None:
    """A job with finished timers only is not listed."""
    assert running_jobs(make_backup(end="2026-01-05T16:00:00Z")) == []


# [end]
def main() -> None:
    """Call the tests, as a test runner would. No backup file is needed."""
    test_running_timer()
    test_finished_timer()
    print("tests passed")


if __name__ == "__main__":
    main()
