#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""The ``AbsenceType`` and ``Absence`` models."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from stempeluhr._frozen import FrozenMapping
from stempeluhr._parse import (
    opt_dt,
    opt_number,
    opt_str,
    req_bool,
    req_dt,
    req_number,
    req_str,
    require_mapping,
    split_extra,
)

_TYPE_KEYS = frozenset(
    {
        "label",
        "systemImage",
        "colorHex",
        "icon",
        "fullDay",
        "hours",
        "percentage",
        "isPercentage",
        "isSickDay",
        "isHoliday",
        "reduceTargetHours",
        "fillUpRestOfTheDay",
        "jobId",
    }
)

_ABSENCE_KEYS = frozenset(
    {
        "type",
        "auto",
        "isUTC",
        "name",
        "jobId",
        "createdAt",
        "updatedAt",
        "start",
        "end",
    }
)


@dataclass(frozen=True, slots=True)
class AbsenceType:
    """A kind of absence (entry of ``absenceTypes``).

    All values are the raw values of the backup; no semantics are derived.

    Attributes:
        label: Display label (``label``). Together with ``job_id`` it is
            matched by ``Absence.type_name``.
        system_image: Name of the system image (icon) of the type
            (``systemImage``).
        color_hex: Color of the type as hex string (``colorHex``).
        icon: Custom icon, if any (``icon``).
        full_day: Raw ``fullDay`` flag.
        hours: Raw ``hours`` value, if any.
        percentage: Raw ``percentage`` value.
        is_percentage: Raw ``isPercentage`` flag.
        is_sick_day: Raw ``isSickDay`` flag.
        is_holiday: Raw ``isHoliday`` flag.
        reduce_target_hours: Raw ``reduceTargetHours`` flag.
        fill_up_rest_of_the_day: Raw ``fillUpRestOfTheDay`` flag.
        job_id: Identifier of the job the type belongs to (``jobId``).
        extra: Unknown keys of the JSON entry. Not part of equality, hashing
            or ``repr``.
    """

    label: str
    system_image: str
    color_hex: str
    icon: str | None
    full_day: bool
    hours: float | None
    percentage: float
    is_percentage: bool
    is_sick_day: bool
    is_holiday: bool
    reduce_target_hours: bool
    fill_up_rest_of_the_day: bool
    job_id: str
    extra: Mapping[str, Any] = field(
        default_factory=FrozenMapping,
        compare=False,
        hash=False,
        repr=False,
    )

    @classmethod
    def from_dict(
        cls, data: Mapping[str, Any], path: str = "absenceTypes[?]"
    ) -> AbsenceType:
        """Build an absence type from its JSON entry.

        Args:
            data: The JSON object of one ``absenceTypes`` entry.
            path: Path of the entry, used in error messages.

        Returns:
            The parsed absence type.

        Raises:
            MissingFieldError: If a required key is missing or null.
            InvalidValueError: If ``data`` is not an object or a value has
                the wrong type or format.
        """
        require_mapping(data, path)
        return cls(
            label=req_str(data, "label", path),
            system_image=req_str(data, "systemImage", path),
            color_hex=req_str(data, "colorHex", path),
            icon=opt_str(data, "icon", path),
            full_day=req_bool(data, "fullDay", path),
            hours=opt_number(data, "hours", path),
            percentage=req_number(data, "percentage", path),
            is_percentage=req_bool(data, "isPercentage", path),
            is_sick_day=req_bool(data, "isSickDay", path),
            is_holiday=req_bool(data, "isHoliday", path),
            reduce_target_hours=req_bool(data, "reduceTargetHours", path),
            fill_up_rest_of_the_day=req_bool(data, "fillUpRestOfTheDay", path),
            job_id=req_str(data, "jobId", path),
            extra=split_extra(data, _TYPE_KEYS),
        )


@dataclass(frozen=True, slots=True)
class Absence:
    """An absence of a job (entry of ``absences``).

    ``start`` and ``end`` are stored as given, without normalisation: the end
    of a day may be ``23:59:59`` or ``23:59:00``. When ``is_utc`` is false the
    boundary semantics of ``start`` and ``end`` are unconfirmed.

    Attributes:
        type_name: Free-text label of the absence type (JSON key ``type``). It
            matches ``AbsenceType.label`` together with ``job_id`` and is not
            an enumeration.
        automatic: Whether the absence was created automatically (JSON key
            ``auto``).
        is_utc: Raw ``isUTC`` flag.
        name: Optional name of the absence.
        job_id: Identifier of the job the absence belongs to.
        created_at: Creation time in UTC.
        updated_at: Time of the last update in UTC, if any.
        start: Start in UTC, as stored.
        end: End in UTC, as stored.
        extra: Unknown keys of the JSON entry. Not part of equality, hashing
            or ``repr``.
    """

    type_name: str
    automatic: bool
    is_utc: bool
    name: str | None
    job_id: str
    created_at: datetime
    updated_at: datetime | None
    start: datetime
    end: datetime
    extra: Mapping[str, Any] = field(
        default_factory=FrozenMapping,
        compare=False,
        hash=False,
        repr=False,
    )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], path: str = "absences[?]") -> Absence:
        """Build an absence from its JSON entry.

        Args:
            data: The JSON object of one ``absences`` entry.
            path: Path of the entry, used in error messages.

        Returns:
            The parsed absence.

        Raises:
            MissingFieldError: If a required key is missing or null.
            InvalidValueError: If ``data`` is not an object or a value has
                the wrong type or format.
        """
        require_mapping(data, path)
        return cls(
            type_name=req_str(data, "type", path),
            automatic=req_bool(data, "auto", path),
            is_utc=req_bool(data, "isUTC", path),
            name=opt_str(data, "name", path),
            job_id=req_str(data, "jobId", path),
            created_at=req_dt(data, "createdAt", path),
            updated_at=opt_dt(data, "updatedAt", path),
            start=req_dt(data, "start", path),
            end=req_dt(data, "end", path),
            extra=split_extra(data, _ABSENCE_KEYS),
        )
