#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Tests for the Job model."""

from __future__ import annotations

import unittest
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

from stempeluhr.errors import InvalidValueError, MissingFieldError
from stempeluhr.models.job import Job
from tests._factory import JOB_ID, make_job


class JobTest(unittest.TestCase):
    """Tests for ``Job.from_dict`` and the resulting model."""

    def test_happy_path(self):
        """Every key is mapped to its model attribute."""
        job = Job.from_dict(make_job())
        self.assertEqual(job.job_id, JOB_ID)
        self.assertEqual(job.name, "Job A")
        self.assertTrue(job.is_active)
        self.assertEqual(job.color_hex, "#000000")
        self.assertEqual(job.created_at, datetime(2026, 1, 1, tzinfo=UTC))
        self.assertEqual(len(job.extra), 0)

    def test_missing_key_reports_path(self):
        """A missing required key raises with the path of that key."""
        for key in ("exportId", "name", "isActive", "colorHex", "createdAt"):
            with self.subTest(key=key):
                data = make_job()
                del data[key]
                with self.assertRaises(MissingFieldError) as ctx:
                    Job.from_dict(data, "jobs[2]")
                self.assertEqual(ctx.exception.path, "jobs[2]." + key)

    def test_default_path(self):
        """Without a path argument, errors use ``jobs[?]``."""
        with self.assertRaises(MissingFieldError) as ctx:
            Job.from_dict(make_job(name=None))
        self.assertEqual(ctx.exception.path, "jobs[?].name")

    def test_null_required(self):
        """A null required value counts as missing."""
        with self.assertRaises(MissingFieldError):
            Job.from_dict(make_job(isActive=None), "jobs[0]")

    def test_wrong_type(self):
        """A value of the wrong type raises with the path of its key."""
        cases = {"name": 5, "isActive": "yes", "colorHex": [], "exportId": 1}
        for key, value in cases.items():
            with self.subTest(key=key):
                with self.assertRaises(InvalidValueError) as ctx:
                    Job.from_dict(make_job(**{key: value}), "jobs[1]")
                self.assertEqual(ctx.exception.path, "jobs[1]." + key)

    def test_bad_date(self):
        """An unparsable ``createdAt`` is rejected."""
        with self.assertRaises(InvalidValueError) as ctx:
            Job.from_dict(make_job(createdAt="yesterday"), "jobs[0]")
        self.assertEqual(ctx.exception.path, "jobs[0].createdAt")

    def test_not_a_mapping(self):
        """A non-object entry raises with the path of the entry."""
        for value in (None, [], "x", 3):
            with self.subTest(value=value):
                with self.assertRaises(InvalidValueError) as ctx:
                    Job.from_dict(value, "jobs[4]")
                self.assertEqual(ctx.exception.path, "jobs[4]")

    def test_extra_keys(self):
        """Unknown keys are kept deep-frozen in ``extra``."""
        job = Job.from_dict(make_job(other={"a": [1]}))
        self.assertEqual(job.extra["other"]["a"], (1,))
        with self.assertRaises(TypeError):
            job.extra["new"] = 1
        with self.assertRaises(TypeError):
            job.extra["other"]["a"] = 1

    def test_extra_ignored_in_eq_hash_repr(self):
        """``extra`` affects neither equality, hash nor ``repr``."""
        first = Job.from_dict(make_job())
        second = Job.from_dict(make_job(other="x"))
        self.assertEqual(first, second)
        self.assertEqual(hash(first), hash(second))
        self.assertNotIn("other", repr(second))
        self.assertNotIn("extra", repr(second))

    def test_inequality(self):
        """Jobs with different names compare unequal."""
        self.assertNotEqual(
            Job.from_dict(make_job()), Job.from_dict(make_job(name="Job B"))
        )

    def test_hashable(self):
        """Equal jobs collapse into one set member."""
        jobs = {Job.from_dict(make_job()), Job.from_dict(make_job())}
        self.assertEqual(len(jobs), 1)

    def test_frozen(self):
        """Attributes cannot be reassigned."""
        job = Job.from_dict(make_job())
        with self.assertRaises(FrozenInstanceError):
            job.name = "other"


if __name__ == "__main__":
    unittest.main()
