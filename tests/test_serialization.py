#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-01
#
"""Tests for pickling, copying and ``dataclasses.asdict`` of the models."""

from __future__ import annotations

import copy
import dataclasses
import pickle
import unittest
from typing import Any

from stempeluhr import Backup
from tests._factory import (
    JOB_ID,
    LOCATION_ID,
    make_backup_dict,
    make_contingent,
    make_contingent_year_entry,
    make_timer,
    make_work_day,
    make_work_plan,
)


def _backup() -> Backup:
    """Build a backup with unknown keys and raw pauses on several levels."""
    pauses = [{"nested": {"values": [1, 2]}}]
    return Backup.from_dict(
        make_backup_dict(
            timers=[make_timer(locationId=LOCATION_ID, futureKey={"a": [1]})],
            workPlans=[
                make_work_plan(pauses=pauses, days=[make_work_day(pauses=pauses)])
            ],
            contingents=[
                make_contingent(
                    contigentYearEntries=[make_contingent_year_entry(futureKey=1)]
                )
            ],
            futureThing={"a": {"b": 1}},
        )
    )


def _models(backup: Backup) -> dict[str, Any]:
    """Return one instance of every model of the backup."""
    plan = backup.work_plans[0]
    contingent = backup.contingents[0]
    return {
        "info": backup.info,
        "job": backup.jobs[0],
        "work_plan": plan,
        "options": plan.options,
        "work_day": plan.options.days[0],
        "month_day": plan.options.half_absence_days[0],
        "absence": backup.absences[0],
        "absence_type": backup.absence_types[0],
        "timer": backup.timers[0],
        "location": backup.locations[0],
        "contingent": contingent,
        "year_entry": contingent.year_entries[0],
        "preference": backup.preferences[0],
        "migration": backup.migrations[0],
    }


class ModelSerializationTest(unittest.TestCase):
    """Pickling, copying and converting single models."""

    def test_pickle_round_trip(self) -> None:
        """Every model survives pickling, including unknown keys."""
        for name, model in _models(_backup()).items():
            for protocol in range(pickle.HIGHEST_PROTOCOL + 1):
                with self.subTest(model=name, protocol=protocol):
                    clone = pickle.loads(pickle.dumps(model, protocol))
                    self.assertEqual(clone, model)
                    self.assertEqual(
                        getattr(clone, "extra", None), getattr(model, "extra", None)
                    )

    def test_deepcopy(self) -> None:
        """Every model can be deep-copied."""
        for name, model in _models(_backup()).items():
            with self.subTest(model=name):
                self.assertEqual(copy.deepcopy(model), model)

    def test_asdict(self) -> None:
        """Every model converts to a dict with one key per field."""
        for name, model in _models(_backup()).items():
            with self.subTest(model=name):
                result = dataclasses.asdict(model)
                self.assertEqual(
                    list(result), [f.name for f in dataclasses.fields(model)]
                )

    def test_asdict_values(self) -> None:
        """Nested models become dicts and unknown keys are kept."""
        backup = _backup()
        timer = dataclasses.asdict(backup.timers[0])
        self.assertEqual(timer["job_id"], JOB_ID)
        self.assertEqual(timer["start"], backup.timers[0].start)
        self.assertEqual(timer["extra"], {"futureKey": {"a": (1,)}})
        plan = dataclasses.asdict(backup.work_plans[0])
        self.assertEqual(plan["options"]["days"][0]["weekday_raw"], "monday")


class BackupSerializationTest(unittest.TestCase):
    """Pickling, copying and converting a whole backup."""

    def assert_equivalent(self, clone: Backup, original: Backup) -> None:
        """Assert equal data and working lookups."""
        self.assertEqual(clone, original)
        self.assertEqual(clone.extra, original.extra)
        self.assertEqual(clone.job(JOB_ID), original.jobs[0])
        self.assertEqual(clone.location(LOCATION_ID), original.locations[0])
        self.assertEqual(
            clone.absence_type("Vacation A", JOB_ID), original.absence_types[0]
        )
        self.assertEqual(clone.preference("preference.a"), original.preferences[0])
        clone.validate()

    def test_pickle_round_trip(self) -> None:
        """A pickled backup has the same data and working lookups."""
        backup = _backup()
        for protocol in range(pickle.HIGHEST_PROTOCOL + 1):
            with self.subTest(protocol=protocol):
                clone = pickle.loads(pickle.dumps(backup, protocol))
                self.assert_equivalent(clone, backup)

    def test_deepcopy(self) -> None:
        """A deep copy shares no models and rebuilds the lookups."""
        backup = _backup()
        clone = copy.deepcopy(backup)
        self.assert_equivalent(clone, backup)
        self.assertIsNot(clone.jobs[0], backup.jobs[0])
        self.assertIs(clone.job(JOB_ID), clone.jobs[0])

    def test_copy(self) -> None:
        """A shallow copy shares the models and has working lookups."""
        backup = _backup()
        clone = copy.copy(backup)
        self.assert_equivalent(clone, backup)
        self.assertIs(clone.jobs[0], backup.jobs[0])

    def test_asdict_has_no_indexes(self) -> None:
        """``asdict`` returns the data fields and no lookup index."""
        result = dataclasses.asdict(_backup())
        self.assertEqual([key for key in result if key.startswith("_")], [])
        self.assertEqual(result["jobs"][0]["job_id"], JOB_ID)
        self.assertEqual(result["extra"], {"futureThing": {"a": {"b": 1}}})


if __name__ == "__main__":
    unittest.main()
