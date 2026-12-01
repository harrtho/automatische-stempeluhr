#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Tests for the MonthDay, WorkDay and WorkPlanOptions models."""

from __future__ import annotations

import unittest
from dataclasses import FrozenInstanceError

from stempeluhr.enums import Weekday
from stempeluhr.errors import InvalidValueError, MissingFieldError
from stempeluhr.models.workplan import MonthDay, WorkDay, WorkPlanOptions
from tests._factory import make_work_day, make_work_plan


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


class WorkPlanOptionsTest(unittest.TestCase):
    """Tests for ``WorkPlanOptions.from_dict`` and the resulting model."""

    def test_flat_keys_are_mapped(self):
        """The flat option keys of a work plan entry are mapped."""
        opts = WorkPlanOptions.from_dict(make_work_plan())
        self.assertEqual(opts.day_count, 2)
        self.assertEqual(opts.hours, 16.0)
        self.assertEqual(opts.critical_max_hours_per_day, 10.0)
        self.assertEqual(opts.hourly_wage, 10.0)
        self.assertEqual(opts.monthly_salary, 1000.0)
        self.assertEqual(
            [d.weekday for d in opts.days], [Weekday.MONDAY, Weekday.TUESDAY]
        )
        self.assertEqual(opts.half_absence_days, (MonthDay(month=12, day=24),))

    def test_not_an_object(self):
        """A non-object entry is rejected."""
        with self.assertRaises(InvalidValueError) as ctx:
            WorkPlanOptions.from_dict([], "workPlans[0]")  # type: ignore[arg-type]
        self.assertEqual(ctx.exception.path, "workPlans[0]")

    def test_frozen(self):
        """Attributes cannot be reassigned."""
        opts = WorkPlanOptions.from_dict(make_work_plan())
        with self.assertRaises(FrozenInstanceError):
            opts.day_count = 1  # type: ignore[misc]

    def test_equality_and_hash(self):
        """Equal options compare equal and hash alike."""
        first = WorkPlanOptions.from_dict(make_work_plan())
        same = WorkPlanOptions.from_dict(make_work_plan(unknownKey=1))
        self.assertEqual(first, same)
        self.assertEqual(hash(first), hash(same))
        self.assertNotEqual(first, WorkPlanOptions.from_dict(make_work_plan(hours=1)))

    def test_days_keep_file_order_and_hours_for(self):
        """``hours_for`` returns the first match in file order."""
        days = [
            make_work_day(weekday="friday", hours=4.0),
            make_work_day(weekday="monday", hours=8.0),
            make_work_day(weekday="friday", hours=6.0),
        ]
        opts = WorkPlanOptions.from_dict(make_work_plan(days=days, dayCount=7))
        self.assertEqual(
            [d.weekday for d in opts.days],
            [Weekday.FRIDAY, Weekday.MONDAY, Weekday.FRIDAY],
        )
        self.assertEqual(opts.hours_for(Weekday.MONDAY), 8.0)
        self.assertEqual(opts.hours_for(Weekday.FRIDAY), 4.0)
        self.assertIsNone(opts.hours_for(Weekday.SUNDAY))

    def test_half_absence_days(self):
        """Half absence days become a tuple of ``MonthDay``."""
        opts = WorkPlanOptions.from_dict(
            make_work_plan(
                halfAbsenceDays=[{"day": 1, "month": 1}, {"day": 2, "month": 3}]
            )
        )
        self.assertEqual(
            opts.half_absence_days,
            (MonthDay(month=1, day=1), MonthDay(month=3, day=2)),
        )
        empty = WorkPlanOptions.from_dict(make_work_plan(halfAbsenceDays=[]))
        self.assertEqual(empty.half_absence_days, ())

    def test_bool_rejected_for_day_count(self):
        """A boolean ``dayCount`` is rejected."""
        with self.assertRaises(InvalidValueError) as ctx:
            WorkPlanOptions.from_dict(make_work_plan(dayCount=True), "workPlans[0]")
        self.assertEqual(ctx.exception.path, "workPlans[0].dayCount")

    def test_missing_required_key_path(self):
        """A missing key in a day reports the nested path."""
        days = [make_work_day(), make_work_day()]
        del days[1]["hours"]
        with self.assertRaises(MissingFieldError) as ctx:
            WorkPlanOptions.from_dict(make_work_plan(days=days), "workPlans[0]")
        self.assertEqual(ctx.exception.path, "workPlans[0].days[1].hours")

    def test_non_dict_half_absence_day(self):
        """A non-object half absence day raises with its index."""
        with self.assertRaises(InvalidValueError) as ctx:
            WorkPlanOptions.from_dict(
                make_work_plan(halfAbsenceDays=[{"day": 1, "month": 1}, 5]),
                "workPlans[0]",
            )
        self.assertEqual(ctx.exception.path, "workPlans[0].halfAbsenceDays[1]")

    def test_non_dict_day(self):
        """A non-object day raises with its index."""
        with self.assertRaises(InvalidValueError) as ctx:
            WorkPlanOptions.from_dict(
                make_work_plan(days=[make_work_day(), "x"]), "workPlans[0]"
            )
        self.assertEqual(ctx.exception.path, "workPlans[0].days[1]")

    def test_days_not_a_list(self):
        """``days`` must be a list."""
        with self.assertRaises(InvalidValueError) as ctx:
            WorkPlanOptions.from_dict(make_work_plan(days={}), "workPlans[0]")
        self.assertEqual(ctx.exception.path, "workPlans[0].days")

    def test_days_null_or_missing(self):
        """``days`` may be neither null nor missing."""
        with self.assertRaises(MissingFieldError) as ctx:
            WorkPlanOptions.from_dict(make_work_plan(days=None), "workPlans[0]")
        self.assertEqual(ctx.exception.path, "workPlans[0].days")
        data = make_work_plan()
        del data["days"]
        with self.assertRaises(MissingFieldError) as ctx:
            WorkPlanOptions.from_dict(data, "workPlans[0]")
        self.assertEqual(ctx.exception.path, "workPlans[0].days")

    def test_bool_and_nan_rejected_for_numbers(self):
        """Booleans and NaN are rejected for wage and salary."""
        for key in ("hourlyWage", "monthlySalary"):
            for bad in (True, float("nan")):
                with self.subTest(key=key, bad=bad):
                    with self.assertRaises(InvalidValueError) as ctx:
                        WorkPlanOptions.from_dict(
                            make_work_plan(**{key: bad}), "workPlans[0]"
                        )
                    self.assertEqual(ctx.exception.path, "workPlans[0]." + key)


if __name__ == "__main__":
    unittest.main()
