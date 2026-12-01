#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-11-27
#
"""Smoke tests for the package."""

from __future__ import annotations

import unittest

import stempeluhr


class SmokeTest(unittest.TestCase):
    """Basic checks that the package and the test setup work."""

    def test_package_is_importable(self) -> None:
        """The package imports under its expected name."""
        self.assertEqual(stempeluhr.__name__, "stempeluhr")

    def test_version_is_string(self) -> None:
        """The package exposes its version as a string."""
        self.assertIsInstance(stempeluhr.__version__, str)


if __name__ == "__main__":
    unittest.main()
