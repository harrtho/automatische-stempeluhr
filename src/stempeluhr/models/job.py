#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""The ``Job`` model."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from stempeluhr._frozen import FrozenMapping
from stempeluhr._parse import req_bool, req_dt, req_str, require_mapping, split_extra

_KNOWN_KEYS = frozenset({"exportId", "name", "isActive", "colorHex", "createdAt"})


@dataclass(frozen=True, slots=True)
class Job:
    """A job of the backup file (entry of ``jobs``).

    Attributes:
        job_id: Identifier of the job (JSON key ``exportId``).
        name: Display name of the job.
        is_active: Whether the job is active.
        color_hex: Color of the job as hex string.
        created_at: Creation time in UTC.
        extra: Unknown keys of the JSON entry. Not part of equality, hashing
            or ``repr``.
    """

    job_id: str
    name: str
    is_active: bool
    color_hex: str
    created_at: datetime
    extra: Mapping[str, Any] = field(
        default_factory=FrozenMapping,
        compare=False,
        hash=False,
        repr=False,
    )

    @classmethod
    def from_dict(cls, data: Mapping[str, Any], path: str = "jobs[?]") -> Job:
        """Build a job from its JSON entry.

        Args:
            data: The JSON object of one ``jobs`` entry.
            path: Path of the entry, used in error messages.

        Returns:
            The parsed job.

        Raises:
            MissingFieldError: If a required key is missing or null.
            InvalidValueError: If ``data`` is not an object or a value has
                the wrong type or format.
        """
        require_mapping(data, path)
        return cls(
            job_id=req_str(data, "exportId", path),
            name=req_str(data, "name", path),
            is_active=req_bool(data, "isActive", path),
            color_hex=req_str(data, "colorHex", path),
            created_at=req_dt(data, "createdAt", path),
            extra=split_extra(data, _KNOWN_KEYS),
        )
