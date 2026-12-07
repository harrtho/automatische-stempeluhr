#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""The ``ContingentYearEntry`` and ``Contingent`` models."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from stempeluhr._frozen import FrozenMapping
from stempeluhr._parse import (
    child_path,
    opt_number,
    req_dt,
    req_int,
    req_list,
    req_number,
    req_str,
    require_mapping,
    split_extra,
)
from stempeluhr.errors import InvalidValueError

_YEAR_ENTRY_KEYS = frozenset({"year", "contingentValue", "calculated", "userValue"})

# The data of the app spells this key "contigentYearEntries" (sic). It is read
# exactly as written; the correctly spelled key is not accepted.
_YEAR_ENTRIES_KEY = "contigentYearEntries"

_CONTINGENT_KEYS = frozenset(
    {
        "name",
        "amount",
        "absenceTypeName",
        "ignoredAbsenceTypeNames",
        _YEAR_ENTRIES_KEY,
        "createdAt",
        "jobId",
    }
)


def _ignored_names(data: Mapping[str, Any], path: str) -> tuple[str, ...]:
    """Read the required ``ignoredAbsenceTypeNames`` list of strings."""
    key = "ignoredAbsenceTypeNames"
    items = req_list(data, key, path)
    for index, item in enumerate(items):
        if not isinstance(item, str):
            raise InvalidValueError(
                f"expected str, got {type(item).__name__}",
                f"{child_path(path, key)}[{index}]",
            )
    return tuple(items)


@dataclass(frozen=True, slots=True)
class ContingentYearEntry:
    """A per-year entry of a contingent.

    Attributes:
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
        default_factory=FrozenMapping,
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


@dataclass(frozen=True, slots=True)
class Contingent:
    """A contingent related to absence types (entry of ``contingents``).

    Attributes:
        name: Name of the contingent (``name``).
        amount: Raw ``amount`` number.
        absence_type_name: Label of an absence type of the job
            (``absenceTypeName``).
        ignored_absence_type_names: Labels of absence types of the job
            (``ignoredAbsenceTypeNames``).
        year_entries: Per-year entries in file order. The JSON key is spelled
            ``contigentYearEntries`` (typo in the data of the app) and is
            required.
        created_at: Creation time in UTC (``createdAt``).
        job_id: Identifier of the job the contingent belongs to (``jobId``).
        extra: Unknown keys of the JSON entry. Not part of equality, hashing or
            ``repr``.
    """

    name: str
    amount: float
    absence_type_name: str
    ignored_absence_type_names: tuple[str, ...]
    year_entries: tuple[ContingentYearEntry, ...]
    created_at: datetime
    job_id: str
    extra: Mapping[str, Any] = field(
        default_factory=FrozenMapping,
        compare=False,
        hash=False,
        repr=False,
    )

    @classmethod
    def from_dict(
        cls, data: Mapping[str, Any], path: str = "contingents[?]"
    ) -> Contingent:
        """Build a contingent from its JSON entry.

        Args:
            data: The JSON object of one ``contingents`` entry.
            path: Path of the entry, used in error messages.

        Returns:
            The parsed contingent.

        Raises:
            MissingFieldError: If a required key is missing or null. This
                includes the misspelled ``contigentYearEntries``; the correct
                spelling does not replace it. Next to the misspelled key it is
                an unknown key and ends up in ``extra``.
            InvalidValueError: If ``data`` is not an object or a value has
                the wrong type or format.
        """
        require_mapping(data, path)
        entries_path = child_path(path, _YEAR_ENTRIES_KEY)
        return cls(
            name=req_str(data, "name", path),
            amount=req_number(data, "amount", path),
            absence_type_name=req_str(data, "absenceTypeName", path),
            ignored_absence_type_names=_ignored_names(data, path),
            year_entries=tuple(
                ContingentYearEntry.from_dict(item, f"{entries_path}[{index}]")
                for index, item in enumerate(req_list(data, _YEAR_ENTRIES_KEY, path))
            ),
            created_at=req_dt(data, "createdAt", path),
            job_id=req_str(data, "jobId", path),
            extra=split_extra(data, _CONTINGENT_KEYS),
        )
