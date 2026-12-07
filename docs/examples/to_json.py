#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-07
#
"""Example: convert models to JSON with dataclasses.asdict."""

from __future__ import annotations

# [start]
import dataclasses
import json
import sys
from collections.abc import Mapping
from datetime import datetime
from enum import Enum
from typing import Any

from stempeluhr import load_backup


def to_jsonable(value: Any) -> Any:
    """Convert what ``json`` cannot serialize by itself.

    Args:
        value: A value found by ``json.dumps``.

    Returns:
        A serializable form of the value.

    Raises:
        TypeError: If the value is of another type.
    """
    if isinstance(value, Mapping):
        return dict(value)
    if isinstance(value, datetime):
        return value.isoformat()
    if isinstance(value, Enum):
        return value.value
    raise TypeError(f"cannot serialize {type(value).__name__}")


def main(path: str) -> None:
    """Print one timer as JSON and convert the whole backup.

    Args:
        path: Path of the backup file.
    """
    backup = load_backup(path)

    if backup.timers:
        # Prefer a timer with unknown keys, to show how "extra" is converted
        timer = next((t for t in backup.timers if t.extra), backup.timers[0])
        record = dataclasses.asdict(timer)
        print(json.dumps(record, default=to_jsonable, indent=2))

    text = json.dumps(dataclasses.asdict(backup), default=to_jsonable)
    print("whole backup:", ", ".join(list(json.loads(text))[:4]), "...")


if __name__ == "__main__":
    main(sys.argv[1])
