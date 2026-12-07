#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""The ``Timer`` model."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from stempeluhr._frozen import FrozenMapping
from stempeluhr._parse import (
    child_path,
    opt_dt,
    opt_str,
    req_bool,
    req_dt,
    req_int,
    req_list,
    req_str,
    require_mapping,
    split_extra,
)
from stempeluhr.enums import TimerKind
from stempeluhr.errors import InvalidValueError

_TIMER_KEYS = frozenset(
    {
        "type",
        "startDate",
        "endDate",
        "startDateTimezone",
        "endDateTimezone",
        "isAutoStart",
        "isAutoEnd",
        "comment",
        "createdAt",
        "updatedAt",
        "tagIds",
        "locationId",
        "strainLevel",
        "jobId",
    }
)


def _tag_ids(data: Mapping[str, Any], path: str) -> tuple[str, ...]:
    """Read the required ``tagIds`` list of strings."""
    items = req_list(data, "tagIds", path)
    for index, item in enumerate(items):
        if not isinstance(item, str):
            raise InvalidValueError(
                f"expected str, got {type(item).__name__}",
                "{}[{}]".format(child_path(path, "tagIds"), index),
            )
    return tuple(items)


@dataclass(frozen=True, slots=True)
class Timer:
    """A work timer or a pause (entry of ``timers``).

    Timers and pauses share one flat list in the backup; there is no nesting
    and no own identifier. No durations are calculated.

    Attributes:
        kind: Kind as enumeration, ``UNKNOWN`` for unrecognised values.
        kind_raw: The raw ``type`` string.
        start: Start in UTC.
        end: End in UTC, ``None`` for a running timer.
        start_timezone: Name of the time zone of the start, as stored.
        end_timezone: Name of the time zone of the end, as stored.
        is_auto_start: Raw ``isAutoStart`` flag.
        is_auto_end: Raw ``isAutoEnd`` flag.
        comment: Optional free-text comment.
        created_at: Creation time in UTC.
        updated_at: Last update time in UTC, if any.
        tag_ids: Identifiers of the tags, may be empty.
        location_id: Identifier of the location, if any.
        strain_level: Raw ``strainLevel`` integer. ``-1`` is kept as is.
        job_id: Identifier of the job the timer belongs to.
        extra: Unknown keys of the JSON entry. Not part of equality, hashing or
            ``repr``.
    """

    kind: TimerKind
    kind_raw: str
    start: datetime
    end: datetime | None
    start_timezone: str | None
    end_timezone: str | None
    is_auto_start: bool
    is_auto_end: bool
    comment: str | None
    created_at: datetime
    updated_at: datetime | None
    tag_ids: tuple[str, ...]
    location_id: str | None
    strain_level: int
    job_id: str
    extra: Mapping[str, Any] = field(
        default_factory=FrozenMapping,
        compare=False,
        hash=False,
        repr=False,
    )

    @property
    def is_running(self) -> bool:
        """Whether the timer has no end yet."""
        return self.end is None

    @property
    def is_pause(self) -> bool:
        """Whether the entry is a pause."""
        return self.kind is TimerKind.PAUSE

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], path: str = "timers[?]") -> Timer:
        """Build a timer from its JSON entry.

        Args:
            data: The JSON object of one ``timers`` entry.
            path: Path of the entry, used in error messages.

        Returns:
            The parsed timer.

        Raises:
            MissingFieldError: If a required key is missing or null.
            InvalidValueError: If ``data`` is not an object or a value has
                the wrong type or format.
        """
        require_mapping(data, path)
        raw_kind = req_str(data, "type", path)
        return cls(
            kind=TimerKind.from_raw(raw_kind, child_path(path, "type")),
            kind_raw=raw_kind,
            start=req_dt(data, "startDate", path),
            end=opt_dt(data, "endDate", path),
            start_timezone=opt_str(data, "startDateTimezone", path),
            end_timezone=opt_str(data, "endDateTimezone", path),
            is_auto_start=req_bool(data, "isAutoStart", path),
            is_auto_end=req_bool(data, "isAutoEnd", path),
            comment=opt_str(data, "comment", path),
            created_at=req_dt(data, "createdAt", path),
            updated_at=opt_dt(data, "updatedAt", path),
            tag_ids=_tag_ids(data, path),
            location_id=opt_str(data, "locationId", path),
            strain_level=req_int(data, "strainLevel", path),
            job_id=req_str(data, "jobId", path),
            extra=split_extra(data, _TIMER_KEYS),
        )
