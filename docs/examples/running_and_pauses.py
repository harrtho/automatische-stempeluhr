#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: find running timers and assign pauses to timers."""

from __future__ import annotations

# [start]
import sys

from stempeluhr import Backup, Timer, TimerKind, load_backup


def work_timer_of(backup: Backup, pause: Timer) -> Timer | None:
    """Find the work timer during which a pause starts.

    The backup does not link pauses to timers. This function assumes that a
    pause belongs to the work timer of the same job that covers its start.

    Args:
        backup: The backup.
        pause: A pause of the backup.

    Returns:
        The first such work timer in file order, or ``None``.
    """
    for timer in backup.timers_for_job(pause.job_id):
        if (
            timer.kind is TimerKind.TIMER
            and timer.start <= pause.start
            and (timer.end is None or pause.start < timer.end)
        ):
            return timer
    return None


def main(path: str) -> None:
    """Print the running entries and the pauses.

    Args:
        path: Path of the backup file.
    """
    backup = load_backup(path)

    print("Running:")
    for timer in backup.running_timers():
        job = backup.job(timer.job_id)
        name = job.name if job else "unknown job"
        print(f"  {name}: {timer.kind_raw} since {timer.start:%Y-%m-%d %H:%M} UTC")

    print("Pauses:")
    for pause in backup.pause_timers:
        timer = work_timer_of(backup, pause)
        owner = f"{timer.start:%Y-%m-%d %H:%M} UTC" if timer else "none"
        state = "running" if pause.is_running else "finished"
        print(f"  {pause.start:%Y-%m-%d %H:%M} UTC, {state}, timer from {owner}")


if __name__ == "__main__":
    main(sys.argv[1])
