#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""The ``ContingentYearEntry`` model."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

from stempeluhr._parse import (
    opt_number,
    req_int,
    req_number,
    require_mapping,
    split_extra,
)

_YEAR_ENTRY_KEYS = frozenset({"year", "contingentValue", "calculated", "userValue"})


@dataclass(frozen=True, slots=True)
class ContingentYearEntry:
    """A per-year entry of a contingent.

    Args:
        year: The year.
        contingent_value: Raw ``contingentValue`` number.
        calculated: Raw ``calculated`` number, may be negative.
        user_value: Raw ``userValue`` number, ``None`` if not set.
        extra: Unknown keys of the JSON entry. Not part of equality, hashing or
            ``repr``.
    """

    year: int
    contingent_value: float
    calculated: float
    user_value: float | None
    extra: Mapping[str, Any] = field(
        default_factory=lambda: MappingProxyType({}),
        compare=False,
        hash=False,
        repr=False,
    )

    @classmethod
    def from_dict(
        cls,
        data: Mapping[str, Any],
        path: str = "contingents[?].contigentYearEntries[?]",
    ) -> ContingentYearEntry:
        """Build a year entry from its JSON object.

        Args:
            data: The JSON object of one year entry.
            path: Path of the entry, used in error messages.

        Returns:
            The parsed year entry.

        Raises:
            MissingFieldError: If a required key is missing or null.
            InvalidValueError: If ``data`` is not an object or a value has
                the wrong type or format.
        """
        require_mapping(data, path)
        return cls(
            year=req_int(data, "year", path),
            contingent_value=req_number(data, "contingentValue", path),
            calculated=req_number(data, "calculated", path),
            user_value=opt_number(data, "userValue", path),
            extra=split_extra(data, _YEAR_ENTRY_KEYS),
        )
