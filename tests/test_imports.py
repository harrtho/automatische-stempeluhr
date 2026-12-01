#!/usr/bin/env python3
#
# Copyright (c) 2026 Thomas Harr <xDevThomas@gmail.com>
#
# MIT Licence. See http://opensource.org/licenses/MIT
#
# Created on 2026-12-01
#
"""Tests that every module of the package can be imported."""

from __future__ import annotations

import importlib
import pkgutil
import unittest

import stempeluhr


class ImportTest(unittest.TestCase):
    """Import every module of the package."""

    def test_all_modules_are_importable(self) -> None:
        """Every module found below the package imports without error."""
        names = [
            module.name
            for module in pkgutil.walk_packages(
                stempeluhr.__path__, prefix=f"{stempeluhr.__name__}."
            )
        ]
        self.assertIn("stempeluhr.models.timer", names)
        for name in names:
            with self.subTest(module=name):
                importlib.import_module(name)
