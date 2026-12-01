#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Tests for the Migration and BackupInfo models."""

from __future__ import annotations

import unittest
from dataclasses import FrozenInstanceError, fields
from datetime import UTC, datetime

from stempeluhr.errors import InvalidValueError, MissingFieldError
from stempeluhr.models.meta import BackupInfo, Migration
from tests._factory import make_backup_info, make_migration

_INFO_KEYS = ("os", "device", "bundleVersion", "version", "marketingVersion")


class MigrationTest(unittest.TestCase):
    """Tests for ``Migration.from_dict`` and the resulting model."""

    def test_happy_path(self):
        """Name and date are parsed."""
        migration = Migration.from_dict(make_migration())
        self.assertEqual(migration.name, "Migration A")
        self.assertEqual(migration.date, datetime(2026, 1, 1, tzinfo=UTC))
        self.assertEqual(len(migration.extra), 0)

    def test_missing_key_reports_path(self):
        """A missing required key raises with the path of that key."""
        for key in ("name", "date"):
            with self.subTest(key=key):
                data = make_migration()
                del data[key]
                with self.assertRaises(MissingFieldError) as ctx:
                    Migration.from_dict(data, "migrations[3]")
                self.assertEqual(ctx.exception.path, "migrations[3]." + key)

    def test_null_required(self):
        """A null required value counts as missing."""
        with self.assertRaises(MissingFieldError):
            Migration.from_dict(make_migration(name=None))

    def test_wrong_type(self):
        """A non-string name is rejected."""
        with self.assertRaises(InvalidValueError) as ctx:
            Migration.from_dict(make_migration(name=1), "migrations[0]")
        self.assertEqual(ctx.exception.path, "migrations[0].name")

    def test_bad_date(self):
        """An unparsable date is rejected."""
        with self.assertRaises(InvalidValueError) as ctx:
            Migration.from_dict(make_migration(date="nope"), "migrations[0]")
        self.assertEqual(ctx.exception.path, "migrations[0].date")

    def test_not_a_mapping(self):
        """A non-object entry raises with the path of the entry."""
        with self.assertRaises(InvalidValueError) as ctx:
            Migration.from_dict([], "migrations[1]")
        self.assertEqual(ctx.exception.path, "migrations[1]")

    def test_extra_keys_immutable(self):
        """Unknown keys are kept frozen in ``extra``."""
        migration = Migration.from_dict(make_migration(other=[1, 2]))
        self.assertEqual(migration.extra["other"], (1, 2))
        with self.assertRaises(TypeError):
            migration.extra["new"] = 1

    def test_equality_hash_frozen(self):
        """``extra`` is ignored in comparisons; the model is frozen."""
        first = Migration.from_dict(make_migration())
        second = Migration.from_dict(make_migration(other="x"))
        self.assertEqual(first, second)
        self.assertEqual(hash(first), hash(second))
        self.assertNotIn("other", repr(second))
        with self.assertRaises(FrozenInstanceError):
            first.name = "other"


class BackupInfoTest(unittest.TestCase):
    """Tests for ``BackupInfo.from_dict`` and the resulting model."""

    def test_happy_path(self):
        """The metadata scalars are mapped."""
        info = BackupInfo.from_dict(make_backup_info())
        self.assertEqual(info.os, "OS A")
        self.assertEqual(info.device, "Device A")
        self.assertEqual(info.bundle_version, "1")
        self.assertEqual(info.version, "1")
        self.assertEqual(info.marketing_version, "1.0")

    def test_other_top_level_keys_are_ignored(self):
        """Other keys are ignored and there is no ``extra`` field."""
        info = BackupInfo.from_dict(make_backup_info(jobs=[], tags=[]))
        self.assertEqual(info, BackupInfo.from_dict(make_backup_info()))
        self.assertNotIn("extra", [f.name for f in fields(info)])

    def test_missing_key_reports_path(self):
        """A missing key raises with the bare key as path."""
        for key in _INFO_KEYS:
            with self.subTest(key=key):
                data = make_backup_info()
                del data[key]
                with self.assertRaises(MissingFieldError) as ctx:
                    BackupInfo.from_dict(data)
                self.assertEqual(ctx.exception.path, key)

    def test_null_required(self):
        """A null required value counts as missing."""
        with self.assertRaises(MissingFieldError):
            BackupInfo.from_dict(make_backup_info(version=None))

    def test_wrong_type(self):
        """A non-string scalar is rejected."""
        for key in _INFO_KEYS:
            with self.subTest(key=key):
                with self.assertRaises(InvalidValueError) as ctx:
                    BackupInfo.from_dict(make_backup_info(**{key: 3}))
                self.assertEqual(ctx.exception.path, key)

    def test_version_is_not_parsed(self):
        """The version string is kept as is."""
        info = BackupInfo.from_dict(make_backup_info(version="not.a.number"))
        self.assertEqual(info.version, "not.a.number")

    def test_not_a_mapping(self):
        """Input that is not an object is rejected."""
        with self.assertRaises(InvalidValueError):
            BackupInfo.from_dict([])

    def test_frozen_and_hashable(self):
        """The model is hashable and frozen."""
        info = BackupInfo.from_dict(make_backup_info())
        self.assertEqual(len({info, BackupInfo.from_dict(make_backup_info())}), 1)
        with self.assertRaises(FrozenInstanceError):
            info.os = "other"


if __name__ == "__main__":
    unittest.main()
