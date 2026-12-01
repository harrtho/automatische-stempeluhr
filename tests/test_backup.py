#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Tests for the ``Backup`` entry point."""

from __future__ import annotations

import copy
import dataclasses
import json
import os
import tempfile
import types
import unittest
import unittest.mock
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

from stempeluhr._frozen import FrozenMapping
from stempeluhr.backup import Backup, load_backup
from stempeluhr.enums import TimerKind
from stempeluhr.errors import (
    BackupError,
    BackupFileError,
    BackupFormatError,
    InvalidValueError,
    MissingFieldError,
    UnresolvedReferenceError,
)
from stempeluhr.models.job import Job
from tests._factory import (
    JOB_ID,
    LOCATION_ID,
    make_absence,
    make_absence_type,
    make_backup_dict,
    make_backup_info,
    make_contingent,
    make_job,
    make_location,
    make_preference,
    make_timer,
    make_work_plan,
)

OTHER_JOB_ID = "00000000-0000-0000-0000-000000000002"
MODELLED = (
    "jobs",
    "work_plans",
    "absences",
    "absence_types",
    "timers",
    "locations",
    "contingents",
    "preferences",
    "migrations",
)
RAW = (
    "tags",
    "day_data",
    "export_definition_templates",
    "scheduled_notifications",
    "overtimes",
)
JSON_KEYS = {
    "jobs": "jobs",
    "work_plans": "workPlans",
    "absences": "absences",
    "absence_types": "absenceTypes",
    "timers": "timers",
    "locations": "locations",
    "contingents": "contingents",
    "preferences": "preferences",
    "migrations": "migrations",
    "tags": "tags",
    "day_data": "dayData",
    "export_definition_templates": "exportDefinitionTemplates",
    "scheduled_notifications": "scheduledNotifications",
    "overtimes": "overtimes",
}


