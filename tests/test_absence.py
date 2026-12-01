#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Tests for the AbsenceType model."""

from __future__ import annotations

import unittest
from dataclasses import FrozenInstanceError

from stempeluhr.errors import InvalidValueError, MissingFieldError
from stempeluhr.models.absence import AbsenceType
from tests._factory import JOB_ID, make_absence_type


class AbsenceTypeTest(unittest.TestCase):
    """Tests for ``AbsenceType.from_dict`` and the resulting model."""

    def test_happy_path(self):
        """Every JSON key is mapped to its model attribute."""
        data = make_absence_type(
            icon="star", hours=7.5, percentage=50.5, isSickDay=True
        )
        kind = AbsenceType.from_dict(data)
        self.assertEqual(kind.label, "Vacation A")
        self.assertEqual(kind.system_image, "sun.max")
        self.assertEqual(kind.color_hex, "#112233")
        self.assertEqual(kind.icon, "star")
        self.assertTrue(kind.full_day)
        self.assertEqual(kind.hours, 7.5)
        self.assertEqual(kind.percentage, 50.5)
        self.assertTrue(kind.is_percentage)
        self.assertTrue(kind.is_sick_day)
        self.assertFalse(kind.is_holiday)
        self.assertTrue(kind.reduce_target_hours)
        self.assertFalse(kind.fill_up_rest_of_the_day)
        self.assertEqual(kind.job_id, JOB_ID)
        self.assertEqual(len(kind.extra), 0)

    def test_percentage_int_becomes_float(self):
        """An integer percentage is converted to ``float``."""
        kind = AbsenceType.from_dict(make_absence_type(percentage=100))
        self.assertIsInstance(kind.percentage, float)

    def test_nullable_fields_null(self):
        """Null ``icon`` and ``hours`` become ``None``."""
        kind = AbsenceType.from_dict(make_absence_type())
        self.assertIsNone(kind.icon)
        self.assertIsNone(kind.hours)

    def test_nullable_fields_missing(self):
        """Missing ``icon`` and ``hours`` become ``None``."""
        data = make_absence_type()
        del data["icon"]
        del data["hours"]
        kind = AbsenceType.from_dict(data)
        self.assertIsNone(kind.icon)
        self.assertIsNone(kind.hours)

    def test_missing_required_reports_path(self):
        """A missing required key raises with the path of that key."""
        required = (
            "label",
            "systemImage",
            "colorHex",
            "fullDay",
            "percentage",
            "isPercentage",
            "isSickDay",
            "isHoliday",
            "reduceTargetHours",
            "fillUpRestOfTheDay",
            "jobId",
        )
        for key in required:
            with self.subTest(key=key):
                data = make_absence_type()
                del data[key]
                with self.assertRaises(MissingFieldError) as ctx:
                    AbsenceType.from_dict(data, "absenceTypes[3]")
                self.assertEqual(ctx.exception.path, "absenceTypes[3]." + key)

    def test_default_path(self):
        """Without a path argument, errors use ``absenceTypes[?]``."""
        with self.assertRaises(MissingFieldError) as ctx:
            AbsenceType.from_dict(make_absence_type(label=None))
        self.assertEqual(ctx.exception.path, "absenceTypes[?].label")

    def test_wrong_types(self):
        """A value of the wrong type raises with the path of its key."""
        cases = {
            "percentage": True,
            "hours": "8",
            "label": 5,
            "icon": 1,
            "fullDay": "yes",
            "jobId": 1,
        }
        for key, value in cases.items():
            with self.subTest(key=key):
                with self.assertRaises(InvalidValueError) as ctx:
                    AbsenceType.from_dict(
                        make_absence_type(**{key: value}), "absenceTypes[1]"
                    )
                self.assertEqual(ctx.exception.path, "absenceTypes[1]." + key)

    def test_not_a_mapping(self):
        """A non-object entry raises with the path of the entry."""
        with self.assertRaises(InvalidValueError) as ctx:
            AbsenceType.from_dict([], "absenceTypes[4]")
        self.assertEqual(ctx.exception.path, "absenceTypes[4]")

    def test_extra_keys(self):
        """Unknown keys are kept deep-frozen in ``extra``."""
        kind = AbsenceType.from_dict(make_absence_type(other={"a": [1]}))
        self.assertEqual(kind.extra["other"]["a"], (1,))
        with self.assertRaises(TypeError):
            kind.extra["new"] = 1

    def test_extra_ignored_in_eq_hash_repr(self):
        """``extra`` affects neither equality, hash nor ``repr``."""
        first = AbsenceType.from_dict(make_absence_type())
        second = AbsenceType.from_dict(make_absence_type(other="x"))
        self.assertEqual(first, second)
        self.assertEqual(hash(first), hash(second))
        self.assertNotIn("other", repr(second))

    def test_inequality_and_hashable(self):
        """Differing entries compare unequal and can be put in a set."""
        first = AbsenceType.from_dict(make_absence_type())
        second = AbsenceType.from_dict(make_absence_type(label="Vacation B"))
        self.assertNotEqual(first, second)
        self.assertEqual(len({first, second, first}), 2)

    def test_frozen(self):
        """Attributes cannot be reassigned."""
        kind = AbsenceType.from_dict(make_absence_type())
        with self.assertRaises(FrozenInstanceError):
            kind.label = "other"


if __name__ == "__main__":
    unittest.main()
