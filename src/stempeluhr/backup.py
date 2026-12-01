#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""The ``Backup`` entry point: read-only access to a whole backup file.

This module only reads. It never opens a file for writing and offers no way to
serialise or modify a backup.
"""

from __future__ import annotations

import json
import os
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from pathlib import Path
from types import MappingProxyType
from typing import Any, TypeVar

from stempeluhr._parse import req_list, require_mapping, split_extra
from stempeluhr.enums import TimerKind
from stempeluhr.errors import (
    BackupFileError,
    InvalidValueError,
)
from stempeluhr.models.absence import Absence, AbsenceType
from stempeluhr.models.contingent import Contingent
from stempeluhr.models.job import Job
from stempeluhr.models.location import Location
from stempeluhr.models.meta import BackupInfo, Migration
from stempeluhr.models.preference import Preference
from stempeluhr.models.raw import RawRecord, parse_raw_records
from stempeluhr.models.timer import Timer
from stempeluhr.models.workplan import WorkPlan

_T = TypeVar("_T")

_BACKUP_KEYS = frozenset(
    {
        "workPlans",
        "migrations",
        "tags",
        "os",
        "device",
        "jobs",
        "dayData",
        "exportDefinitionTemplates",
        "absences",
        "bundleVersion",
        "absenceTypes",
        "timers",
        "version",
        "marketingVersion",
        "scheduledNotifications",
        "overtimes",
        "locations",
        "preferences",
        "contingents",
    }
)


def _parse_models(
    data: Mapping[str, Any],
    key: str,
    factory: Callable[[Mapping[str, Any], str], _T],
) -> tuple[_T, ...]:
    """Parse a collection of modelled entries.

    A missing key or a JSON null gives an empty tuple. Entry paths are
    ``<key>[<index>]``.
    """
    if data.get(key) is None:
        return ()
    items = req_list(data, key, "")
    return tuple(factory(item, f"{key}[{index}]") for index, item in enumerate(items))


def _empty() -> Mapping[str, Any]:
    """Return an empty read-only mapping, the default of ``Backup.extra``."""
    return MappingProxyType({})


@dataclass(frozen=True, slots=True)
class Backup:
    """A whole backup file, read-only.

    Collections are tuples in file order; nothing is sorted. Loading never
    checks references between entries (a ``jobId`` may dangle).
    The lookups use indexes built once on creation. For duplicate ids or keys the
    first entry in file order wins.

    Timers of an unknown kind appear only in ``timers``, not in ``work_timers``
    or ``pause_timers``.

    Instances are not picklable or deep-copyable, because the indexes and
    ``extra`` are ``MappingProxyType`` objects. ``copy.copy`` and
    ``dataclasses.replace`` work; ``replace`` rebuilds the indexes.

    Args:
        info: Scalar metadata (``os``, ``device``, ``bundleVersion``,
            ``version``, ``marketingVersion``).
        jobs: The ``jobs`` entries.
        work_plans: The ``workPlans`` entries.
        absences: The ``absences`` entries.
        absence_types: The ``absenceTypes`` entries.
        timers: The ``timers`` entries, work timers and pauses together.
        locations: The ``locations`` entries.
        contingents: The ``contingents`` entries.
        preferences: The ``preferences`` entries.
        migrations: The ``migrations`` entries.
        tags: Raw ``tags`` records.
        day_data: Raw ``dayData`` records.
        export_definition_templates: Raw ``exportDefinitionTemplates`` records.
        scheduled_notifications: Raw ``scheduledNotifications`` records.
        overtimes: Raw ``overtimes`` records.
        extra: Unknown top-level keys. Not part of equality, hashing or
            ``repr``.
    """

    info: BackupInfo
    jobs: tuple[Job, ...]
    work_plans: tuple[WorkPlan, ...]
    absences: tuple[Absence, ...]
    absence_types: tuple[AbsenceType, ...]
    timers: tuple[Timer, ...]
    locations: tuple[Location, ...]
    contingents: tuple[Contingent, ...]
    preferences: tuple[Preference, ...]
    migrations: tuple[Migration, ...]
    tags: tuple[RawRecord, ...] = field(hash=False)
    day_data: tuple[RawRecord, ...] = field(hash=False)
    export_definition_templates: tuple[RawRecord, ...] = field(hash=False)
    scheduled_notifications: tuple[RawRecord, ...] = field(hash=False)
    overtimes: tuple[RawRecord, ...] = field(hash=False)
    extra: Mapping[str, Any] = field(
        default_factory=_empty, compare=False, hash=False, repr=False
    )
    _jobs_by_id: Mapping[str, Job] = field(
        init=False, compare=False, hash=False, repr=False
    )
    _locations_by_id: Mapping[str, Location] = field(
        init=False, compare=False, hash=False, repr=False
    )
    _absence_types_by_key: Mapping[tuple[str, str], AbsenceType] = field(
        init=False, compare=False, hash=False, repr=False
    )
    _preferences_by_key: Mapping[tuple[str, str | None], Preference] = field(
        init=False, compare=False, hash=False, repr=False
    )

    def __post_init__(self) -> None:
        """Build the read-only lookup indexes. The first duplicate wins."""
        jobs: dict[str, Job] = {}
        for job in self.jobs:
            jobs.setdefault(job.job_id, job)
        locations: dict[str, Location] = {}
        for location in self.locations:
            locations.setdefault(location.location_id, location)
        absence_types: dict[tuple[str, str], AbsenceType] = {}
        for absence_type in self.absence_types:
            key = (absence_type.label, absence_type.job_id)
            absence_types.setdefault(key, absence_type)
        preferences: dict[tuple[str, str | None], Preference] = {}
        for preference in self.preferences:
            preferences.setdefault((preference.key, preference.job_id), preference)
        # The dataclass is frozen, so the indexes are set via object.__setattr__.
        object.__setattr__(self, "_jobs_by_id", MappingProxyType(jobs))
        object.__setattr__(self, "_locations_by_id", MappingProxyType(locations))
        object.__setattr__(
            self, "_absence_types_by_key", MappingProxyType(absence_types)
        )
        object.__setattr__(self, "_preferences_by_key", MappingProxyType(preferences))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Backup:
        """Build a backup from the parsed top-level JSON object.

        The five scalars of ``BackupInfo`` (``os``, ``device``,
        ``bundleVersion``, ``version``, ``marketingVersion``) are required.
        Every collection key may be missing or null and then gives an empty
        tuple, because older app versions may lack some. Unknown top-level keys
        end up in ``extra``. References between entries are not checked.

        Args:
            data: The top-level JSON object.

        Returns:
            The parsed backup.

        Raises:
            MissingFieldError: If a required key is missing or null.
            InvalidValueError: If ``data`` is not an object, a collection is
                not a list, a value has the wrong type or format, or the data
                is nested too deeply. Error paths look like
                ``timers[1].startDate``.
        """
        try:
            require_mapping(data, "")
            return cls(
                info=BackupInfo.from_dict(data),
                jobs=_parse_models(data, "jobs", Job.from_dict),
                work_plans=_parse_models(data, "workPlans", WorkPlan.from_dict),
                absences=_parse_models(data, "absences", Absence.from_dict),
                absence_types=_parse_models(
                    data, "absenceTypes", AbsenceType.from_dict
                ),
                timers=_parse_models(data, "timers", Timer.from_dict),
                locations=_parse_models(data, "locations", Location.from_dict),
                contingents=_parse_models(data, "contingents", Contingent.from_dict),
                preferences=_parse_models(data, "preferences", Preference.from_dict),
                migrations=_parse_models(data, "migrations", Migration.from_dict),
                tags=parse_raw_records(data, "tags"),
                day_data=parse_raw_records(data, "dayData"),
                export_definition_templates=parse_raw_records(
                    data, "exportDefinitionTemplates"
                ),
                scheduled_notifications=parse_raw_records(
                    data, "scheduledNotifications"
                ),
                overtimes=parse_raw_records(data, "overtimes"),
                extra=split_extra(data, _BACKUP_KEYS),
            )
        except RecursionError as exc:
            raise InvalidValueError("nested too deeply", "") from exc

    @classmethod
    def from_json(cls, text: str | bytes) -> Backup:
        """Build a backup from JSON text.

        Args:
            text: The JSON document.

        Returns:
            The parsed backup.

        Raises:
            BackupFileError: If ``text`` is not valid UTF-8 (bytes only) or not
                valid JSON, including numbers too long for the decoder. The
                message carries no content of the text.
            BackupFormatError: As for ``from_dict``. Text nested too deeply
                for the JSON decoder gives ``InvalidValueError``.
        """
        try:
            data = json.loads(text)
        # UnicodeDecodeError and JSONDecodeError both subclass ValueError, so
        # the specific clause has to come first.
        except UnicodeDecodeError as exc:
            raise BackupFileError("backup is not valid UTF-8") from exc
        except ValueError as exc:
            raise BackupFileError("backup is not valid JSON") from exc
        except RecursionError as exc:
            raise InvalidValueError("nested too deeply", "") from exc
        return cls.from_dict(data)

    @classmethod
    def from_file(cls, path: str | os.PathLike[str]) -> Backup:
        """Read a backup from a JSON file.

        The file is opened for reading only, as UTF-8; a byte order mark is
        accepted.

        Args:
            path: Path of the file.

        Returns:
            The parsed backup.

        Raises:
            BackupFileError: If the file cannot be read, is not valid UTF-8 or
                is not valid JSON. The message carries no file content.
            BackupFormatError: As for ``from_dict``.
        """
        try:
            with Path(path).open(encoding="utf-8-sig") as handle:
                text = handle.read()
        # UnicodeDecodeError is a ValueError, so it has to come first. Other
        # ValueErrors come from ``open`` itself (e.g. a NUL in the path).
        except UnicodeDecodeError as exc:
            raise BackupFileError("backup file is not valid UTF-8") from exc
        except (OSError, ValueError) as exc:
            raise BackupFileError("cannot read backup file") from exc
        return cls.from_json(text)

    def job(self, job_id: str) -> Job | None:
        """Return the job with the given id, ``None`` if there is none."""
        return self._jobs_by_id.get(job_id)

    def location(self, location_id: str) -> Location | None:
        """Return the location with the given id, ``None`` if there is none."""
        return self._locations_by_id.get(location_id)

    def absence_type(self, label: str, job_id: str) -> AbsenceType | None:
        """Return the absence type with the given label of a job, or ``None``."""
        return self._absence_types_by_key.get((label, job_id))

    def preference(self, key: str, job_id: str | None = None) -> Preference | None:
        """Return a preference, ``None`` if there is none.

        Args:
            key: Name of the preference.
            job_id: Identifier of the job; ``None`` selects the global
                preference.
        """
        return self._preferences_by_key.get((key, job_id))

    def timers_for_job(self, job_id: str) -> tuple[Timer, ...]:
        """Return the timers of a job in file order."""
        return tuple(t for t in self.timers if t.job_id == job_id)

    def work_plans_for_job(self, job_id: str) -> tuple[WorkPlan, ...]:
        """Return the work plans of a job in file order."""
        return tuple(w for w in self.work_plans if w.job_id == job_id)

    def absences_for_job(self, job_id: str) -> tuple[Absence, ...]:
        """Return the absences of a job in file order."""
        return tuple(a for a in self.absences if a.job_id == job_id)

    @property
    def work_timers(self) -> tuple[Timer, ...]:
        """The timers of kind ``TimerKind.TIMER`` in file order.

        Timers of unknown kind are not included.
        """
        return tuple(t for t in self.timers if t.kind is TimerKind.TIMER)

    @property
    def pause_timers(self) -> tuple[Timer, ...]:
        """The timers of kind ``TimerKind.PAUSE`` in file order.

        Timers of unknown kind are not included.
        """
        return tuple(t for t in self.timers if t.kind is TimerKind.PAUSE)


def load_backup(path: str | os.PathLike[str]) -> Backup:
    """Read a backup from a JSON file.

    Args:
        path: Path of the file.

    Returns:
        The parsed backup.

    Raises:
        BackupFileError: If the file cannot be read or is not valid JSON.
        BackupFormatError: If the content does not have the expected structure.
    """
    return Backup.from_file(path)
