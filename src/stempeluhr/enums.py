#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Enumerations for string values found in the backup file.

Every enumeration has an ``UNKNOWN`` member. Use ``from_raw`` to convert a raw
JSON string: unrecognised values map to ``UNKNOWN`` instead of raising, so a
backup written by a newer app version stays readable. Models keep the raw
string next to the enum member.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, TypeVar

from stempeluhr.errors import InvalidValueError

_E = TypeVar("_E", bound="_RawEnum")


class _RawEnum(Enum):
    """Base class adding the tolerant ``from_raw`` conversion."""

    @classmethod
    def from_raw(cls: type[_E], value: Any, path: str = "") -> _E:
        """Convert a raw JSON value into a member.

        Args:
            value: The raw JSON value. Must be a string.
            path: Path of the value, used in error messages.

        Returns:
            The member whose value equals ``value``, or ``UNKNOWN`` if there is
            none. The raw string ``"unknown"`` also yields ``UNKNOWN``.

        Raises:
            InvalidValueError: If ``value`` is not a string.
        """
        if not isinstance(value, str):
            raise InvalidValueError(f"expected str, got {type(value).__name__}", path)
        try:
            return cls(value)
        except ValueError:
            return cls.UNKNOWN  # type: ignore[attr-defined, no-any-return]


class WorkPlanType(_RawEnum):
    """Type of a work plan (JSON key ``type``)."""

    FIXED_WEEK = "fixedWeek"
    UNKNOWN = "unknown"


class Weekday(_RawEnum):
    """Weekday name as used by work plan days (lowercase English)."""

    MONDAY = "monday"
    TUESDAY = "tuesday"
    WEDNESDAY = "wednesday"
    THURSDAY = "thursday"
    FRIDAY = "friday"
    SATURDAY = "saturday"
    SUNDAY = "sunday"
    UNKNOWN = "unknown"


class TimerKind(_RawEnum):
    """Kind of a timer entry (JSON key ``type``)."""

    TIMER = "timer"
    PAUSE = "pause"
    UNKNOWN = "unknown"


class LocationAction(_RawEnum):
    """Action triggered when entering or leaving a location."""

    NONE = "none"
    START_TIMER = "startTimer"
    STOP_TIMER = "stopTimer"
    UNKNOWN = "unknown"
