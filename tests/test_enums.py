#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Tests for the backup enumerations."""

from __future__ import annotations

import unittest

from stempeluhr.enums import LocationAction, TimerKind, Weekday, WorkPlanType
from stempeluhr.errors import InvalidValueError

ALL = (WorkPlanType, Weekday, TimerKind, LocationAction)


class FromRawTest(unittest.TestCase):
    """Tests for the ``from_raw`` conversion of the enumerations."""

    def test_known_values(self):
        """Known raw strings map to their members."""
        cases = (
            (WorkPlanType, "fixedWeek", WorkPlanType.FIXED_WEEK),
            (TimerKind, "timer", TimerKind.TIMER),
            (TimerKind, "pause", TimerKind.PAUSE),
            (LocationAction, "none", LocationAction.NONE),
            (LocationAction, "startTimer", LocationAction.START_TIMER),
            (LocationAction, "stopTimer", LocationAction.STOP_TIMER),
        )
        for enum, raw, member in cases:
            with self.subTest(enum=enum.__name__, raw=raw):
                self.assertIs(enum.from_raw(raw), member)

    def test_all_weekdays(self):
        """All seven weekday names are known."""
        names = (
            "monday",
            "tuesday",
            "wednesday",
            "thursday",
            "friday",
            "saturday",
            "sunday",
        )
        for name in names:
            with self.subTest(name=name):
                self.assertEqual(Weekday.from_raw(name).value, name)
                self.assertIsNot(Weekday.from_raw(name), Weekday.UNKNOWN)
        self.assertEqual(len(Weekday), 8)

    def test_unrecognised_maps_to_unknown(self):
        """Unrecognised strings, including other casings, are unknown."""
        for enum in ALL:
            for raw in ("", "bogus", "Monday", "FIXEDWEEK", " timer"):
                with self.subTest(enum=enum.__name__, raw=raw):
                    self.assertIs(enum.from_raw(raw), enum.UNKNOWN)

    def test_raw_unknown_maps_to_unknown(self):
        """The raw string ``unknown`` maps to ``UNKNOWN``."""
        for enum in ALL:
            with self.subTest(enum=enum.__name__):
                self.assertIs(enum.from_raw("unknown"), enum.UNKNOWN)

    def test_non_string_raises(self):
        """A non-string raises with the path and type name."""
        for enum in ALL:
            for raw in (None, 1, 1.5, True, [], {}):
                with self.subTest(enum=enum.__name__, raw=raw):
                    with self.assertRaises(InvalidValueError) as ctx:
                        enum.from_raw(raw, path="timers[2].type")
                    self.assertEqual(ctx.exception.path, "timers[2].type")
                    self.assertIn(type(raw).__name__, str(ctx.exception))

    def test_default_path_is_empty(self):
        """Without a path argument the error path is empty."""
        with self.assertRaises(InvalidValueError) as ctx:
            TimerKind.from_raw(None)
        self.assertEqual(ctx.exception.path, "")


if __name__ == "__main__":
    unittest.main()