class TempDirTestCase(unittest.TestCase):
    """Base class giving each test its own temporary directory."""

    def setUp(self):
        """Create the temporary directory and schedule its removal."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def write(self, name, content):
        """Write a file into the temporary directory.

        Args:
            name: File name.
            content: Bytes to write.

        Returns:
            Path of the written file.
        """
        path = self.dir / name
        path.write_bytes(content)
        return path


class LoadingTest(TempDirTestCase):
    """Tests for the ways of loading a backup and their errors."""

    def test_from_dict(self):
        """A complete dict yields one entry in every collection."""
        backup = Backup.from_dict(make_backup_dict())
        self.assertEqual(backup.info.os, "OS A")
        for name in MODELLED + RAW:
            value = getattr(backup, name)
            self.assertIsInstance(value, tuple, name)
            self.assertEqual(len(value), 1, name)
        self.assertEqual(backup.jobs[0].name, "Job A")
        self.assertEqual(backup.tags[0]["name"], "Tag A")
        self.assertEqual(len(backup.extra), 0)

    def test_round_trip_from_file(self):
        """All loaders give equal results and leave the file unchanged."""
        data = make_backup_dict()
        text = json.dumps(data)
        path = self.write("backup.json", text.encode("utf-8"))
        before = path.read_bytes()
        expected = Backup.from_dict(data)
        self.assertEqual(Backup.from_file(path), expected)
        self.assertEqual(Backup.from_file(str(path)), expected)
        self.assertEqual(load_backup(path), expected)
        self.assertEqual(Backup.from_json(text), expected)
        self.assertEqual(path.read_bytes(), before)

    def test_from_file_accepts_pathlike(self):
        """Any ``os.PathLike`` object is accepted as a path."""

        class Wrapper(os.PathLike):
            """Minimal ``os.PathLike`` implementation."""

            def __init__(self, path):
                """Remember the path to wrap.

                Args:
                    path: The wrapped path.
                """
                self.path = path

            def __fspath__(self):
                """Return the wrapped path as a string."""
                return str(self.path)

        path = self.write("backup.json", json.dumps(make_backup_dict()).encode())
        self.assertEqual(len(load_backup(Wrapper(path)).jobs), 1)

    def test_bom_file(self):
        """A file starting with a UTF-8 byte order mark can be loaded."""
        content = b"\xef\xbb\xbf" + json.dumps(make_backup_dict()).encode("utf-8")
        path = self.write("bom.json", content)
        self.assertEqual(len(Backup.from_file(path).jobs), 1)

    def test_missing_file(self):
        """A missing file raises ``BackupFileError`` with its cause."""
        with self.assertRaises(BackupFileError) as ctx:
            Backup.from_file(self.dir / "missing.json")
        self.assertIsInstance(ctx.exception.__cause__, OSError)

    def test_directory_path(self):
        """A directory path raises ``BackupFileError`` with its cause."""
        with self.assertRaises(BackupFileError) as ctx:
            Backup.from_file(self.dir)
        self.assertIsInstance(ctx.exception.__cause__, OSError)

    def test_invalid_json_file(self):
        """Invalid JSON raises without leaking the file content."""
        path = self.write("bad.json", b'{"secret-content": ')
        with self.assertRaises(BackupFileError) as ctx:
            Backup.from_file(path)
        self.assertNotIn("secret-content", str(ctx.exception))
        self.assertIsInstance(ctx.exception.__cause__, json.JSONDecodeError)

    def test_invalid_utf8_file(self):
        """Invalid UTF-8 raises without leaking the file content."""
        path = self.write("bad.json", b'{"secret-content": "\xff\xfe"}')
        with self.assertRaises(BackupFileError) as ctx:
            Backup.from_file(path)
        self.assertNotIn("secret-content", str(ctx.exception))
        self.assertIsInstance(ctx.exception.__cause__, UnicodeDecodeError)

    def test_invalid_json_text(self):
        """Invalid JSON text raises ``BackupFileError``."""
        with self.assertRaises(BackupFileError):
            Backup.from_json("not json")

    def test_invalid_utf8_bytes(self):
        """Invalid UTF-8 bytes raise ``BackupFileError``."""
        for content in (b"\xff", b'{"a":"\xff"}'):
            with self.assertRaises(BackupFileError) as ctx:
                Backup.from_json(content)
            self.assertEqual(str(ctx.exception), "backup is not valid UTF-8")
            self.assertIsInstance(ctx.exception.__cause__, UnicodeDecodeError)

    def test_huge_number_from_json(self):
        """An oversized number in JSON text raises ``BackupFileError``."""
        text = '{"version": ' + "1" * 5000 + "}"
        with self.assertRaises(BackupFileError) as ctx:
            Backup.from_json(text)
        self.assertEqual(str(ctx.exception), "backup is not valid JSON")
        self.assertIsInstance(ctx.exception.__cause__, ValueError)

    def test_huge_number_from_file(self):
        """An oversized number in a file raises ``BackupFileError``."""
        path = self.write("big.json", b'{"version": ' + b"1" * 5000 + b"}")
        with self.assertRaises(BackupFileError):
            Backup.from_file(path)

    def test_embedded_nul_in_path(self):
        """A path containing NUL raises ``BackupFileError``."""
        with self.assertRaises(BackupFileError) as ctx:
            Backup.from_file("bad\0name.json")
        self.assertIsInstance(ctx.exception.__cause__, ValueError)

    def test_non_object_top_level(self):
        """A top level that is not an object is rejected."""
        for value in ([], "text", 1, None):
            with self.assertRaises(InvalidValueError) as ctx:
                Backup.from_dict(value)
            self.assertEqual(ctx.exception.path, "")
        with self.assertRaises(InvalidValueError):
            Backup.from_json("[]")

    def test_unknown_top_level_key_lands_in_extra(self):
        """Unknown top-level keys are frozen into ``extra`` only."""
        backup = Backup.from_dict(make_backup_dict(futureThing={"a": [1, {"b": 2}]}))
        self.assertEqual(set(backup.extra), {"futureThing"})
        self.assertIsInstance(backup.extra, FrozenMapping)
        self.assertIsInstance(backup.extra["futureThing"], FrozenMapping)
        self.assertEqual(backup.extra["futureThing"]["a"][0], 1)
        for name in MODELLED + RAW:
            self.assertEqual(len(getattr(backup, name)), 1, name)
        self.assertEqual(backup, Backup.from_dict(make_backup_dict()))
        self.assertNotIn("futureThing", repr(backup))

    def test_missing_collection_key_gives_empty_tuple(self):
        """A missing collection key gives an empty tuple."""
        for name, key in JSON_KEYS.items():
            data = make_backup_dict()
            del data[key]
            self.assertEqual(getattr(Backup.from_dict(data), name), (), key)

    def test_null_collection_gives_empty_tuple(self):
        """A null collection gives an empty tuple."""
        for name, key in JSON_KEYS.items():
            backup = Backup.from_dict(make_backup_dict(**{key: None}))
            self.assertEqual(getattr(backup, name), (), key)

    def test_non_list_collection(self):
        """A collection that is not a list raises with its key as path."""
        for name, key in JSON_KEYS.items():
            with self.assertRaises(InvalidValueError) as ctx:
                Backup.from_dict(make_backup_dict(**{key: {}}))
            self.assertEqual(ctx.exception.path, key, name)

    def test_required_info_scalar(self):
        """Each metadata scalar is required."""
        for key in ("os", "device", "bundleVersion", "version", "marketingVersion"):
            data = make_backup_dict()
            del data[key]
            with self.assertRaises(MissingFieldError) as ctx:
                Backup.from_dict(data)
            self.assertEqual(ctx.exception.path, key)

    def test_error_path_of_list_entry(self):
        """Error paths carry the index of the faulty entry."""
        data = make_backup_dict(timers=[make_timer(), make_timer(startDate="garbage")])
        with self.assertRaises(InvalidValueError) as ctx:
            Backup.from_dict(data)
        self.assertEqual(ctx.exception.path, "timers[1].startDate")

    def test_error_path_of_other_entries(self):
        """Modelled and raw collections both report indexed paths."""
        with self.assertRaises(MissingFieldError) as ctx:
            Backup.from_dict(make_backup_dict(jobs=[make_job(name=None)]))
        self.assertEqual(ctx.exception.path, "jobs[0].name")
        with self.assertRaises(InvalidValueError) as ctx:
            Backup.from_dict(make_backup_dict(tags=[1]))
        self.assertEqual(ctx.exception.path, "tags[0]")

    def test_input_is_not_aliased(self):
        """Changing the input afterwards does not change the backup."""
        data = make_backup_dict()
        backup = Backup.from_dict(data)
        data["tags"][0]["name"] = "changed"
        data["jobs"].append(make_job())
        self.assertEqual(backup.tags[0]["name"], "Tag A")
        self.assertEqual(len(backup.jobs), 1)

    def test_loading_dangling_references_succeeds(self):
        """Loading does not check references between entries."""
        data = make_backup_dict(
            timers=[make_timer(jobId=OTHER_JOB_ID, locationId="missing")],
            absences=[make_absence(type="Missing")],
            preferences=[make_preference(jobId=OTHER_JOB_ID)],
            contingents=[make_contingent(absenceTypeName="Missing")],
        )
        backup = Backup.from_dict(data)
        self.assertEqual(len(backup.timers), 1)


class MaxBytesTest(TempDirTestCase):
    """Tests for the ``max_bytes`` limit of the loaders."""

    @staticmethod
    def _text(**overrides):
        """Return a compact JSON document of a synthetic backup."""
        return json.dumps(
            make_backup_dict(**overrides), separators=(",", ":"), ensure_ascii=False
        )

    def test_none_means_no_limit(self):
        """Without a limit, behaviour is unchanged."""
        text = self._text()
        path = self.write("backup.json", text.encode("utf-8"))
        expected = Backup.from_dict(make_backup_dict())
        self.assertEqual(Backup.from_json(text, max_bytes=None), expected)
        self.assertEqual(Backup.from_file(path, max_bytes=None), expected)
        self.assertEqual(load_backup(path, max_bytes=None), expected)

    def test_exactly_at_limit_is_accepted(self):
        """A document of exactly ``max_bytes`` bytes loads."""
        text = self._text()
        raw = text.encode("utf-8")
        path = self.write("backup.json", raw)
        expected = Backup.from_dict(make_backup_dict())
        self.assertEqual(Backup.from_json(text, max_bytes=len(raw)), expected)
        self.assertEqual(Backup.from_json(raw, max_bytes=len(raw)), expected)
        self.assertEqual(Backup.from_file(path, max_bytes=len(raw)), expected)
        self.assertEqual(load_backup(path, max_bytes=len(raw)), expected)

    def test_one_over_limit_is_rejected(self):
        """A document one byte over the limit raises ``BackupFileError``."""
        text = self._text()
        raw = text.encode("utf-8")
        path = self.write("backup.json", raw)
        limit = len(raw) - 1
        calls = (
            lambda: Backup.from_json(text, max_bytes=limit),
            lambda: Backup.from_json(raw, max_bytes=limit),
            lambda: Backup.from_file(path, max_bytes=limit),
            lambda: load_backup(path, max_bytes=limit),
        )
        for call in calls:
            with self.assertRaises(BackupFileError) as ctx:
                call()
            self.assertIn("max_bytes", str(ctx.exception))

    def test_multibyte_characters_count_as_bytes(self):
        """The limit counts UTF-8 bytes, not characters."""
        text = self._text(device="ä€\U0001f600")
        raw = text.encode("utf-8")
        self.assertGreater(len(raw), len(text))
        path = self.write("backup.json", raw)
        self.assertEqual(
            Backup.from_json(text, max_bytes=len(raw)).info.device, "ä€\U0001f600"
        )
        self.assertEqual(
            Backup.from_file(path, max_bytes=len(raw)).info.device, "ä€\U0001f600"
        )
        with self.assertRaises(BackupFileError):
            Backup.from_json(text, max_bytes=len(text))
        with self.assertRaises(BackupFileError):
            Backup.from_json(text, max_bytes=len(raw) - 1)
        with self.assertRaises(BackupFileError):
            Backup.from_file(path, max_bytes=len(raw) - 1)

    def test_bom_counts_towards_file_limit(self):
        """A byte order mark is part of the file size."""
        raw = b"\xef\xbb\xbf" + self._text().encode("utf-8")
        path = self.write("bom.json", raw)
        self.assertEqual(len(Backup.from_file(path, max_bytes=len(raw)).jobs), 1)
        with self.assertRaises(BackupFileError):
            Backup.from_file(path, max_bytes=len(raw) - 1)

    def test_lone_surrogate_does_not_hide_size_check(self):
        """A string that cannot be encoded strictly is still measured."""
        with self.assertRaises(BackupFileError) as ctx:
            Backup.from_json('"\ud800"', max_bytes=2)
        self.assertIn("max_bytes", str(ctx.exception))

    def test_growing_file_cannot_defeat_the_limit(self):
        """Only ``max_bytes + 1`` bytes are read even if the size lies."""
        raw = self._text().encode("utf-8")
        path = self.write("grown.json", raw)
        limit = len(raw) - 1
        real = os.fstat

        def small(fd):
            """Report a size within the limit, like before the file grew."""
            result = real(fd)
            return os.stat_result((result.st_mode, *result[1:6], 1, *result[7:]))

        with (
            unittest.mock.patch("stempeluhr.backup.os.fstat", small),
            self.assertRaises(BackupFileError) as ctx,
        ):
            Backup.from_file(path, max_bytes=limit)
        self.assertIn("max_bytes", str(ctx.exception))

    def test_read_is_bounded(self):
        """The file is read in one call of at most ``max_bytes + 1`` bytes."""
        opened = unittest.mock.mock_open(read_data=b" " * 1000)
        with (
            unittest.mock.patch.object(Path, "open", opened),
            unittest.mock.patch(
                "stempeluhr.backup.os.fstat",
                return_value=types.SimpleNamespace(st_size=0),
            ),
            self.assertRaises(BackupFileError),
        ):
            Backup.from_file(self.dir / "big.json", max_bytes=10)
        opened.return_value.read.assert_called_once_with(11)

    def test_invalid_max_bytes(self):
        """Zero and negative limits raise ``ValueError``, other types ``TypeError``."""
        path = self.write("backup.json", self._text().encode("utf-8"))
        loaders = (
            lambda m: Backup.from_json("{}", max_bytes=m),
            lambda m: Backup.from_file(path, max_bytes=m),
            lambda m: load_backup(path, max_bytes=m),
        )
        for load in loaders:
            for bad in (0, -1):
                with self.subTest(bad=bad), self.assertRaises(ValueError):
                    load(bad)
            for bad in (True, False, 1.5, "10"):
                with self.subTest(bad=bad), self.assertRaises(TypeError):
                    load(bad)

    def test_invalid_max_bytes_checked_before_reading(self):
        """The argument is validated even if the file does not exist."""
        with self.assertRaises(ValueError):
            Backup.from_file(self.dir / "missing.json", max_bytes=0)

    def test_limit_is_keyword_only(self):
        """``max_bytes`` cannot be passed positionally."""
        with self.assertRaises(TypeError):
            Backup.from_json("{}", 10)  # type: ignore[misc]


class RecursionTest(unittest.TestCase):
    """Tests that excessive nesting surfaces as a ``BackupError``."""

    def test_deeply_nested_record_in_from_dict(self):
        """A deeply nested record raises ``InvalidValueError``."""
        nested = {}
        for _ in range(1500):
            nested = {"a": nested}
        with self.assertRaises(BackupError) as ctx:
            Backup.from_dict(make_backup_dict(tags=[nested]))
        self.assertIsInstance(ctx.exception, InvalidValueError)
        self.assertEqual(ctx.exception.path, "")
        self.assertIsInstance(ctx.exception.__cause__, RecursionError)

    def test_deeply_nested_text_in_from_json(self):
        # The depth that triggers RecursionError depends on the interpreter, so
        # only a BackupError is required, not a specific error or path.
        text = "[" * 100000 + "]" * 100000
        with self.assertRaises(BackupError):
            Backup.from_json(text)
        text = '{"tags": [' + '{"a":' * 100000 + "1" + "}" * 100000 + "]}"
        with self.assertRaises(BackupError):
            Backup.from_json(text)


class ImmutabilityTest(unittest.TestCase):
    """Tests that a loaded backup is read-only."""

    def setUp(self):
        """Load a fresh synthetic backup."""
        self.backup = Backup.from_dict(make_backup_dict())

    def test_frozen(self):
        """Public and private attributes cannot be reassigned."""
        with self.assertRaises(dataclasses.FrozenInstanceError):
            self.backup.jobs = ()
        index = self.backup._jobs_by_id
        # The indexes are no fields. For those, some CPython releases raise
        # TypeError from a frozen slots dataclass.
        with self.assertRaises((dataclasses.FrozenInstanceError, TypeError)):
            self.backup._jobs_by_id = {}
        self.assertIs(self.backup._jobs_by_id, index)

    def test_collections_are_tuples(self):
        """Collections and filtered views are tuples."""
        for name in MODELLED + RAW:
            self.assertIsInstance(getattr(self.backup, name), tuple, name)
        self.assertIsInstance(self.backup.work_timers, tuple)
        self.assertIsInstance(self.backup.pause_timers, tuple)
        self.assertIsInstance(self.backup.timers_for_job(JOB_ID), tuple)

    def test_indexes_are_read_only(self):
        """The lookup indexes cannot be modified."""
        with self.assertRaises(TypeError):
            self.backup._jobs_by_id["x"] = None

    def test_equality_and_hash(self):
        """Equal data gives equal backups; indexes are not in ``repr``."""
        other = Backup.from_dict(make_backup_dict())
        self.assertEqual(self.backup, other)
        self.assertEqual(hash(self.backup), hash(other))
        self.assertNotIn("_jobs_by_id", repr(self.backup))

    def test_no_writer_attributes(self):
        """``Backup`` has no attribute whose name suggests writing."""
        forbidden = ("save", "write", "export", "to_json", "to_dict", "dump")
        # A data field named by the backup format, not a writer.
        allowed = {"export_definition_templates"}
        for obj in (Backup, self.backup):
            for name in dir(obj):
                if name in allowed:
                    continue
                for word in forbidden:
                    self.assertNotIn(word, name.lower(), name)


class CopyTest(unittest.TestCase):
    """Tests for copying and replacing backups."""

    def test_copy_copy(self):
        """A shallow copy is equal and its lookups work."""
        backup = Backup.from_dict(make_backup_dict())
        clone = copy.copy(backup)
        self.assertEqual(clone, backup)
        self.assertEqual(clone.job(JOB_ID).name, "Job A")

    def test_replace_rebuilds_indexes(self):
        """``dataclasses.replace`` builds new lookup indexes."""
        backup = Backup.from_dict(make_backup_dict())
        replaced = dataclasses.replace(
            backup, jobs=(Job.from_dict(make_job(exportId=OTHER_JOB_ID), "jobs[0]"),)
        )
        self.assertIsNone(backup.job(OTHER_JOB_ID))
        self.assertIsNotNone(replaced.job(OTHER_JOB_ID))
        self.assertIsNone(replaced.job(JOB_ID))
        self.assertIsNot(replaced._jobs_by_id, backup._jobs_by_id)


class LookupTest(unittest.TestCase):
    """Tests for the lookup methods and filtered views."""

    def test_job(self):
        """A job is found by id; an unknown id gives ``None``."""
        backup = Backup.from_dict(make_backup_dict())
        self.assertEqual(backup.job(JOB_ID).name, "Job A")
        self.assertIsNone(backup.job(OTHER_JOB_ID))

    def test_job_duplicates_first_wins(self):
        """The first of two jobs with the same id is returned."""
        backup = Backup.from_dict(
            make_backup_dict(jobs=[make_job(name="First"), make_job(name="Second")])
        )
        self.assertEqual(backup.job(JOB_ID).name, "First")
        self.assertEqual(len(backup.jobs), 2)

    def test_location(self):
        """The first matching location wins; unknown ids give ``None``."""
        backup = Backup.from_dict(
            make_backup_dict(
                locations=[
                    make_location(name="First"),
                    make_location(name="Second"),
                ]
            )
        )
        self.assertEqual(backup.location(LOCATION_ID).name, "First")
        self.assertIsNone(backup.location("missing"))

    def test_absence_type(self):
        """Absence types are found by label and job id together."""
        backup = Backup.from_dict(
            make_backup_dict(
                absenceTypes=[
                    make_absence_type(colorHex="#111111"),
                    make_absence_type(colorHex="#222222"),
                    make_absence_type(jobId=OTHER_JOB_ID, colorHex="#333333"),
                ]
            )
        )
        self.assertEqual(backup.absence_type("Vacation A", JOB_ID).color_hex, "#111111")
        self.assertEqual(
            backup.absence_type("Vacation A", OTHER_JOB_ID).color_hex, "#333333"
        )
        self.assertIsNone(backup.absence_type("Other", JOB_ID))

    def test_preference_global_vs_job(self):
        """Global and job preferences with the same key are distinct."""
        backup = Backup.from_dict(
            make_backup_dict(
                preferences=[
                    make_preference(value="1"),
                    make_preference(value="2", jobId=JOB_ID),
                    make_preference(value="3"),
                ]
            )
        )
        self.assertEqual(backup.preference("preference.a").value, "1")
        self.assertEqual(backup.preference("preference.a", None).value, "1")
        self.assertEqual(backup.preference("preference.a", JOB_ID).value, "2")
        self.assertIsNone(backup.preference("preference.a", OTHER_JOB_ID))
        self.assertIsNone(backup.preference("other"))

    def test_for_job_lookups(self):
        """The per-job lookups return only entries of that job."""
        backup = Backup.from_dict(
            make_backup_dict(
                timers=[
                    make_timer(comment="a"),
                    make_timer(jobId=OTHER_JOB_ID, comment="b"),
                    make_timer(comment="c"),
                ],
                workPlans=[make_work_plan(), make_work_plan(jobId=OTHER_JOB_ID)],
                absences=[make_absence(), make_absence(jobId=OTHER_JOB_ID)],
            )
        )
        self.assertEqual([t.comment for t in backup.timers_for_job(JOB_ID)], ["a", "c"])
        self.assertEqual(len(backup.timers_for_job(OTHER_JOB_ID)), 1)
        self.assertEqual(backup.timers_for_job("missing"), ())
        self.assertEqual(len(backup.work_plans_for_job(OTHER_JOB_ID)), 1)
        self.assertEqual(len(backup.absences_for_job(JOB_ID)), 1)

    def test_work_and_pause_timers_keep_file_order(self):
        """Timers are split by kind without being sorted."""
        backup = Backup.from_dict(
            make_backup_dict(
                timers=[
                    make_timer(comment="t2", startDate="2026-03-05T08:00:00.000Z"),
                    make_timer(type="pause", comment="p1"),
                    make_timer(comment="t1", startDate="2026-03-01T08:00:00.000Z"),
                    make_timer(type="pause", comment="p2"),
                    make_timer(type="other", comment="x"),
                ]
            )
        )
        self.assertEqual(
            [t.comment for t in backup.timers], ["t2", "p1", "t1", "p2", "x"]
        )
        self.assertEqual([t.comment for t in backup.work_timers], ["t2", "t1"])
        self.assertEqual([t.comment for t in backup.pause_timers], ["p1", "p2"])
        self.assertTrue(all(t.kind is TimerKind.PAUSE for t in backup.pause_timers))


class TimerQueryTest(unittest.TestCase):
    """Tests for ``timers_between`` and ``running_timers``."""

    @staticmethod
    def _backup():
        """Build a backup with timers deliberately out of order."""
        return Backup.from_dict(
            make_backup_dict(
                timers=[
                    make_timer(comment="c", startDate="2026-03-03T08:00:00.000Z"),
                    make_timer(comment="a", startDate="2026-03-01T08:00:00.000Z"),
                    make_timer(
                        comment="b",
                        type="pause",
                        startDate="2026-03-02T08:00:00.000Z",
                        endDate=None,
                    ),
                    make_timer(
                        comment="d",
                        jobId=OTHER_JOB_ID,
                        startDate="2026-03-02T09:00:00.000Z",
                        endDate=None,
                    ),
                    make_timer(
                        comment="e",
                        type="other",
                        startDate="2026-03-02T10:00:00.000Z",
                    ),
                ]
            )
        )

    @staticmethod
    def _comments(timers):
        """Return the comments of the given timers."""
        return [t.comment for t in timers]

    def test_range_is_half_open_and_keeps_file_order(self):
        """The start is included, the end excluded; nothing is sorted."""
        result = self._backup().timers_between(
            datetime(2026, 3, 1, 8, tzinfo=UTC), datetime(2026, 3, 3, 8, tzinfo=UTC)
        )
        self.assertEqual(self._comments(result), ["a", "b", "d", "e"])

    def test_boundaries(self):
        """A timer exactly at ``end`` is out, exactly at ``start`` is in."""
        backup = self._backup()
        at = datetime(2026, 3, 3, 8, tzinfo=UTC)
        after = backup.timers_between(at, at + timedelta(days=1))
        self.assertEqual(self._comments(after), ["c"])
        before = backup.timers_between(at - timedelta(days=1), at)
        self.assertEqual(self._comments(before), ["b", "d", "e"])

    def test_adjacent_ranges_do_not_overlap(self):
        """Splitting a range at a point selects every timer exactly once."""
        backup = self._backup()
        low = datetime(2026, 3, 1, tzinfo=UTC)
        mid = datetime(2026, 3, 2, 9, tzinfo=UTC)
        high = datetime(2026, 3, 4, tzinfo=UTC)
        both = backup.timers_between(low, mid) + backup.timers_between(mid, high)
        self.assertEqual(sorted(self._comments(both)), ["a", "b", "c", "d", "e"])

    def test_job_and_kind_filters(self):
        """The optional filters narrow the selection and combine."""
        backup = self._backup()
        low = datetime(2026, 1, 1, tzinfo=UTC)
        high = datetime(2027, 1, 1, tzinfo=UTC)
        by_job = backup.timers_between(low, high, job_id=OTHER_JOB_ID)
        self.assertEqual(self._comments(by_job), ["d"])
        by_kind = backup.timers_between(low, high, kind=TimerKind.PAUSE)
        self.assertEqual(self._comments(by_kind), ["b"])
        both = backup.timers_between(
            low, high, job_id=OTHER_JOB_ID, kind=TimerKind.PAUSE
        )
        self.assertEqual(both, ())
        self.assertEqual(backup.timers_between(low, high, job_id="missing"), ())

    def test_filters_are_keyword_only(self):
        """``job_id`` and ``kind`` cannot be passed positionally."""
        now = datetime(2026, 1, 1, tzinfo=UTC)
        with self.assertRaises(TypeError):
            self._backup().timers_between(now, now, JOB_ID)  # type: ignore[misc]

    def test_non_utc_aware_datetimes_are_accepted(self):
        """Bounds in another time zone are compared as instants."""
        plus_two = timezone(timedelta(hours=2))
        result = self._backup().timers_between(
            datetime(2026, 3, 2, 10, tzinfo=plus_two),
            datetime(2026, 3, 2, 12, tzinfo=plus_two),
        )
        self.assertEqual(self._comments(result), ["b", "d"])

    def test_naive_datetimes_rejected(self):
        """A naive bound raises ``ValueError`` naming the argument."""
        aware = datetime(2026, 3, 1, tzinfo=UTC)
        naive = datetime(2026, 3, 1)
        backup = self._backup()
        with self.assertRaisesRegex(ValueError, "start must be timezone-aware"):
            backup.timers_between(naive, aware)
        with self.assertRaisesRegex(ValueError, "end must be timezone-aware"):
            backup.timers_between(aware, naive)

    def test_non_datetime_rejected(self):
        """A bound that is not a datetime raises ``TypeError``."""
        aware = datetime(2026, 3, 1, tzinfo=UTC)
        backup = self._backup()
        with self.assertRaises(TypeError):
            backup.timers_between("2026-03-01", aware)  # type: ignore[arg-type]
        with self.assertRaises(TypeError):
            backup.timers_between(aware, None)  # type: ignore[arg-type]

    def test_empty_or_reversed_range_gives_empty_tuple(self):
        """``start >= end`` selects nothing and raises nothing."""
        backup = self._backup()
        low = datetime(2026, 1, 1, tzinfo=UTC)
        high = datetime(2027, 1, 1, tzinfo=UTC)
        self.assertEqual(backup.timers_between(low, low), ())
        self.assertEqual(backup.timers_between(high, low), ())

    def test_no_timers(self):
        """An empty backup gives empty tuples."""
        backup = Backup.from_dict(make_backup_dict(timers=[]))
        now = datetime(2026, 1, 1, tzinfo=UTC)
        self.assertEqual(backup.timers_between(now, now + timedelta(days=1)), ())
        self.assertEqual(backup.running_timers(), ())

    def test_running_timers(self):
        """Timers without an end are returned in file order, any kind."""
        backup = self._backup()
        self.assertEqual(self._comments(backup.running_timers()), ["b", "d"])

    def test_results_are_tuples(self):
        """Both queries return tuples."""
        backup = self._backup()
        now = datetime(2026, 1, 1, tzinfo=UTC)
        self.assertIsInstance(backup.timers_between(now, now), tuple)
        self.assertIsInstance(backup.running_timers(), tuple)


class ValidateTest(unittest.TestCase):
    """Tests for ``Backup.validate``."""

    def assert_unresolved(self, data, path):
        """Assert that validation fails at a path without leaking values.

        Args:
            data: The backup as a dict.
            path: Expected path of the dangling reference.
        """
        backup = Backup.from_dict(data)
        with self.assertRaises(UnresolvedReferenceError) as ctx:
            backup.validate()
        self.assertEqual(ctx.exception.path, path)
        self.assertIsInstance(ctx.exception, BackupFormatError)
        message = str(ctx.exception)
        for value in (JOB_ID, OTHER_JOB_ID, LOCATION_ID, "Missing"):
            self.assertNotIn(value, message)

    def test_consistent_backup_passes(self):
        """A consistent backup validates."""
        self.assertIsNone(Backup.from_dict(make_backup_dict()).validate())

    def test_empty_collections_pass(self):
        """A backup without any collections validates."""
        self.assertIsNone(Backup.from_dict(make_backup_info()).validate())

    def test_global_preference_passes(self):
        """A preference without a job id validates."""
        data = make_backup_dict(preferences=[make_preference(jobId=None)])
        Backup.from_dict(data).validate()

    def test_dangling_job_references(self):
        """An unknown ``jobId`` is reported for every collection."""
        cases = {
            "workPlans": make_work_plan(jobId=OTHER_JOB_ID),
            "absences": make_absence(jobId=OTHER_JOB_ID),
            "absenceTypes": make_absence_type(jobId=OTHER_JOB_ID),
            "timers": make_timer(jobId=OTHER_JOB_ID),
            "locations": make_location(jobId=OTHER_JOB_ID),
            "contingents": make_contingent(jobId=OTHER_JOB_ID),
            "preferences": make_preference(jobId=OTHER_JOB_ID),
        }
        for key, entry in cases.items():
            data = make_backup_dict()
            data[key] = [*copy.deepcopy(data[key]), entry]
            self.assert_unresolved(data, f"{key}[1].jobId")

    def test_timer_path_index(self):
        """The reported path carries the index of the faulty timer."""
        data = make_backup_dict(
            timers=[make_timer(), make_timer(), make_timer(), make_timer(jobId="x")]
        )
        self.assert_unresolved(data, "timers[3].jobId")

    def test_dangling_timer_location(self):
        """An unknown timer location is reported."""
        data = make_backup_dict(timers=[make_timer(locationId="missing")])
        self.assert_unresolved(data, "timers[0].locationId")

    def test_timer_without_location_passes(self):
        """A timer without a location validates."""
        Backup.from_dict(make_backup_dict(timers=[make_timer()])).validate()

    def test_dangling_absence_type(self):
        """An unknown absence type of an absence is reported."""
        data = make_backup_dict(absences=[make_absence(type="Missing")])
        self.assert_unresolved(data, "absences[0].type")

    def test_absence_type_of_other_job(self):
        """An absence type of another job does not resolve."""
        data = make_backup_dict(
            jobs=[make_job(), make_job(exportId=OTHER_JOB_ID)],
            absences=[make_absence(jobId=OTHER_JOB_ID)],
        )
        self.assert_unresolved(data, "absences[0].type")

    def test_dangling_contingent_absence_type(self):
        """An unknown absence type of a contingent is reported."""
        data = make_backup_dict(
            contingents=[make_contingent(absenceTypeName="Missing")]
        )
        self.assert_unresolved(data, "contingents[0].absenceTypeName")

    def test_dangling_ignored_absence_type(self):
        """An unknown ignored absence type is reported with its index."""
        data = make_backup_dict(
            contingents=[
                make_contingent(ignoredAbsenceTypeNames=["Vacation A", "Missing"])
            ]
        )
        self.assert_unresolved(data, "contingents[0].ignoredAbsenceTypeNames[1]")

    def test_dangling_contingent_job_id(self):
        """An unknown ``jobId`` of a contingent is reported."""
        data = make_backup_dict(contingents=[make_contingent(jobId=OTHER_JOB_ID)])
        self.assert_unresolved(data, "contingents[0].jobId")

    def test_duplicate_absence_type_labels_pass(self):
        """Duplicate absence type labels are not an error."""
        data = make_backup_dict(
            absenceTypes=[
                make_absence_type(colorHex="#111111"),
                make_absence_type(colorHex="#222222"),
            ]
        )
        Backup.from_dict(data).validate()

    def test_valid_ignored_absence_type_passes(self):
        """A known ignored absence type validates."""
        data = make_backup_dict(
            contingents=[make_contingent(ignoredAbsenceTypeNames=["Vacation A"])]
        )
        Backup.from_dict(data).validate()


if __name__ == "__main__":
    unittest.main()
