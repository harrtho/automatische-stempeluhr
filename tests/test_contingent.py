#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Tests for the Contingent and ContingentYearEntry models."""

from __future__ import annotations

import unittest
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

from stempeluhr.errors import InvalidValueError, MissingFieldError
from stempeluhr.models.contingent import Contingent, ContingentYearEntry
from tests._factory import JOB_ID, make_contingent, make_contingent_year_entry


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


class ContingentTest(unittest.TestCase):
    """Tests for ``Contingent.from_dict`` and the resulting model."""

    def test_happy_path(self):
        """Every key is mapped and list order is kept."""
        contingent = Contingent.from_dict(
            make_contingent(
                ignoredAbsenceTypeNames=["Sick A", "Holiday A"],
                contigentYearEntries=[
                    make_contingent_year_entry(year=2027),
                    make_contingent_year_entry(year=2026, userValue=1.5),
                ],
            )
        )
        self.assertEqual(contingent.name, "Contingent A")
        self.assertEqual(contingent.amount, 30.0)
        self.assertEqual(contingent.absence_type_name, "Vacation A")
        self.assertEqual(contingent.ignored_absence_type_names, ("Sick A", "Holiday A"))
        self.assertEqual([e.year for e in contingent.year_entries], [2027, 2026])
        self.assertEqual(contingent.year_entries[1].user_value, 1.5)
        self.assertIsInstance(contingent.year_entries, tuple)
        self.assertEqual(contingent.created_at, datetime(2026, 1, 1, tzinfo=UTC))
        self.assertEqual(contingent.job_id, JOB_ID)
        self.assertEqual(len(contingent.extra), 0)

    def test_empty_lists(self):
        """Empty lists become empty tuples."""
        contingent = Contingent.from_dict(
            make_contingent(ignoredAbsenceTypeNames=[], contigentYearEntries=[])
        )
        self.assertEqual(contingent.ignored_absence_type_names, ())
        self.assertEqual(contingent.year_entries, ())

    def test_typo_key_is_parsed(self):
        """The misspelled ``contigentYearEntries`` key is parsed."""
        data = make_contingent()
        self.assertIn("contigentYearEntries", data)
        contingent = Contingent.from_dict(data)
        self.assertEqual(len(contingent.year_entries), 1)
        self.assertNotIn("contigentYearEntries", contingent.extra)

    def test_correctly_spelled_key_rejected(self):
        """The correct spelling alone does not satisfy the field."""
        data = make_contingent()
        data["contingentYearEntries"] = data.pop("contigentYearEntries")
        with self.assertRaises(MissingFieldError) as ctx:
            Contingent.from_dict(data, "contingents[0]")
        self.assertEqual(ctx.exception.path, "contingents[0].contigentYearEntries")

    def test_correct_spelling_lands_in_extra_when_typo_present(self):
        """The correctly spelled key is treated as unknown."""
        contingent = Contingent.from_dict(
            make_contingent(contingentYearEntries=[make_contingent_year_entry()])
        )
        self.assertEqual(set(contingent.extra), {"contingentYearEntries"})
        self.assertEqual(len(contingent.year_entries), 1)

    def test_missing_required_keys_path(self):
        """A missing required key raises with the path of that key."""
        for key in (
            "name",
            "amount",
            "absenceTypeName",
            "ignoredAbsenceTypeNames",
            "contigentYearEntries",
            "createdAt",
            "jobId",
        ):
            with self.subTest(key=key):
                data = make_contingent()
                del data[key]
                with self.assertRaises(MissingFieldError) as ctx:
                    Contingent.from_dict(data, "contingents[1]")
                self.assertEqual(ctx.exception.path, "contingents[1]." + key)

    def test_non_str_ignored_name_rejected(self):
        """A non-string ignored name raises with its index."""
        with self.assertRaises(InvalidValueError) as ctx:
            Contingent.from_dict(
                make_contingent(ignoredAbsenceTypeNames=["A", 5]), "contingents[0]"
            )
        self.assertEqual(
            ctx.exception.path, "contingents[0].ignoredAbsenceTypeNames[1]"
        )

    def test_non_list_ignored_names_rejected(self):
        """Ignored names that are not a list are rejected."""
        with self.assertRaises(InvalidValueError) as ctx:
            Contingent.from_dict(
                make_contingent(ignoredAbsenceTypeNames="A"), "contingents[0]"
            )
        self.assertEqual(ctx.exception.path, "contingents[0].ignoredAbsenceTypeNames")

    def test_invalid_year_entry_path(self):
        """Errors in a year entry carry its index and key."""
        entries = [make_contingent_year_entry(), make_contingent_year_entry(year="x")]
        with self.assertRaises(InvalidValueError) as ctx:
            Contingent.from_dict(
                make_contingent(contigentYearEntries=entries), "contingents[0]"
            )
        self.assertEqual(
            ctx.exception.path, "contingents[0].contigentYearEntries[1].year"
        )

    def test_non_object_year_entry_rejected(self):
        """A year entry that is not an object is rejected."""
        with self.assertRaises(InvalidValueError) as ctx:
            Contingent.from_dict(
                make_contingent(contigentYearEntries=[1]), "contingents[0]"
            )
        self.assertEqual(ctx.exception.path, "contingents[0].contigentYearEntries[0]")

    def test_bool_amount_rejected(self):
        """A boolean ``amount`` is rejected."""
        with self.assertRaises(InvalidValueError) as ctx:
            Contingent.from_dict(make_contingent(amount=True), "contingents[0]")
        self.assertEqual(ctx.exception.path, "contingents[0].amount")

    def test_invalid_created_at(self):
        """An unparsable ``createdAt`` is rejected."""
        with self.assertRaises(InvalidValueError) as ctx:
            Contingent.from_dict(make_contingent(createdAt="nope"), "contingents[0]")
        self.assertEqual(ctx.exception.path, "contingents[0].createdAt")

    def test_not_an_object(self):
        """A non-object entry is rejected."""
        with self.assertRaises(InvalidValueError):
            Contingent.from_dict([], "contingents[0]")  # type: ignore[arg-type]

    def test_extra_frozen_hash_equality(self):
        """``extra`` is ignored in comparisons; the model is frozen."""
        contingent = Contingent.from_dict(make_contingent())
        same = Contingent.from_dict(make_contingent(futureKey={"a": [1]}))
        self.assertEqual(same.extra["futureKey"]["a"], (1,))
        self.assertNotIn("futureKey", repr(same))
        self.assertEqual(contingent, same)
        self.assertEqual(hash(contingent), hash(same))
        self.assertEqual(len({contingent, same}), 1)
        self.assertNotEqual(
            contingent, Contingent.from_dict(make_contingent(name="Contingent B"))
        )
        with self.assertRaises(FrozenInstanceError):
            contingent.name = "x"  # type: ignore[misc]


if __name__ == "__main__":
    unittest.main()
