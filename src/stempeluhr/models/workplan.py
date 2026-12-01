#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""The ``MonthDay`` and ``WorkDay`` models."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

from stempeluhr._parse import (
    child_path,
    freeze,
    req_int,
    req_list,
    req_number,
    req_str,
    require_mapping,
    split_extra,
)
from stempeluhr.enums import Weekday
from stempeluhr.errors import InvalidValueError

_MONTH_DAY_KEYS = frozenset({"day", "month"})

_WORK_DAY_KEYS = frozenset({"weekday", "hours", "pauses"})


def _freeze_pauses(data: Mapping[str, Any], path: str) -> tuple[Mapping[str, Any], ...]:
    """Read the raw ``pauses`` list and freeze each object.

    The shape of a pause entry is unknown, so the objects are kept raw.
    """
    items: list[Any] = req_list(data, "pauses", path)
    base = child_path(path, "pauses")
    result = []
    for index, item in enumerate(items):
        if not isinstance(item, dict):
            raise InvalidValueError(
                f"expected object, got {type(item).__name__}",
                f"{base}[{index}]",
            )
        result.append(freeze(item))
    return tuple(result)


@dataclass(frozen=True, slots=True)
class MonthDay:
    """A recurring day of the year without a year (entry of ``halfAbsenceDays``).

    The values are plain integers; no range validation beyond the integer type
    is done.

    Args:
        month: Raw ``month`` value.
        day: Raw ``day`` value.
        extra: Unknown keys of the JSON entry. Not part of equality, hashing or
            ``repr``.
    """

    month: int
    day: int
    extra: Mapping[str, Any] = field(
        default_factory=lambda: MappingProxyType({}),
        compare=False,
        hash=False,
        repr=False,
    )

    @classmethod
    def from_dict(
        cls, data: Mapping[str, Any], path: str = "halfAbsenceDays[?]"
    ) -> MonthDay:
        """Build a month/day pair from its JSON entry.

        Args:
            data: The JSON object with ``month`` and ``day``.
            path: Path of the entry, used in error messages.

        Returns:
            The parsed month/day pair.

        Raises:
            MissingFieldError: If a required key is missing or null.
            InvalidValueError: If ``data`` is not an object or a value is not
                an integer.
        """
        require_mapping(data, path)
        return cls(
            month=req_int(data, "month", path),
            day=req_int(data, "day", path),
            extra=split_extra(data, _MONTH_DAY_KEYS),
        )


@dataclass(frozen=True, slots=True)
class WorkDay:
    """The planned hours of one weekday of a work plan (entry of ``days``).

    Args:
        weekday: Weekday as enumeration, ``UNKNOWN`` for unrecognised values.
        weekday_raw: The raw ``weekday`` string.
        hours: Planned hours of the day.
        pauses: Raw pause objects of the day as frozen mappings. Their shape is
            unknown. Not part of hashing.
        extra: Unknown keys of the JSON entry. Not part of equality, hashing or
            ``repr``.
    """

    weekday: Weekday
    weekday_raw: str
    hours: float
    pauses: tuple[Mapping[str, Any], ...] = field(hash=False)
    extra: Mapping[str, Any] = field(
        default_factory=lambda: MappingProxyType({}),
        compare=False,
        hash=False,
        repr=False,
    )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], path: str = "days[?]") -> WorkDay:
        """Build a work day from its JSON entry.

        Args:
            data: The JSON object of one ``days`` entry.
            path: Path of the entry, used in error messages.

        Returns:
            The parsed work day.

        Raises:
            MissingFieldError: If a required key is missing or null.
            InvalidValueError: If ``data`` is not an object or a value has
                the wrong type.
        """
        require_mapping(data, path)
        raw = req_str(data, "weekday", path)
        return cls(
            weekday=Weekday.from_raw(raw, child_path(path, "weekday")),
            weekday_raw=raw,
            hours=req_number(data, "hours", path),
            pauses=_freeze_pauses(data, path),
            extra=split_extra(data, _WORK_DAY_KEYS),
        )
