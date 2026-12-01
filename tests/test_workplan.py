#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Tests for the MonthDay and WorkDay models."""

from __future__ import annotations

import unittest

from stempeluhr.enums import Weekday
from stempeluhr.errors import InvalidValueError, MissingFieldError
from stempeluhr.models.workplan import MonthDay, WorkDay
from tests._factory import make_work_day


class MonthDayTest(unittest.TestCase):
    """Tests for ``MonthDay.from_dict`` and the resulting model."""

    def test_parse(self):
        """Day and month are parsed."""
        value = MonthDay.from_dict({"day": 31, "month": 12})
        self.assertEqual((value.month, value.day), (12, 31))

    def test_bool_rejected(self):
        """A boolean day is rejected."""
        with self.assertRaises(InvalidValueError) as ctx:
            MonthDay.from_dict({"day": True, "month": 1}, "halfAbsenceDays[0]")
        self.assertEqual(ctx.exception.path, "halfAbsenceDays[0].day")

    def test_missing(self):
        """A missing month raises with its path."""
        with self.assertRaises(MissingFieldError) as ctx:
            MonthDay.from_dict({"day": 1}, "halfAbsenceDays[0]")
        self.assertEqual(ctx.exception.path, "halfAbsenceDays[0].month")

    def test_extra(self):
        """``extra`` is frozen and ignored in comparisons."""
        value = MonthDay.from_dict({"day": 1, "month": 2, "futureKey": [1]})
        self.assertEqual(set(value.extra), {"futureKey"})
        self.assertEqual(value.extra["futureKey"], (1,))
        with self.assertRaises(TypeError):
            value.extra["futureKey"] = 1  # type: ignore[index]
        self.assertEqual(value, MonthDay(month=2, day=1))
        self.assertEqual(hash(value), hash(MonthDay(month=2, day=1)))
        self.assertNotIn("futureKey", repr(value))


class WorkDayTest(unittest.TestCase):
    """Tests for ``WorkDay.from_dict`` and the resulting model."""

    def test_weekend_weekdays(self):
        """Weekend days parse and hours become ``float``."""
        sat = WorkDay.from_dict(make_work_day(weekday="saturday", hours=0))
        sun = WorkDay.from_dict(make_work_day(weekday="sunday"))
        self.assertIs(sat.weekday, Weekday.SATURDAY)
        self.assertIs(sun.weekday, Weekday.SUNDAY)
        self.assertEqual(sat.hours, 0.0)
        self.assertIsInstance(sat.hours, float)

    def test_unknown_weekday(self):
        """An unknown weekday keeps its raw string."""
        day = WorkDay.from_dict(make_work_day(weekday="someday"))
        self.assertIs(day.weekday, Weekday.UNKNOWN)
        self.assertEqual(day.weekday_raw, "someday")

    def test_pauses_raw_and_frozen(self):
        """Pauses are kept as raw, read-only records."""
        day = WorkDay.from_dict(make_work_day(pauses=[{"a": [1, {"b": 2}]}]))
        self.assertEqual(day.pauses[0]["a"][1]["b"], 2)
        with self.assertRaises(TypeError):
            day.pauses[0]["a"] = 1  # type: ignore[index]

    def test_non_dict_pause(self):
        """A non-object pause raises with its index."""
        with self.assertRaises(InvalidValueError) as ctx:
            WorkDay.from_dict(make_work_day(pauses=[{}, 5]), "days[0]")
        self.assertEqual(ctx.exception.path, "days[0].pauses[1]")

    def test_non_string_weekday(self):
        """A non-string weekday is rejected."""
        with self.assertRaises(InvalidValueError) as ctx:
            WorkDay.from_dict(make_work_day(weekday=1), "days[0]")
        self.assertEqual(ctx.exception.path, "days[0].weekday")

    def test_extra(self):
        """``extra`` is frozen and ignored in comparisons."""
        day = WorkDay.from_dict(make_work_day(futureKey={"a": 1}))
        self.assertEqual(set(day.extra), {"futureKey"})
        self.assertEqual(day.extra["futureKey"]["a"], 1)
        with self.assertRaises(TypeError):
            day.extra["futureKey"] = 1  # type: ignore[index]
        self.assertEqual(day, WorkDay.from_dict(make_work_day()))
        self.assertEqual(hash(day), hash(WorkDay.from_dict(make_work_day())))
        self.assertNotIn("futureKey", repr(day))


if __name__ == "__main__":
    unittest.main()
