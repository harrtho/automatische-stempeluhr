#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Tests for the public API of the package."""

from __future__ import annotations

import dataclasses
import unittest

import stempeluhr
from stempeluhr import enums

FORBIDDEN = ("save", "write", "export", "to_json", "to_dict", "dump")
# Data field named by the backup format, an attribute of Backup and not a
# writer. This is the only exemption.
ALLOWED = {"export_definition_templates"}
MODEL_NAMES = [
    "Job",
    "Migration",
    "BackupInfo",
    "AbsenceType",
    "Absence",
    "MonthDay",
    "WorkDay",
    "WorkPlanOptions",
    "WorkPlan",
    "Timer",
    "Location",
    "ContingentYearEntry",
    "Contingent",
    "Preference",
]


class PublicApiTest(unittest.TestCase):
    """Tests for the names exported by ``stempeluhr``."""

    def test_all_names_are_attributes(self):
        """Every name in ``__all__`` exists on the package."""
        for name in stempeluhr.__all__:
            with self.subTest(name=name):
                self.assertTrue(hasattr(stempeluhr, name))

    def test_enums_are_exported(self):
        """The enumerations are listed in ``__all__``."""
        for name in ("LocationAction", "TimerKind", "Weekday", "WorkPlanType"):
            with self.subTest(name=name):
                self.assertIn(name, stempeluhr.__all__)

    def test_enums_are_from_enums_module(self):
        """The exported enums are those of ``stempeluhr.enums``."""
        for name in ("LocationAction", "TimerKind", "Weekday", "WorkPlanType"):
            with self.subTest(name=name):
                self.assertIs(getattr(stempeluhr, name), getattr(enums, name))

    def test_all_is_sorted_without_duplicates(self):
        """``__all__`` is sorted and free of duplicates."""
        self.assertEqual(list(stempeluhr.__all__), sorted(stempeluhr.__all__))
        self.assertEqual(len(set(stempeluhr.__all__)), len(stempeluhr.__all__))

    def test_all_names_are_importable(self):
        """A star import provides every name in ``__all__``."""
        namespace = {}
        exec("from stempeluhr import *", namespace)
        for name in stempeluhr.__all__:
            with self.subTest(name=name):
                self.assertIn(name, namespace)

    def test_expected_names_are_exported(self):
        """Loaders, models and errors are listed in ``__all__``."""
        expected = {"Backup", "load_backup", "RawRecord"}
        expected.update(MODEL_NAMES)
        expected.update(
            n for n in dir(stempeluhr) if n.endswith("Error") and n[0].isupper()
        )
        self.assertEqual(len(expected & set(stempeluhr.__all__)), len(expected))
        self.assertGreaterEqual(len(expected), 23)

    def test_models_are_from_models_package(self):
        """The exported models are those of ``stempeluhr.models``."""
        from stempeluhr import models

        for name in [*MODEL_NAMES, "RawRecord"]:
            with self.subTest(name=name):
                self.assertIs(getattr(stempeluhr, name), getattr(models, name))
        self.assertEqual(list(models.__all__), sorted(models.__all__))

    def test_version_is_str(self):
        """``__version__`` is a string."""
        self.assertIsInstance(stempeluhr.__version__, str)

    def assert_no_writer_name(self, name, owner):
        """Assert that a name does not suggest writing.

        Names in ``ALLOWED`` are exempt.

        Args:
            name: The name to check.
            owner: Where the name was found, used in the failure message.
        """
        if name in ALLOWED:
            return
        for word in FORBIDDEN:
            self.assertNotIn(word, name.lower(), f"{name} on {owner}")

    def test_no_writer_like_exports(self):
        """No package attribute has a writer-like name."""
        for name in dir(stempeluhr):
            if name.startswith("__"):
                continue
            self.assert_no_writer_name(name, "stempeluhr")

    def test_no_writer_like_attributes(self):
        """No exported class has a writer-like attribute or field."""
        for name in stempeluhr.__all__:
            obj = getattr(stempeluhr, name)
            if not isinstance(obj, type):
                continue
            attrs = set(dir(obj))
            if dataclasses.is_dataclass(obj):
                attrs.update(f.name for f in dataclasses.fields(obj))
            for attr in attrs:
                if attr.startswith("__"):
                    continue
                self.assert_no_writer_name(attr, name)


if __name__ == "__main__":
    unittest.main()
