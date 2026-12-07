#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: read typed preferences with a fallback to the global one."""

from __future__ import annotations

# [start]
import sys

from stempeluhr import Backup, InvalidValueError, Preference, load_backup


def effective(backup: Backup, key: str, job_id: str) -> Preference | None:
    """Return the preference of a job, else the global one.

    This fallback is a choice of the example, the library does not apply it.

    Args:
        backup: The backup.
        key: Name of the preference.
        job_id: Identifier of the job.

    Returns:
        The preference, or ``None`` if neither exists.
    """
    own = backup.preference(key, job_id)
    return backup.preference(key) if own is None else own


def main(path: str) -> None:
    """Read some preferences of the sample backup.

    Args:
        path: Path of the backup file.
    """
    backup = load_backup(path)

    # The keys in the sample are placeholders
    print("Keys:", ", ".join(sorted({p.key for p in backup.preferences})))

    flag = backup.preference("preference.a")
    if flag is not None:
        print("a as bool: ", flag.as_bool())

    for job in backup.jobs[:2]:
        number = effective(backup, "preference.b", job.job_id)
        if number is not None:
            print(f"b for {job.name}:", number.as_int())

    factor = backup.preference("preference.c")
    if factor is not None:
        print("c as float:", factor.as_float())

    text = backup.preference("preference.d")
    if text is not None:
        print("d raw:     ", text.value)
        print("d as str:  ", text.as_str())

    nested = backup.preference("preference.e")
    if nested is not None:
        decoded = nested.decoded
        print(f"e decoded:  {type(decoded).__name__} with keys {', '.join(decoded)}")
        try:
            nested.as_int()
        except InvalidValueError as error:
            print("e as int:   error:", error)

    print("missing:   ", backup.preference("no.such.key"))


if __name__ == "__main__":
    main(sys.argv[1])
