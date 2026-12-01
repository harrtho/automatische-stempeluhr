#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""The ``Location`` model."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

from stempeluhr._parse import (
    child_path,
    req_bool,
    req_int,
    req_number,
    req_str,
    require_mapping,
    split_extra,
)
from stempeluhr.enums import LocationAction

_LOCATION_KEYS = frozenset(
    {
        "exportId",
        "name",
        "colorHex",
        "isArchived",
        "isDefault",
        "latitude",
        "longitude",
        "radius",
        "minimumMinutes",
        "onEnter",
        "onExit",
        "onEnterMinuteOffset",
        "onExitMinuteOffset",
        "onEnterTrackNonWorkingDays",
        "onExitTrackNonWorkingDays",
        "jobId",
    }
)


@dataclass(frozen=True, slots=True)
class Location:
    """A location that can start or stop timers (entry of ``locations``).

    Args:
        location_id: Identifier (JSON key ``exportId``).
        name: Name of the location.
        color_hex: Colour as hex string.
        is_archived: Whether the location is archived.
        is_default: Whether the location is the default one.
        latitude: Latitude as stored. ``0`` is valid, no range is checked.
        longitude: Longitude as stored. ``0`` is valid, no range is checked.
        radius: Radius as stored.
        minimum_minutes: Raw ``minimumMinutes`` integer.
        on_enter: Action on entering, ``UNKNOWN`` for unrecognised values.
        on_enter_raw: The raw ``onEnter`` string.
        on_exit: Action on leaving, ``UNKNOWN`` for unrecognised values.
        on_exit_raw: The raw ``onExit`` string.
        on_enter_minute_offset: Raw ``onEnterMinuteOffset`` integer.
        on_exit_minute_offset: Raw ``onExitMinuteOffset`` integer.
        on_enter_track_non_working_days: Raw ``onEnterTrackNonWorkingDays`` flag.
        on_exit_track_non_working_days: Raw ``onExitTrackNonWorkingDays`` flag.
        job_id: Identifier of the job the location belongs to.
        extra: Unknown keys of the JSON entry. Not part of equality, hashing or
            ``repr``.
    """

    location_id: str
    name: str
    color_hex: str
    is_archived: bool
    is_default: bool
    latitude: float
    longitude: float
    radius: float
    minimum_minutes: int
    on_enter: LocationAction
    on_enter_raw: str
    on_exit: LocationAction
    on_exit_raw: str
    on_enter_minute_offset: int
    on_exit_minute_offset: int
    on_enter_track_non_working_days: bool
    on_exit_track_non_working_days: bool
    job_id: str
    extra: Mapping[str, Any] = field(
        default_factory=lambda: MappingProxyType({}),
        compare=False,
        hash=False,
        repr=False,
    )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], path: str = "locations[?]") -> Location:
        """Build a location from its JSON entry.

        Args:
            data: The JSON object of one ``locations`` entry.
            path: Path of the entry, used in error messages.

        Returns:
            The parsed location.

        Raises:
            MissingFieldError: If a required key is missing or null.
            InvalidValueError: If ``data`` is not an object or a value has
                the wrong type or format.
        """
        require_mapping(data, path)
        raw_enter = req_str(data, "onEnter", path)
        raw_exit = req_str(data, "onExit", path)
        return cls(
            location_id=req_str(data, "exportId", path),
            name=req_str(data, "name", path),
            color_hex=req_str(data, "colorHex", path),
            is_archived=req_bool(data, "isArchived", path),
            is_default=req_bool(data, "isDefault", path),
            latitude=req_number(data, "latitude", path),
            longitude=req_number(data, "longitude", path),
            radius=req_number(data, "radius", path),
            minimum_minutes=req_int(data, "minimumMinutes", path),
            on_enter=LocationAction.from_raw(raw_enter, child_path(path, "onEnter")),
            on_enter_raw=raw_enter,
            on_exit=LocationAction.from_raw(raw_exit, child_path(path, "onExit")),
            on_exit_raw=raw_exit,
            on_enter_minute_offset=req_int(data, "onEnterMinuteOffset", path),
            on_exit_minute_offset=req_int(data, "onExitMinuteOffset", path),
            on_enter_track_non_working_days=req_bool(
                data, "onEnterTrackNonWorkingDays", path
            ),
            on_exit_track_non_working_days=req_bool(
                data, "onExitTrackNonWorkingDays", path
            ),
            job_id=req_str(data, "jobId", path),
            extra=split_extra(data, _LOCATION_KEYS),
        )
