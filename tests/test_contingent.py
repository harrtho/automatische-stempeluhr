#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Tests for the ContingentYearEntry model."""

from __future__ import annotations

import unittest
from dataclasses import FrozenInstanceError

from stempeluhr.errors import InvalidValueError, MissingFieldError
from stempeluhr.models.contingent import ContingentYearEntry
from tests._factory import make_contingent_year_entry


class ContingentYearEntryTest(unittest.TestCase):
    """Tests for ``ContingentYearEntry.from_dict`` and the model."""

    def test_happy_path(self):
        """Every key is mapped and an integer value becomes ``float``."""
        entry = ContingentYearEntry.from_dict(make_contingent_year_entry(userValue=28))
        self.assertEqual(entry.year, 2026)
        self.assertEqual(entry.contingent_value, 30.0)
        self.assertEqual(entry.calculated, 25.0)
        self.assertEqual(entry.user_value, 28.0)
        self.assertIsInstance(entry.user_value, float)
        self.assertEqual(len(entry.extra), 0)

    def test_null_and_missing_user_value(self):
        """A null or missing ``userValue`` becomes ``None``."""
        entry = ContingentYearEntry.from_dict(make_contingent_year_entry())
        self.assertIsNone(entry.user_value)
        data = make_contingent_year_entry()
        del data["userValue"]
        self.assertIsNone(ContingentYearEntry.from_dict(data).user_value)

    def test_negative_calculated(self):
        """A negative calculated value is accepted."""
        entry = ContingentYearEntry.from_dict(
            make_contingent_year_entry(calculated=-2.5)
        )
        self.assertEqual(entry.calculated, -2.5)

    def test_bool_rejected(self):
        """Booleans are rejected for numeric fields."""
        for key in ("year", "contingentValue", "calculated", "userValue"):
            with self.subTest(key=key):
                with self.assertRaises(InvalidValueError) as ctx:
                    ContingentYearEntry.from_dict(
                        make_contingent_year_entry(**{key: True}), "entry"
                    )
                self.assertEqual(ctx.exception.path, "entry." + key)

    def test_missing_required_keys_path(self):
        """A missing required key raises with the path of that key."""
        for key in ("year", "contingentValue", "calculated"):
            with self.subTest(key=key):
                data = make_contingent_year_entry()
                del data[key]
                with self.assertRaises(MissingFieldError) as ctx:
                    ContingentYearEntry.from_dict(data, "entry")
                self.assertEqual(ctx.exception.path, "entry." + key)

    def test_extra_frozen_hash_equality(self):
        """``extra`` is ignored in comparisons; the model is frozen."""
        entry = ContingentYearEntry.from_dict(make_contingent_year_entry())
        same = ContingentYearEntry.from_dict(make_contingent_year_entry(futureKey=1))
        self.assertEqual(set(same.extra), {"futureKey"})
        self.assertNotIn("futureKey", repr(same))
        self.assertEqual(entry, same)
        self.assertEqual(hash(entry), hash(same))
        self.assertNotEqual(
            entry, ContingentYearEntry.from_dict(make_contingent_year_entry(year=2025))
        )
        with self.assertRaises(FrozenInstanceError):
            entry.year = 1  # type: ignore[misc]


if __name__ == "__main__":
    unittest.main()
