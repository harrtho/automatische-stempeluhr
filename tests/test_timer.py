#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Tests for the Timer model."""

from __future__ import annotations

import json
import unittest
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

from stempeluhr.enums import TimerKind
from stempeluhr.errors import InvalidValueError, MissingFieldError
from stempeluhr.models.timer import Timer
from tests._factory import JOB_ID, make_timer

TAG_A = "00000000-0000-0000-0000-0000000000A1"
LOCATION_A = "00000000-0000-0000-0000-0000000000B1"


class TimerTest(unittest.TestCase):
    """Tests for ``Timer.from_dict`` and the resulting model."""

    def test_timer_happy_path(self):
        """Every key is mapped and timestamps are parsed."""
        timer = Timer.from_dict(
            make_timer(
                comment="Comment A",
                updatedAt="2026-03-03T00:00:00.000Z",
                locationId=LOCATION_A,
                tagIds=[TAG_A],
                isAutoStart=True,
                strainLevel=2,
            )
        )
        self.assertIs(timer.kind, TimerKind.TIMER)
        self.assertEqual(timer.kind_raw, "timer")
        self.assertEqual(timer.start, datetime(2026, 3, 2, 8, tzinfo=UTC))
        self.assertEqual(timer.end, datetime(2026, 3, 2, 16, tzinfo=UTC))
        self.assertEqual(timer.start_timezone, "Europe/Berlin")
        self.assertEqual(timer.end_timezone, "Europe/Berlin")
        self.assertTrue(timer.is_auto_start)
        self.assertFalse(timer.is_auto_end)
        self.assertEqual(timer.comment, "Comment A")
        self.assertEqual(timer.created_at, datetime(2026, 3, 2, 8, 0, 1, tzinfo=UTC))
        self.assertEqual(timer.updated_at, datetime(2026, 3, 3, tzinfo=UTC))
        self.assertEqual(timer.tag_ids, (TAG_A,))
        self.assertEqual(timer.location_id, LOCATION_A)
        self.assertEqual(timer.strain_level, 2)
        self.assertEqual(timer.job_id, JOB_ID)
        self.assertEqual(len(timer.extra), 0)

    def test_pause_kind(self):
        """The type ``pause`` marks the timer as a pause."""
        timer = Timer.from_dict(make_timer(type="pause"))
        self.assertIs(timer.kind, TimerKind.PAUSE)
        self.assertTrue(timer.is_pause)

    def test_is_pause_false_for_timer(self):
        """A work timer is not a pause."""
        self.assertFalse(Timer.from_dict(make_timer()).is_pause)

    def test_unknown_kind(self):
        """An unknown type keeps its raw string and is not a pause."""
        timer = Timer.from_dict(make_timer(type="break"))
        self.assertIs(timer.kind, TimerKind.UNKNOWN)
        self.assertEqual(timer.kind_raw, "break")
        self.assertFalse(timer.is_pause)

    def test_running_timer_null(self):
        """A timer with a null end is running."""
        timer = Timer.from_dict(make_timer(endDate=None, endDateTimezone=None))
        self.assertIsNone(timer.end)
        self.assertIsNone(timer.end_timezone)
        self.assertTrue(timer.is_running)

    def test_running_timer_missing(self):
        """A timer without end keys is running."""
        data = make_timer()
        del data["endDate"]
        del data["endDateTimezone"]
        timer = Timer.from_dict(data)
        self.assertIsNone(timer.end)
        self.assertIsNone(timer.end_timezone)
        self.assertTrue(timer.is_running)

    def test_finished_timer_not_running(self):
        """A timer with an end is not running."""
        self.assertFalse(Timer.from_dict(make_timer()).is_running)

    def test_optional_keys_missing(self):
        """Missing optional keys become ``None``."""
        data = make_timer()
        for key in ("startDateTimezone", "comment", "updatedAt", "locationId"):
            del data[key]
        timer = Timer.from_dict(data)
        self.assertIsNone(timer.start_timezone)
        self.assertIsNone(timer.comment)
        self.assertIsNone(timer.updated_at)
        self.assertIsNone(timer.location_id)

    def test_strain_level_minus_one_preserved(self):
        """A strain level of -1 is kept."""
        self.assertEqual(Timer.from_dict(make_timer(strainLevel=-1)).strain_level, -1)

    def test_strain_level_bool_rejected(self):
        """A boolean strain level is rejected."""
        with self.assertRaises(InvalidValueError) as ctx:
            Timer.from_dict(make_timer(strainLevel=True), "timers[2]")
        self.assertEqual(ctx.exception.path, "timers[2].strainLevel")

    def test_empty_and_non_empty_tag_ids(self):
        """Tag ids become a tuple in file order."""
        self.assertEqual(Timer.from_dict(make_timer(tagIds=[])).tag_ids, ())
        timer = Timer.from_dict(make_timer(tagIds=[TAG_A, "x"]))
        self.assertEqual(timer.tag_ids, (TAG_A, "x"))
        self.assertIsInstance(timer.tag_ids, tuple)

    def test_non_str_tag_id_rejected(self):
        """A non-string tag id raises with its index."""
        with self.assertRaises(InvalidValueError) as ctx:
            Timer.from_dict(make_timer(tagIds=[5]), "timers[3]")
        self.assertEqual(ctx.exception.path, "timers[3].tagIds[0]")

    def test_non_list_tag_ids_rejected(self):
        """Tag ids that are not a list are rejected."""
        with self.assertRaises(InvalidValueError) as ctx:
            Timer.from_dict(make_timer(tagIds="abc"), "timers[3]")
        self.assertEqual(ctx.exception.path, "timers[3].tagIds")

    def test_missing_tag_ids(self):
        """``tagIds`` is required."""
        data = make_timer()
        del data["tagIds"]
        with self.assertRaises(MissingFieldError) as ctx:
            Timer.from_dict(data, "timers[3]")
        self.assertEqual(ctx.exception.path, "timers[3].tagIds")

    def test_missing_required_keys_path(self):
        """A missing required key raises with the path of that key."""
        for key in (
            "type",
            "startDate",
            "createdAt",
            "jobId",
            "isAutoStart",
            "isAutoEnd",
            "strainLevel",
        ):
            with self.subTest(key=key):
                data = make_timer()
                del data[key]
                with self.assertRaises(MissingFieldError) as ctx:
                    Timer.from_dict(data, "timers[1]")
                self.assertEqual(ctx.exception.path, "timers[1]." + key)

    def test_invalid_date(self):
        """An unparsable end date is rejected."""
        with self.assertRaises(InvalidValueError) as ctx:
            Timer.from_dict(make_timer(endDate="nope"), "timers[1]")
        self.assertEqual(ctx.exception.path, "timers[1].endDate")

    def test_not_an_object(self):
        """A non-object entry is rejected."""
        with self.assertRaises(InvalidValueError):
            Timer.from_dict([], "timers[0]")  # type: ignore[arg-type]

    def test_timezone_with_slash_json_round_trip(self):
        """Timezones with JSON-escaped slashes arrive unescaped."""
        text = (
            '{"startDateTimezone": "Europe\\/Berlin",'
            ' "endDateTimezone": "America\\/New_York"}'
        )
        self.assertIn("\\/", text)
        loaded = json.loads(text)
        timer = Timer.from_dict(
            make_timer(
                startDateTimezone=loaded["startDateTimezone"],
                endDateTimezone=loaded["endDateTimezone"],
            )
        )
        self.assertEqual(timer.start_timezone, "Europe/Berlin")
        self.assertEqual(timer.end_timezone, "America/New_York")

    def test_extra(self):
        """Unknown keys are kept frozen in ``extra`` and not shown."""
        timer = Timer.from_dict(make_timer(futureKey={"a": [1]}))
        self.assertEqual(set(timer.extra), {"futureKey"})
        self.assertEqual(timer.extra["futureKey"]["a"], (1,))
        with self.assertRaises(TypeError):
            timer.extra["futureKey"] = 1  # type: ignore[index]
        self.assertNotIn("futureKey", repr(timer))

    def test_frozen(self):
        """Attributes cannot be reassigned."""
        timer = Timer.from_dict(make_timer())
        with self.assertRaises(FrozenInstanceError):
            timer.end = None  # type: ignore[misc]

    def test_equality_ignores_extra(self):
        """Equality depends on the fields but not on ``extra``."""
        timer = Timer.from_dict(make_timer(tagIds=[TAG_A]))
        same = Timer.from_dict(make_timer(tagIds=[TAG_A], futureKey=1))
        self.assertEqual(timer, same)
        self.assertNotEqual(timer, Timer.from_dict(make_timer(tagIds=[])))

    def test_hashable(self):
        """Timers differing only in ``extra`` hash alike."""
        timer = Timer.from_dict(make_timer(tagIds=[TAG_A]))
        same = Timer.from_dict(make_timer(tagIds=[TAG_A], futureKey=1))
        self.assertEqual(hash(timer), hash(same))
        self.assertEqual(len({timer, same}), 1)

    def test_parse_many(self):
        """Thousands of entries parse and keep their kind."""
        entries = [
            make_timer(type="pause" if index % 5 == 0 else "timer", tagIds=[TAG_A])
            for index in range(3000)
        ]
        timers = [
            Timer.from_dict(entry, f"timers[{index}]")
            for index, entry in enumerate(entries)
        ]
        self.assertEqual(len(timers), 3000)
        self.assertEqual(sum(1 for timer in timers if timer.is_pause), 600)


if __name__ == "__main__":
    unittest.main()
