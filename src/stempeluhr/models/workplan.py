#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""The ``MonthDay``, ``WorkDay``, ``WorkPlanOptions`` and ``WorkPlan`` models."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from stempeluhr._frozen import FrozenMapping
from stempeluhr._parse import (
    child_path,
    freeze,
    opt_dt,
    opt_str,
    req_bool,
    req_dt,
    req_int,
    req_list,
    req_number,
    req_str,
    require_mapping,
    split_extra,
)
from stempeluhr.enums import Weekday, WorkPlanType
from stempeluhr.errors import InvalidValueError

_MONTH_DAY_KEYS = frozenset({"day", "month"})

_WORK_DAY_KEYS = frozenset({"weekday", "hours", "pauses"})

_OPTION_KEYS = frozenset(
    {
        "dayCount",
        "days",
        "hours",
        "criticalMaxHoursPerDay",
        "hourlyWage",
        "monthlySalary",
        "halfAbsenceDays",
    }
)

_WORK_PLAN_KEYS = _OPTION_KEYS | frozenset(
    {
        "name",
        "type",
        "start",
        "end",
        "checkPauseOnLaunch",
        "startOfDay",
        "pauses",
        "jobId",
    }
)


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

    Attributes:
        month: Raw ``month`` value.
        day: Raw ``day`` value.
        extra: Unknown keys of the JSON entry. Not part of equality, hashing or
            ``repr``.
    """

    month: int
    day: int
    extra: Mapping[str, Any] = field(
        default_factory=FrozenMapping,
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

    Attributes:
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
        default_factory=FrozenMapping,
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


@dataclass(frozen=True, slots=True)
class WorkPlanOptions:
    """The options of a work plan.

    In the backup these values are flat keys of a ``workPlans`` entry. This
    model has no ``extra`` field: unknown keys of the entry end up in
    ``WorkPlan.extra``.

    Attributes:
        day_count: Raw ``dayCount`` value. It is not checked against ``days``.
        days: Work days in file order. Neither sorted nor checked for
            uniqueness.
        hours: Raw ``hours`` value.
        critical_max_hours_per_day: Raw ``criticalMaxHoursPerDay`` value.
        hourly_wage: Raw ``hourlyWage`` value.
        monthly_salary: Raw ``monthlySalary`` value.
        half_absence_days: The ``halfAbsenceDays`` entries as recurring
            month/day pairs.
    """

    day_count: int
    days: tuple[WorkDay, ...]
    hours: float
    critical_max_hours_per_day: float
    hourly_wage: float
    monthly_salary: float
    half_absence_days: tuple[MonthDay, ...]

    @classmethod
    def from_dict(
        cls, data: Mapping[str, Any], path: str = "workPlans[?]"
    ) -> WorkPlanOptions:
        """Build the options from the flat keys of a ``workPlans`` entry.

        Args:
            data: The JSON object of one ``workPlans`` entry.
            path: Path of the entry, used in error messages.

        Returns:
            The parsed options.

        Raises:
            MissingFieldError: If a required key is missing or null.
            InvalidValueError: If ``data`` is not an object or a value has
                the wrong type.
        """
        require_mapping(data, path)
        days_path = child_path(path, "days")
        half_path = child_path(path, "halfAbsenceDays")
        return cls(
            day_count=req_int(data, "dayCount", path),
            days=tuple(
                WorkDay.from_dict(item, f"{days_path}[{index}]")
                for index, item in enumerate(req_list(data, "days", path))
            ),
            hours=req_number(data, "hours", path),
            critical_max_hours_per_day=req_number(data, "criticalMaxHoursPerDay", path),
            hourly_wage=req_number(data, "hourlyWage", path),
            monthly_salary=req_number(data, "monthlySalary", path),
            half_absence_days=tuple(
                MonthDay.from_dict(item, f"{half_path}[{index}]")
                for index, item in enumerate(req_list(data, "halfAbsenceDays", path))
            ),
        )

    def hours_for(self, weekday: Weekday) -> float | None:
        """Look up the planned hours of a weekday.

        Args:
            weekday: The weekday to look for.

        Returns:
            The hours of the first matching work day in file order, or ``None``
            if there is none.
        """
        for day in self.days:
            if day.weekday is weekday:
                return day.hours
        return None


@dataclass(frozen=True, slots=True)
class WorkPlan:
    """A work plan of a job (entry of ``workPlans``).

    Attributes:
        name: Optional name of the plan. The key is not part of the confirmed
            schema, so it is optional.
        work_plan_type: Type as enumeration, ``UNKNOWN`` for unrecognised values.
        work_plan_type_raw: The raw ``type`` string.
        start: Start of the plan in UTC.
        end: End of the plan in UTC, ``None`` for an open-ended plan.
        check_pause_on_launch: Raw ``checkPauseOnLaunch`` flag.
        start_of_day: Raw ``startOfDay`` integer. Its unit is unconfirmed and
            it is never converted.
        options: The options, built from the flat keys of the entry.
        pauses: Raw pause objects of the plan as frozen mappings. Their shape
            is unknown. Not part of hashing.
        job_id: Identifier of the job the plan belongs to.
        extra: Unknown keys of the JSON entry. The option keys are consumed by
            ``options`` and not listed here. Not part of equality, hashing or
            ``repr``.
    """

    name: str | None
    work_plan_type: WorkPlanType
    work_plan_type_raw: str
    start: datetime
    end: datetime | None
    check_pause_on_launch: bool
    start_of_day: int
    options: WorkPlanOptions
    pauses: tuple[Mapping[str, Any], ...] = field(hash=False)
    job_id: str
    extra: Mapping[str, Any] = field(
        default_factory=FrozenMapping,
        compare=False,
        hash=False,
        repr=False,
    )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], path: str = "workPlans[?]") -> WorkPlan:
        """Build a work plan from its JSON entry.

        Args:
            data: The JSON object of one ``workPlans`` entry.
            path: Path of the entry, used in error messages.

        Returns:
            The parsed work plan.

        Raises:
            MissingFieldError: If a required key is missing or null.
            InvalidValueError: If ``data`` is not an object or a value has
                the wrong type or format.
        """
        require_mapping(data, path)
        raw_type = req_str(data, "type", path)
        return cls(
            name=opt_str(data, "name", path),
            work_plan_type=WorkPlanType.from_raw(raw_type, child_path(path, "type")),
            work_plan_type_raw=raw_type,
            start=req_dt(data, "start", path),
            end=opt_dt(data, "end", path),
            check_pause_on_launch=req_bool(data, "checkPauseOnLaunch", path),
            start_of_day=req_int(data, "startOfDay", path),
            options=WorkPlanOptions.from_dict(data, path),
            pauses=_freeze_pauses(data, path),
            job_id=req_str(data, "jobId", path),
            extra=split_extra(data, _WORK_PLAN_KEYS),
        )
