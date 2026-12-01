#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Tests for the Location model."""

from __future__ import annotations

import unittest
from dataclasses import FrozenInstanceError

from stempeluhr.enums import LocationAction
from stempeluhr.errors import InvalidValueError, MissingFieldError
from stempeluhr.models.location import Location
from tests._factory import JOB_ID, make_location

LOCATION_ID = "00000000-0000-0000-0000-0000000000B1"
REQUIRED_KEYS = (
    "exportId",
    "name",
    "colorHex",
    "isArchived",
    "isDefault",
    "latitude",
    "longitude",
    "radius",
    "minimumMinutes",
    "onEnter",
    "onExit",
    "onEnterMinuteOffset",
    "onExitMinuteOffset",
    "onEnterTrackNonWorkingDays",
    "onExitTrackNonWorkingDays",
    "jobId",
)


class LocationTest(unittest.TestCase):
    """Tests for ``Location.from_dict`` and the resulting model."""

    def test_happy_path(self):
        """Every key is mapped to its model attribute."""
        location = Location.from_dict(
            make_location(
                isArchived=True,
                isDefault=True,
                minimumMinutes=7,
                onEnterMinuteOffset=-2,
                onExitMinuteOffset=3,
                onEnterTrackNonWorkingDays=True,
                onExitTrackNonWorkingDays=True,
            )
        )
        self.assertEqual(location.location_id, LOCATION_ID)
        self.assertEqual(location.name, "Location A")
        self.assertEqual(location.color_hex, "#445566")
        self.assertTrue(location.is_archived)
        self.assertTrue(location.is_default)
        self.assertEqual(location.latitude, 1.0)
        self.assertEqual(location.longitude, 1.0)
        self.assertEqual(location.radius, 100.0)
        self.assertEqual(location.minimum_minutes, 7)
        self.assertIs(location.on_enter, LocationAction.START_TIMER)
        self.assertEqual(location.on_enter_raw, "startTimer")
        self.assertIs(location.on_exit, LocationAction.STOP_TIMER)
        self.assertEqual(location.on_exit_raw, "stopTimer")
        self.assertEqual(location.on_enter_minute_offset, -2)
        self.assertEqual(location.on_exit_minute_offset, 3)
        self.assertTrue(location.on_enter_track_non_working_days)
        self.assertTrue(location.on_exit_track_non_working_days)
        self.assertEqual(location.job_id, JOB_ID)
        self.assertEqual(len(location.extra), 0)

    def test_zero_coordinates_valid(self):
        """Zero coordinates are accepted and converted to ``float``."""
        location = Location.from_dict(make_location(latitude=0, longitude=0))
        self.assertEqual(location.latitude, 0.0)
        self.assertEqual(location.longitude, 0.0)
        self.assertIsInstance(location.latitude, float)

    def test_out_of_range_coordinates_not_validated(self):
        """Coordinate ranges are not checked."""
        location = Location.from_dict(make_location(latitude=500, longitude=-500))
        self.assertEqual(location.latitude, 500.0)
        self.assertEqual(location.longitude, -500.0)

    def test_action_none(self):
        """The action ``none`` maps to ``LocationAction.NONE``."""
        location = Location.from_dict(make_location(onEnter="none", onExit="none"))
        self.assertIs(location.on_enter, LocationAction.NONE)
        self.assertIs(location.on_exit, LocationAction.NONE)

    def test_unknown_action_keeps_raw(self):
        """Unknown actions keep their raw string."""
        location = Location.from_dict(make_location(onEnter="pause", onExit="other"))
        self.assertIs(location.on_enter, LocationAction.UNKNOWN)
        self.assertEqual(location.on_enter_raw, "pause")
        self.assertIs(location.on_exit, LocationAction.UNKNOWN)
        self.assertEqual(location.on_exit_raw, "other")

    def test_non_str_action_rejected(self):
        """A non-string action is rejected."""
        with self.assertRaises(InvalidValueError) as ctx:
            Location.from_dict(make_location(onExit=1), "locations[1]")
        self.assertEqual(ctx.exception.path, "locations[1].onExit")

    def test_bool_rejected_for_numeric_fields(self):
        """Booleans are rejected for numeric fields."""
        for key in (
            "latitude",
            "longitude",
            "radius",
            "minimumMinutes",
            "onEnterMinuteOffset",
            "onExitMinuteOffset",
        ):
            with self.subTest(key=key):
                with self.assertRaises(InvalidValueError) as ctx:
                    Location.from_dict(make_location(**{key: True}), "locations[2]")
                self.assertEqual(ctx.exception.path, "locations[2]." + key)

    def test_non_bool_flag_rejected(self):
        """An integer is rejected for a boolean field."""
        with self.assertRaises(InvalidValueError) as ctx:
            Location.from_dict(make_location(isDefault=1), "locations[2]")
        self.assertEqual(ctx.exception.path, "locations[2].isDefault")

    def test_missing_required_keys_path(self):
        """A missing required key raises with the path of that key."""
        for key in REQUIRED_KEYS:
            with self.subTest(key=key):
                data = make_location()
                del data[key]
                with self.assertRaises(MissingFieldError) as ctx:
                    Location.from_dict(data, "locations[1]")
                self.assertEqual(ctx.exception.path, "locations[1]." + key)

    def test_null_required_key_rejected(self):
        """A null required value counts as missing."""
        with self.assertRaises(MissingFieldError):
            Location.from_dict(make_location(jobId=None))

    def test_not_an_object(self):
        """A non-object entry is rejected."""
        with self.assertRaises(InvalidValueError):
            Location.from_dict([], "locations[0]")  # type: ignore[arg-type]

    def test_extra(self):
        """Unknown keys are kept frozen in ``extra`` and not shown."""
        location = Location.from_dict(make_location(futureKey={"a": [1]}))
        self.assertEqual(set(location.extra), {"futureKey"})
        self.assertEqual(location.extra["futureKey"]["a"], (1,))
        with self.assertRaises(TypeError):
            location.extra["futureKey"] = 1  # type: ignore[index]
        self.assertNotIn("futureKey", repr(location))

    def test_frozen(self):
        """Attributes cannot be reassigned."""
        location = Location.from_dict(make_location())
        with self.assertRaises(FrozenInstanceError):
            location.name = "x"  # type: ignore[misc]

    def test_equality_ignores_extra(self):
        """Equality depends on the fields but not on ``extra``."""
        location = Location.from_dict(make_location())
        same = Location.from_dict(make_location(futureKey=1))
        self.assertEqual(location, same)
        self.assertNotEqual(location, Location.from_dict(make_location(name="B")))

    def test_hashable(self):
        """Locations differing only in ``extra`` hash alike."""
        location = Location.from_dict(make_location())
        same = Location.from_dict(make_location(futureKey=1))
        self.assertEqual(hash(location), hash(same))
        self.assertEqual(len({location, same}), 1)


if __name__ == "__main__":
    unittest.main()
