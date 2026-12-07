#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: find references that point to nothing."""

from __future__ import annotations

# [start]
import json
import sys
from pathlib import Path

from stempeluhr import Backup, UnresolvedReferenceError, load_backup


def main(path: str) -> None:
    """Validate a backup, then a copy of it with a dangling reference.

    Args:
        path: Path of the backup file.
    """
    try:
        load_backup(path).validate()
    except UnresolvedReferenceError as error:
        print(f"backup file: unresolved reference at {error.path}")
        return
    print("backup file: all references resolve")

    # Change the parsed JSON in memory, the file stays as it is
    data = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    if not data.get("timers"):
        print("no timer to break a reference of")
        return
    data["timers"][0]["jobId"] = "no-such-job"
    backup = Backup.from_dict(data)  # loading does not check references

    print("job of that timer:", backup.job(backup.timers[0].job_id))
    try:
        backup.validate()
    except UnresolvedReferenceError as error:
        print("path:   ", error.path)
        print("message:", error.message)

    # validate stops at the first problem. To see all of one kind, look them up.
    orphans = [t for t in backup.timers if backup.job(t.job_id) is None]
    print("timers without a job:", len(orphans))


if __name__ == "__main__":
    main(sys.argv[1])
