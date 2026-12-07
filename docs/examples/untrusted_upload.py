#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: check an uploaded backup before using it."""

from __future__ import annotations

# [start]
import sys
from pathlib import Path

from stempeluhr import Backup, BackupError

MAX_BYTES = 5_000_000


def handle_upload(content: bytes, max_bytes: int = MAX_BYTES) -> str:
    """Accept or reject the content of an uploaded file.

    Args:
        content: The raw bytes of the upload.
        max_bytes: Largest size to accept.

    Returns:
        An answer that is safe to show to the user.
    """
    try:
        backup = Backup.from_json(content, max_bytes=max_bytes)
        backup.validate()  # optional: also refuse dangling references
    except BackupError as error:
        # The messages never contain values from the backup
        return f"rejected: {error}"
    return f"accepted: {len(backup.jobs)} jobs, {len(backup.timers)} timers"


def main(path: str) -> None:
    """Try some uploads.

    Args:
        path: Path of the backup file that plays the upload.
    """
    content = Path(path).read_bytes()

    print(handle_upload(content))
    print(handle_upload(content, max_bytes=100))
    print(handle_upload(b"<html>not a backup</html>"))
    print(handle_upload(b'{"os": 1}'))


if __name__ == "__main__":
    main(sys.argv[1])
