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
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, fields
from datetime import datetime
from pathlib import Path
from types import MappingProxyType
from typing import Any, TypeVar

from stempeluhr._frozen import FrozenMapping
from stempeluhr._parse import req_list, require_mapping, split_extra
from stempeluhr.enums import TimerKind
from stempeluhr.errors import (
    BackupFileError,
    InvalidValueError,
    UnresolvedReferenceError,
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


def _check_max_bytes(max_bytes: int | None) -> None:
    """Validate the ``max_bytes`` argument of the loaders.

    Raises:
        TypeError: If ``max_bytes`` is neither ``None`` nor an ``int`` (a
            ``bool`` is rejected, too).
        ValueError: If ``max_bytes`` is not positive.
    """
    if max_bytes is None:
        return
    if isinstance(max_bytes, bool) or not isinstance(max_bytes, int):
        raise TypeError("max_bytes must be an int or None")
    if max_bytes <= 0:
        raise ValueError("max_bytes must be positive")


def _unresolved(path: str, kind: str) -> UnresolvedReferenceError:
    """Build the error for a dangling reference.

    Args:
        path: Path of the referencing value.
        kind: What was referenced, e.g. ``job``.

    Returns:
        The error, ready to be raised by the caller.
    """
    return UnresolvedReferenceError(f"unresolved {kind} reference", path)


def _restore(cls: type[Backup], values: dict[str, Any]) -> Backup:
    """Rebuild a pickled or copied backup through its constructor."""
    return cls(**values)


class _BackupIndexes:
    """Slots of the lookup indexes of ``Backup``.

    The indexes are deliberately no dataclass fields, so that
    ``dataclasses.asdict`` and pickling see only the data of the backup.
    """

    __slots__ = (
        "_absence_types_by_key",
        "_jobs_by_id",
        "_locations_by_id",
        "_preferences_by_key",
    )

    _jobs_by_id: Mapping[str, Job]
    _locations_by_id: Mapping[str, Location]
    _absence_types_by_key: Mapping[tuple[str, str], AbsenceType]
    _preferences_by_key: Mapping[tuple[str, str | None], Preference]


@dataclass(frozen=True, slots=True)
class Backup(_BackupIndexes):
    """A whole backup file, read-only.

    Collections are tuples in file order; nothing is sorted. Loading never
    checks references between entries (a ``jobId`` may dangle); call
    ``validate`` for that. The lookups use indexes built once on creation. For
    duplicate ids or keys the first entry in file order wins.

    Timers of an unknown kind appear only in ``timers``, not in ``work_timers``
    or ``pause_timers``.

    Instances can be pickled, copied and passed to ``dataclasses.asdict``.
    Unpickling, copying and ``dataclasses.replace`` rebuild the indexes.

    Attributes:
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
        default_factory=FrozenMapping, compare=False, hash=False, repr=False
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

    def __reduce__(self) -> tuple[Any, ...]:
        """Pickle and copy the fields only, not the indexes."""
        values = {f.name: getattr(self, f.name) for f in fields(self)}
        return _restore, (type(self), values)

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
    def from_json(cls, text: str | bytes, *, max_bytes: int | None = None) -> Backup:
        """Build a backup from JSON text.

        Args:
            text: The JSON document. The encoding of ``bytes`` is detected as
                by ``json.loads``: UTF-8 with or without a byte order mark,
                UTF-16 or UTF-32. A ``str`` must not start with a byte order
                mark.
            max_bytes: Optional size limit. A ``str`` is measured by its UTF-8
                encoding, ``bytes`` by their length. ``None`` means no limit.
                The check happens before the text is parsed.

        Returns:
            The parsed backup.

        Raises:
            BackupFileError: If ``text`` is larger than ``max_bytes``, if
                ``bytes`` cannot be decoded, or if the text is not valid JSON.
                A ``str`` with a leading byte order mark and numbers too long
                for the decoder count as invalid JSON. The message carries no
                content of the text.
            BackupFormatError: As for ``from_dict``. Text nested too deeply
                for the JSON decoder gives ``InvalidValueError``.
            TypeError: If ``max_bytes`` is not an ``int`` or ``None``; a
                ``bool`` is rejected.
            ValueError: If ``max_bytes`` is zero or negative.
        """
        _check_max_bytes(max_bytes)
        if max_bytes is not None:
            # surrogatepass: a lone surrogate must not hide the size check.
            size = (
                len(text)
                if isinstance(text, bytes)
                else len(text.encode("utf-8", "surrogatepass"))
            )
            if size > max_bytes:
                raise BackupFileError("backup is larger than max_bytes")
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
    def from_file(
        cls, path: str | os.PathLike[str], *, max_bytes: int | None = None
    ) -> Backup:
        """Read a backup from a JSON file.

        The file is opened for reading only, as UTF-8; a byte order mark is
        accepted.

        Args:
            path: Path of the file.
            max_bytes: Optional limit for the file size in bytes, including a
                byte order mark. ``None`` means no limit. The size reported by
                the file system is checked first, and at most
                ``max_bytes + 1`` bytes are read, so a file that grows while it
                is read cannot exceed the limit.

        Returns:
            The parsed backup.

        Raises:
            BackupFileError: If the file cannot be read, is larger than
                ``max_bytes``, is not valid UTF-8 or is not valid JSON. The
                message carries no file content.
            BackupFormatError: As for ``from_dict``.
            TypeError: If ``max_bytes`` is not an ``int`` or ``None``; a
                ``bool`` is rejected.
            ValueError: If ``max_bytes`` is zero or negative.
        """
        _check_max_bytes(max_bytes)
        limit = None if max_bytes is None else max_bytes + 1
        try:
            with Path(path).open("rb") as handle:
                if (
                    max_bytes is not None
                    and os.fstat(handle.fileno()).st_size > max_bytes
                ):
                    raise BackupFileError("backup file is larger than max_bytes")
                raw = handle.read(limit)
            if max_bytes is not None and len(raw) > max_bytes:
                raise BackupFileError("backup file is larger than max_bytes")
            text = raw.decode("utf-8-sig")
        # UnicodeDecodeError is a ValueError, so it has to come first. Other
        # ValueErrors come from ``open`` itself (e.g. a NUL in the path).
        except UnicodeDecodeError as exc:
            raise BackupFileError("backup file is not valid UTF-8") from exc
        except (OSError, ValueError) as exc:
            raise BackupFileError("cannot read backup file") from exc
        return cls.from_json(text)

    def job(self, job_id: str) -> Job | None:
        """Return the job with the given id.

        Args:
            job_id: Identifier of the job.

        Returns:
            The first job with this id in file order, or ``None`` if there is
            none.
        """
        return self._jobs_by_id.get(job_id)

    def location(self, location_id: str) -> Location | None:
        """Return the location with the given id.

        Args:
            location_id: Identifier of the location.

        Returns:
            The first location with this id in file order, or ``None`` if there
            is none.
        """
        return self._locations_by_id.get(location_id)

    def absence_type(self, label: str, job_id: str) -> AbsenceType | None:
        """Return the absence type of a job with the given label.

        Args:
            label: Label of the absence type, compared exactly.
            job_id: Identifier of the job the type belongs to.

        Returns:
            The first matching absence type in file order, or ``None`` if there
            is none.
        """
        return self._absence_types_by_key.get((label, job_id))

    def preference(self, key: str, job_id: str | None = None) -> Preference | None:
        """Return a preference.

        Args:
            key: Name of the preference.
            job_id: Identifier of the job; ``None`` selects the global
                preference.

        Returns:
            The first preference in file order with exactly this key and job,
            or ``None`` if there is none. A job without an own entry does not
            fall back to the global preference.
        """
        return self._preferences_by_key.get((key, job_id))

    def timers_for_job(self, job_id: str) -> tuple[Timer, ...]:
        """Return the timers of a job.

        Args:
            job_id: Identifier of the job.

        Returns:
            All entries of ``timers`` with this job, pauses included, in file
            order. Empty if there are none.
        """
        return tuple(t for t in self.timers if t.job_id == job_id)

    def timers_between(
        self,
        start: datetime,
        end: datetime,
        *,
        job_id: str | None = None,
        kind: TimerKind | None = None,
    ) -> tuple[Timer, ...]:
        """Return the timers that start within a time range, in file order.

        A timer is selected if ``start <= timer.start < end``, so the range
        is half-open and adjacent ranges never select a timer twice. The
        result keeps the file order and is not sorted. Only the start of a
        timer is looked at; its end plays no role.

        If ``start >= end`` the range is empty and the result is an empty
        tuple, no error is raised.

        Overlap is deliberately not offered, because it depends on how
        running timers and the range borders are treated. A consumer who needs
        it can select the candidates from ``timers`` and decide for itself,
        for example: a timer overlaps the range if ``t.start < end`` and
        either ``t.end is None`` (running) or ``t.end > start``.

        Args:
            start: Inclusive lower bound, a timezone-aware datetime in any
                time zone.
            end: Exclusive upper bound, a timezone-aware datetime in any time
                zone.
            job_id: If given, only timers of this job are selected.
            kind: If given, only timers of this kind are selected.

        Returns:
            The matching timers.

        Raises:
            TypeError: If ``start`` or ``end`` is not a ``datetime``.
            ValueError: If ``start`` or ``end`` is naive (has no UTC offset).
        """
        for name, value in (("start", start), ("end", end)):
            if not isinstance(value, datetime):
                raise TypeError(f"{name} must be a datetime")
            if value.utcoffset() is None:
                raise ValueError(f"{name} must be timezone-aware")
        return tuple(
            t
            for t in self.timers
            if start <= t.start < end
            and (job_id is None or t.job_id == job_id)
            and (kind is None or t.kind is kind)
        )

    def running_timers(self) -> tuple[Timer, ...]:
        """Return the timers without an end in file order.

        These are the entries whose ``Timer.is_running`` is true, i.e.
        ``end`` is ``None``. Pauses and timers of unknown kind are included;
        filter on ``Timer.kind`` to narrow the result.
        """
        return tuple(t for t in self.timers if t.is_running)

    def work_plans_for_job(self, job_id: str) -> tuple[WorkPlan, ...]:
        """Return the work plans of a job.

        Args:
            job_id: Identifier of the job.

        Returns:
            The work plans of this job in file order. Empty if there are none.
        """
        return tuple(w for w in self.work_plans if w.job_id == job_id)

    def absences_for_job(self, job_id: str) -> tuple[Absence, ...]:
        """Return the absences of a job.

        Args:
            job_id: Identifier of the job.

        Returns:
            The absences of this job in file order. Empty if there are none.
        """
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

    def validate(self) -> None:
        """Check the references between entries.

        Checked are, in this order:

        * the ``jobId`` of work plans, absences, absence types, timers,
          locations and contingents;
        * a non-null ``jobId`` of preferences;
        * ``Timer.location_id``, when set;
        * ``Absence.type_name``, against the absence types of the same job;
        * ``Contingent.absence_type_name`` and
          ``Contingent.ignored_absence_type_names``, against the absence types
          of the same job.

        ``Timer.tag_ids`` is not checked, because the schema of the tags is
        unknown.

        Raises:
            UnresolvedReferenceError: At the first dangling reference, in the
                order of the checks above. The path looks like
                ``timers[3].jobId``; the message names only the kind of
                reference, never an id or value.
        """
        jobs = self._jobs_by_id
        owned: tuple[
            tuple[
                str,
                Sequence[
                    WorkPlan | Absence | AbsenceType | Timer | Location | Contingent
                ],
            ],
            ...,
        ] = (
            ("workPlans", self.work_plans),
            ("absences", self.absences),
            ("absenceTypes", self.absence_types),
            ("timers", self.timers),
            ("locations", self.locations),
            ("contingents", self.contingents),
        )
        for key, entries in owned:
            for index, entry in enumerate(entries):
                if entry.job_id not in jobs:
                    raise _unresolved(f"{key}[{index}].jobId", "job")
        for index, preference in enumerate(self.preferences):
            if preference.job_id is not None and preference.job_id not in jobs:
                raise _unresolved(f"preferences[{index}].jobId", "job")
        for index, timer in enumerate(self.timers):
            location_id = timer.location_id
            if location_id is not None and location_id not in self._locations_by_id:
                raise _unresolved(f"timers[{index}].locationId", "location")
        types = self._absence_types_by_key
        for index, absence in enumerate(self.absences):
            if (absence.type_name, absence.job_id) not in types:
                raise _unresolved(f"absences[{index}].type", "absence type")
        for index, contingent in enumerate(self.contingents):
            path = f"contingents[{index}]"
            if (contingent.absence_type_name, contingent.job_id) not in types:
                raise _unresolved(path + ".absenceTypeName", "absence type")
            for position, name in enumerate(contingent.ignored_absence_type_names):
                if (name, contingent.job_id) not in types:
                    raise _unresolved(
                        f"{path}.ignoredAbsenceTypeNames[{position}]",
                        "absence type",
                    )


def load_backup(
    path: str | os.PathLike[str], *, max_bytes: int | None = None
) -> Backup:
    """Read a backup from a JSON file.

    Args:
        path: Path of the file.
        max_bytes: Optional limit for the file size in bytes, see
            ``Backup.from_file``.

    Returns:
        The parsed backup.

    Raises:
        BackupFileError: If the file cannot be read, is larger than
            ``max_bytes``, is not valid UTF-8 or is not valid JSON.
        BackupFormatError: If the content does not have the expected structure.
        TypeError: If ``max_bytes`` is not an ``int`` or ``None``; a ``bool``
            is rejected.
        ValueError: If ``max_bytes`` is zero or negative.
    """
    return Backup.from_file(path, max_bytes=max_bytes)
