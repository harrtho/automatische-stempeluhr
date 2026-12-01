#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Smoke tests for the package and the test factory."""

from __future__ import annotations

import unittest

import stempeluhr
from tests._factory import JOB_ID, make_job


class SmokeTest(unittest.TestCase):
    """Basic checks that the test setup works."""

    def test_package_is_importable(self) -> None:
        """The package imports under its expected name."""
        self.assertEqual(stempeluhr.__name__, "stempeluhr")

    def test_factory_builds_job_with_overrides(self) -> None:
        """Overrides replace defaults and other keys keep their default."""
        job = make_job(name="Job B")
        self.assertEqual(job["exportId"], JOB_ID)
        self.assertEqual(job["name"], "Job B")


if __name__ == "__main__":
    unittest.main()
