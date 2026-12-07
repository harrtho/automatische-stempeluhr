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
    """Type of a work plan (JSON key ``type`` of a ``workPlans`` entry).

    Unrecognised strings become ``UNKNOWN``; the string of the file stays in
    ``WorkPlan.work_plan_type_raw``.
    """

    #: The raw value ``"fixedWeek"``.
    FIXED_WEEK = "fixedWeek"
    #: Any unrecognised value.
    UNKNOWN = "unknown"


class Weekday(_RawEnum):
    """Weekday of a work plan day (JSON key ``weekday`` of a ``days`` entry).

    Unrecognised strings become ``UNKNOWN``; the string of the file stays in
    ``WorkDay.weekday_raw``.

    The values are lowercase English names, not numbers: they do not match
    what ``datetime.date.weekday()`` returns, so map a date to a member
    explicitly.
    """

    #: The raw value ``"monday"``.
    MONDAY = "monday"
    #: The raw value ``"tuesday"``.
    TUESDAY = "tuesday"
    #: The raw value ``"wednesday"``.
    WEDNESDAY = "wednesday"
    #: The raw value ``"thursday"``.
    THURSDAY = "thursday"
    #: The raw value ``"friday"``.
    FRIDAY = "friday"
    #: The raw value ``"saturday"``.
    SATURDAY = "saturday"
    #: The raw value ``"sunday"``.
    SUNDAY = "sunday"
    #: Any unrecognised value.
    UNKNOWN = "unknown"


class TimerKind(_RawEnum):
    """Kind of a timer entry (JSON key ``type`` of a ``timers`` entry).

    Unrecognised strings become ``UNKNOWN``; the string of the file stays in
    ``Timer.kind_raw``.
    """

    #: A work timer, the raw value ``"timer"``.
    TIMER = "timer"
    #: A pause, the raw value ``"pause"``.
    PAUSE = "pause"
    #: Any unrecognised value.
    UNKNOWN = "unknown"


class LocationAction(_RawEnum):
    """Action on entering or leaving a location.

    These are the JSON keys ``onEnter`` and ``onExit`` of a ``locations``
    entry. Unrecognised strings become ``UNKNOWN``; the strings of the file
    stay in ``Location.on_enter_raw`` and ``Location.on_exit_raw``.
    """

    #: The raw value ``"none"``.
    NONE = "none"
    #: The raw value ``"startTimer"``.
    START_TIMER = "startTimer"
    #: The raw value ``"stopTimer"``.
    STOP_TIMER = "stopTimer"
    #: Any unrecognised value.
    UNKNOWN = "unknown"
