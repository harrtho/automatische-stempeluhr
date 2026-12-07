#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: load a backup and print its metadata and the number of entries."""

from __future__ import annotations

# [start]
import sys

from stempeluhr import load_backup


def main(path: str) -> None:
    """Print an overview of a backup.

    Args:
        path: Path of the backup file.
    """
    backup = load_backup(path)

    info = backup.info
    print(f"App version: {info.marketing_version} (bundle {info.bundle_version})")
    print(f"Written on:  {info.device}, {info.os}")

    print(f"Jobs:        {len(backup.jobs)}")
    print(f"Work timers: {len(backup.work_timers)}")
    print(f"Pauses:      {len(backup.pause_timers)}")
    print(f"All timers:  {len(backup.timers)}")
    print(f"Absences:    {len(backup.absences)}")
    print(f"Work plans:  {len(backup.work_plans)}")
    print(f"Locations:   {len(backup.locations)}")
    print(f"Preferences: {len(backup.preferences)}")


if __name__ == "__main__":
    main(sys.argv[1])
