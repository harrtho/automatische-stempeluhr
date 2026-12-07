#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: list the timers of each location and its actions."""

from __future__ import annotations

# [start]
import sys

from stempeluhr import load_backup


def main(path: str) -> None:
    """Print every location with its actions and timers.

    Args:
        path: Path of the backup file.
    """
    backup = load_backup(path)

    for location in backup.locations:
        job = backup.job(location.job_id)
        print(f"{location.name} ({job.name if job else 'unknown job'})")
        print(f"  on enter: {location.on_enter.name} ({location.on_enter_raw})")
        print(f"  on exit:  {location.on_exit.name} ({location.on_exit_raw})")
        for timer in backup.timers:
            if timer.location_id != location.location_id:
                continue
            start = "automatic" if timer.is_auto_start else "manual"
            end = "automatic" if timer.is_auto_end else "manual"
            print(f"  {timer.start:%Y-%m-%d %H:%M} UTC, start {start}, end {end}")

    without = sum(1 for timer in backup.timers if timer.location_id is None)
    print(f"Timers without a location: {without}")


if __name__ == "__main__":
    main(sys.argv[1])
