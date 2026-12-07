#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: look at data the library does not model."""

from __future__ import annotations

# [start]
import sys
from collections.abc import Mapping
from typing import Any

from stempeluhr import TimerKind, WorkPlanType, load_backup


def describe(value: Any) -> str:
    """Describe a value of unknown shape.

    Args:
        value: A value of ``extra`` or of a raw record.

    Returns:
        The keys of an object, the length of a list, else the value as text.
    """
    if isinstance(value, Mapping):
        return f"object with keys {', '.join(value)}"
    if isinstance(value, tuple):
        return f"list of {len(value)}"
    return str(value)


def main(path: str) -> None:
    """Print unknown keys, unknown enumeration values and raw records.

    Args:
        path: Path of the backup file.
    """
    backup = load_backup(path)

    print("Unknown keys:")
    for key, value in backup.extra.items():
        print(f"  top level: {key} = {describe(value)}")
    for index, timer in enumerate(backup.timers):
        for key, value in timer.extra.items():
            print(f"  timers[{index}]: {key} = {describe(value)}")

    print("Unknown enumeration values:")
    for timer in backup.timers:
        if timer.kind is TimerKind.UNKNOWN:
            print(f"  timer kind: {timer.kind_raw}")
    for plan in backup.work_plans:
        if plan.work_plan_type is WorkPlanType.UNKNOWN:
            print(f"  work plan type: {plan.work_plan_type_raw}")

    print("Raw records:")
    for record in backup.tags:
        print(f"  tag with keys: {', '.join(record)}")
    for record in backup.overtimes:
        for key, value in record.items():
            # Nested objects are read-only mappings, nested lists are tuples
            print(f"  overtime {key}: {describe(value)}")


if __name__ == "__main__":
    main(sys.argv[1])
