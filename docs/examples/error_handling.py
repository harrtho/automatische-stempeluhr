#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: handle the errors of loading a backup."""

from __future__ import annotations

# [start]
import sys
from collections.abc import Callable
from pathlib import Path

from stempeluhr import Backup, BackupFileError, BackupFormatError, load_backup

# A job whose "isActive" is a string instead of a boolean
WRONG_TYPE = {
    "os": "OS A",
    "device": "Device A",
    "bundleVersion": "1",
    "version": "1",
    "marketingVersion": "1.0",
    "jobs": [
        {
            "exportId": "job-a",
            "name": "Job A",
            "isActive": "yes",
            "colorHex": "#000000",
            "createdAt": "2026-01-01T00:00:00.000Z",
        }
    ],
}


def describe(load: Callable[[], Backup]) -> str:
    """Load a backup and describe the outcome.

    Args:
        load: Function that loads the backup.

    Returns:
        One line about the result.
    """
    try:
        backup = load()
    except BackupFileError as error:
        return f"cannot read: {error}"
    except BackupFormatError as error:
        kind = type(error).__name__
        return f"{kind} at {error.path!r}: {error.message}"
    return f"loaded {len(backup.jobs)} jobs"


def main(path: str) -> None:
    """Load good and broken input.

    Args:
        path: Path of the backup file.
    """
    missing_file = Path(path).with_name("no-such-file.json")

    print("Backup file:  ", describe(lambda: load_backup(path)))
    print("Missing file: ", describe(lambda: load_backup(missing_file)))
    print("Cut-off JSON: ", describe(lambda: Backup.from_json('{"os": ')))
    print("Empty object: ", describe(lambda: Backup.from_dict({})))
    print("Wrong type:   ", describe(lambda: Backup.from_dict(WRONG_TYPE)))


if __name__ == "__main__":
    main(sys.argv[1])
